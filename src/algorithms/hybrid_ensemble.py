"""
HybridStackedForensicEnsemble
=============================
Integrates multiple classical algorithms into ONE trainable pipeline:

Base learners (parallel):
  1. Logistic Regression
  2. Random Forest
  3. Gradient Boosting
  4. Linear SVM (probability via CalibratedClassifierCV)
  5. Multinomial Naive Bayes (on non-negative TF-IDF slice)

Meta learner (stacking):
  Logistic Regression on concatenated base probabilities

Anomaly layer:
  Isolation Forest on forensic handcrafted features

Decision fusion:
  final_score = stacking_weight * P_stack + soft_voting_weight * P_vote
  risk derived from fused confidence + anomaly score

Feature union:
  word TF-IDF + char TF-IDF + ForensicFeatureExtractor
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import (
    GradientBoostingClassifier,
    IsolationForest,
    RandomForestClassifier,
)
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.svm import LinearSVC

from .features import ForensicFeatureExtractor


class _TextSelector:
    """Identity passthrough so FeatureUnion can share the same raw text input."""

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        return X


class HybridStackedForensicEnsemble:
    """Single algorithm object that internally fuses multiple learners."""

    def __init__(
        self,
        soft_voting_weight: float = 0.35,
        stacking_weight: float = 0.65,
        random_state: int = 42,
    ) -> None:
        if abs(soft_voting_weight + stacking_weight - 1.0) > 1e-6:
            raise ValueError("soft_voting_weight + stacking_weight must equal 1.0")
        self.soft_voting_weight = soft_voting_weight
        self.stacking_weight = stacking_weight
        self.random_state = random_state
        self.label_encoder = LabelEncoder()
        self.feature_union: FeatureUnion | None = None
        self.scaler = StandardScaler(with_mean=False)
        self.forensic = ForensicFeatureExtractor()
        self.base_models: dict[str, Any] = {}
        self.meta_model: LogisticRegression | None = None
        self.anomaly_model: IsolationForest | None = None
        self.classes_: list[str] = []
        self.is_fitted = False

    # ------------------------------------------------------------------ build
    def _build_feature_union(self) -> FeatureUnion:
        return FeatureUnion(
            transformer_list=[
                (
                    "tfidf_word",
                    Pipeline(
                        [
                            ("sel", _TextSelector()),
                            (
                                "tfidf",
                                TfidfVectorizer(
                                    analyzer="word",
                                    ngram_range=(1, 2),
                                    min_df=1,
                                    max_features=8000,
                                    sublinear_tf=True,
                                ),
                            ),
                        ]
                    ),
                ),
                (
                    "tfidf_char",
                    Pipeline(
                        [
                            ("sel", _TextSelector()),
                            (
                                "tfidf",
                                TfidfVectorizer(
                                    analyzer="char_wb",
                                    ngram_range=(3, 5),
                                    min_df=1,
                                    max_features=6000,
                                    sublinear_tf=True,
                                ),
                            ),
                        ]
                    ),
                ),
                ("forensic", self.forensic),
            ]
        )

    def _init_base_models(self) -> dict[str, Any]:
        return {
            "logistic_regression": LogisticRegression(
                max_iter=2000, class_weight="balanced", random_state=self.random_state
            ),
            "random_forest": RandomForestClassifier(
                n_estimators=180,
                max_depth=18,
                class_weight="balanced_subsample",
                random_state=self.random_state,
                n_jobs=-1,
            ),
            "gradient_boosting": GradientBoostingClassifier(
                random_state=self.random_state
            ),
            "linear_svm": CalibratedClassifierCV(
                LinearSVC(class_weight="balanced", random_state=self.random_state, dual="auto"),
                cv=3,
            ),
            "multinomial_nb": MultinomialNB(alpha=0.3),
        }

    # ----------------------------------------------------------------- helpers
    def _transform(self, texts: list[str], fit: bool = False):
        if fit:
            self.feature_union = self._build_feature_union()
            X = self.feature_union.fit_transform(texts)
            X = self.scaler.fit_transform(X)
        else:
            if self.feature_union is None:
                raise RuntimeError("Model is not fitted")
            X = self.feature_union.transform(texts)
            X = self.scaler.transform(X)
        # densify only if sparse and small enough for tree/GB — keep sparse-friendly ops
        if hasattr(X, "toarray"):
            X_dense = X.toarray()
        else:
            X_dense = np.asarray(X)
        X_nonneg = np.abs(X_dense)  # for MultinomialNB
        return X_dense, X_nonneg

    def _base_proba_matrix(self, X_dense: np.ndarray, X_nonneg: np.ndarray) -> np.ndarray:
        blocks = []
        for name, model in self.base_models.items():
            feats = X_nonneg if name == "multinomial_nb" else X_dense
            proba = model.predict_proba(feats)
            blocks.append(proba)
        return np.hstack(blocks)

    def _soft_vote(self, X_dense: np.ndarray, X_nonneg: np.ndarray) -> np.ndarray:
        acc = None
        n = 0
        for name, model in self.base_models.items():
            feats = X_nonneg if name == "multinomial_nb" else X_dense
            proba = model.predict_proba(feats)
            acc = proba if acc is None else acc + proba
            n += 1
        return acc / max(n, 1)

    # ------------------------------------------------------------------- train
    def fit(self, texts: list[str], labels: list[str]) -> dict[str, Any]:
        y = self.label_encoder.fit_transform(labels)
        self.classes_ = list(self.label_encoder.classes_)
        X_dense, X_nonneg = self._transform(texts, fit=True)
        self.base_models = self._init_base_models()

        # Train each base learner
        for name, model in self.base_models.items():
            feats = X_nonneg if name == "multinomial_nb" else X_dense
            model.fit(feats, y)

        # Stacking meta-features from base probabilities
        meta_X = self._base_proba_matrix(X_dense, X_nonneg)
        self.meta_model = LogisticRegression(
            max_iter=2000, class_weight="balanced", random_state=self.random_state
        )
        self.meta_model.fit(meta_X, y)

        # Anomaly detector on forensic slice only
        forensic_X = self.forensic.transform(texts)
        self.anomaly_model = IsolationForest(
            contamination=0.12, random_state=self.random_state, n_estimators=120
        )
        self.anomaly_model.fit(forensic_X)

        self.is_fitted = True
        fused = self._fuse(X_dense, X_nonneg)
        pred_idx = np.argmax(fused, axis=1)
        metrics = {
            "accuracy": float(accuracy_score(y, pred_idx)),
            "macro_f1": float(f1_score(y, pred_idx, average="macro")),
            "classes": self.classes_,
            "report": classification_report(
                y, pred_idx, target_names=self.classes_, zero_division=0
            ),
        }
        return metrics

    def _fuse(self, X_dense: np.ndarray, X_nonneg: np.ndarray) -> np.ndarray:
        vote = self._soft_vote(X_dense, X_nonneg)
        meta_X = self._base_proba_matrix(X_dense, X_nonneg)
        stack = self.meta_model.predict_proba(meta_X)
        return self.stacking_weight * stack + self.soft_voting_weight * vote

    def _risk(self, label: str, confidence: float, anomaly_score: float) -> str:
        if label == "benign":
            return "low"
        # IsolationForest: lower score => more anomalous; decision_function > 0 normal
        anomaly_penalty = max(0.0, -anomaly_score)
        score = confidence + 0.25 * anomaly_penalty
        critical_labels = {"threat", "malware_indicator", "evidence_tampering", "trafficking_signal"}
        if label in critical_labels and score >= 0.75:
            return "critical"
        if score >= 0.85:
            return "critical"
        if score >= 0.7:
            return "high"
        if score >= 0.5:
            return "medium"
        return "low"

    def predict(self, texts: list[str]) -> list[dict[str, Any]]:
        if not self.is_fitted:
            raise RuntimeError("Call fit() or load() before predict().")
        X_dense, X_nonneg = self._transform(texts, fit=False)
        fused = self._fuse(X_dense, X_nonneg)
        vote = self._soft_vote(X_dense, X_nonneg)
        meta_X = self._base_proba_matrix(X_dense, X_nonneg)
        stack = self.meta_model.predict_proba(meta_X)
        forensic_X = self.forensic.transform(texts)
        anomaly_scores = self.anomaly_model.decision_function(forensic_X)

        results = []
        for i, text in enumerate(texts):
            idx = int(np.argmax(fused[i]))
            label = self.classes_[idx]
            confidence = float(fused[i][idx])
            base_votes = {}
            for name, model in self.base_models.items():
                feats = X_nonneg[i : i + 1] if name == "multinomial_nb" else X_dense[i : i + 1]
                proba = model.predict_proba(feats)[0]
                base_votes[name] = {
                    cls: float(proba[j]) for j, cls in enumerate(self.classes_)
                }
            results.append(
                {
                    "label": label,
                    "confidence": confidence,
                    "risk_level": self._risk(label, confidence, float(anomaly_scores[i])),
                    "base_votes": base_votes,
                    "stacking_proba": {
                        cls: float(stack[i][j]) for j, cls in enumerate(self.classes_)
                    },
                    "soft_vote_proba": {
                        cls: float(vote[i][j]) for j, cls in enumerate(self.classes_)
                    },
                    "anomaly_score": float(anomaly_scores[i]),
                    "feature_highlights": self.forensic.highlight(text),
                }
            )
        return results

    def evaluate(self, texts: list[str], labels: list[str]) -> dict[str, Any]:
        preds = self.predict(texts)
        y_true = self.label_encoder.transform(labels)
        y_pred = self.label_encoder.transform([p["label"] for p in preds])
        return {
            "accuracy": float(accuracy_score(y_true, y_pred)),
            "macro_f1": float(f1_score(y_true, y_pred, average="macro")),
            "report": classification_report(
                y_true, y_pred, target_names=self.classes_, zero_division=0
            ),
        }

    def save(self, path: str | Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, path)

    @staticmethod
    def load(path: str | Path) -> "HybridStackedForensicEnsemble":
        return joblib.load(path)


def train_with_holdout(
    texts: list[str],
    labels: list[str],
    test_size: float = 0.25,
    random_state: int = 42,
) -> tuple[HybridStackedForensicEnsemble, dict[str, Any]]:
    X_train, X_test, y_train, y_test = train_test_split(
        texts, labels, test_size=test_size, random_state=random_state, stratify=labels
    )
    model = HybridStackedForensicEnsemble(random_state=random_state)
    train_metrics = model.fit(X_train, y_train)
    test_metrics = model.evaluate(X_test, y_test)
    return model, {"train": train_metrics, "test": test_metrics}
