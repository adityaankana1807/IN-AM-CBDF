from __future__ import annotations

from collections import Counter
from typing import Any

from src.agents.base import BaseAgent
from src.algorithms.hybrid_ensemble import HybridStackedForensicEnsemble
from src.core.schemas import HybridPrediction, RiskLevel
from src.india.legal_map import IndiaLegalMapper


class CrimeBehaviourAgent(BaseAgent):
    name = "CrimeBehaviourAgent"
    role = "india_behaviour_classifier"

    def __init__(self, model: HybridStackedForensicEnsemble) -> None:
        self.model = model
        self.legal = IndiaLegalMapper()

    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        texts: list[str] = context.get("normalized_texts") or context.get("texts", [])
        raw_preds = self.model.predict(texts)
        predictions = []
        legal_enrichment = []
        for p in raw_preds:
            pred = HybridPrediction(
                label=p["label"],
                confidence=p["confidence"],
                risk_level=RiskLevel(p["risk_level"]),
                base_votes=p["base_votes"],
                stacking_proba=p["stacking_proba"],
                anomaly_score=p["anomaly_score"],
                feature_highlights=p["feature_highlights"],
            )
            predictions.append(pred)
            legal_enrichment.append(self.legal.enrich(pred.label, pred.confidence))

        label_counts = Counter(p.label for p in predictions)
        high_risk = sum(
            1 for p in predictions if p.risk_level in (RiskLevel.HIGH, RiskLevel.CRITICAL)
        )
        behaviour_profile = {
            "dominant_behaviours": dict(label_counts.most_common()),
            "high_risk_items": high_risk,
            "avg_confidence": float(
                sum(p.confidence for p in predictions) / max(len(predictions), 1)
            ),
            "avg_anomaly": float(
                sum(p.anomaly_score for p in predictions) / max(len(predictions), 1)
            ),
            "india_legal_enrichment": legal_enrichment,
        }
        msg = self.message(
            "Hybrid ensemble classified English/Indic behaviours and mapped IT Act/IPC/BNS heads.",
            {"behaviour_profile": behaviour_profile},
        )
        return {
            "predictions": predictions,
            "behaviour_profile": behaviour_profile,
            "legal_enrichment": legal_enrichment,
            "agent_messages": [msg],
        }
