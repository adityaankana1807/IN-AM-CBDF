"""Handcrafted forensic & behavioural linguistic features fused into the hybrid model."""

from __future__ import annotations

import math
import re
from collections import Counter

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

URL_RE = re.compile(r"https?://\S+|www\.\S+", re.I)
EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
PHONE_RE = re.compile(r"\b(?:\+?\d[\d\s\-()]{7,}\d)\b")
MONEY_RE = re.compile(r"(?:\$|€|£|₹|btc|usdt|wallet)\s?\d[\d,.]*(?:k|m)?", re.I)
THREAT_RE = re.compile(
    r"\b(kill|murder|bomb|attack|hack|leak|expose|revenge|threat|hurt|weapon)\b", re.I
)
FRAUD_RE = re.compile(
    r"\b(otp|password|bank|transfer|lottery|prize|urgent|verify|account|gift.?card)\b", re.I
)
HARASS_RE = re.compile(r"\b(stupid|idiot|hate|stalk|shame|die|slut|abuse)\b", re.I)
PHISH_RE = re.compile(r"\b(click|login|credential|suspend|confirm|reset|secure.?link)\b", re.I)
TAMPER_RE = re.compile(r"\b(delete|wipe|overwrite|alter|forge|timestamp|anti.?forensic)\b", re.I)
CAPS_WORD_RE = re.compile(r"\b[A-Z]{3,}\b")


def _shannon_entropy(text: str) -> float:
    if not text:
        return 0.0
    counts = Counter(text)
    n = len(text)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


class ForensicFeatureExtractor(BaseEstimator, TransformerMixin):
    """Domain forensic signals used alongside TF-IDF in the hybrid ensemble."""

    feature_names_ = [
        "char_len",
        "word_len",
        "avg_word_len",
        "digit_ratio",
        "upper_ratio",
        "punct_ratio",
        "url_count",
        "email_count",
        "phone_count",
        "money_hits",
        "threat_hits",
        "fraud_hits",
        "harass_hits",
        "phish_hits",
        "tamper_hits",
        "caps_words",
        "exclaim_count",
        "question_count",
        "entropy",
        "unique_word_ratio",
    ]

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        rows = []
        for raw in X:
            text = raw if isinstance(raw, str) else str(raw)
            words = re.findall(r"\w+", text, flags=re.UNICODE)
            n_chars = max(len(text), 1)
            n_words = max(len(words), 1)
            digits = sum(ch.isdigit() for ch in text)
            upper = sum(ch.isupper() for ch in text)
            punct = sum(not ch.isalnum() and not ch.isspace() for ch in text)
            row = [
                len(text),
                len(words),
                (sum(len(w) for w in words) / n_words) if words else 0.0,
                digits / n_chars,
                upper / n_chars,
                punct / n_chars,
                len(URL_RE.findall(text)),
                len(EMAIL_RE.findall(text)),
                len(PHONE_RE.findall(text)),
                len(MONEY_RE.findall(text)),
                len(THREAT_RE.findall(text)),
                len(FRAUD_RE.findall(text)),
                len(HARASS_RE.findall(text)),
                len(PHISH_RE.findall(text)),
                len(TAMPER_RE.findall(text)),
                len(CAPS_WORD_RE.findall(text)),
                text.count("!"),
                text.count("?"),
                _shannon_entropy(text),
                (len(set(w.lower() for w in words)) / n_words) if words else 0.0,
            ]
            rows.append(row)
        return np.asarray(rows, dtype=float)

    def highlight(self, text: str, top_k: int = 6) -> list[str]:
        vec = self.transform([text])[0]
        pairs = sorted(zip(self.feature_names_, vec), key=lambda x: abs(x[1]), reverse=True)
        return [f"{name}={value:.3f}" for name, value in pairs[:top_k] if value != 0]
