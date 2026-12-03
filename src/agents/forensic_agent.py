from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import Any

from src.agents.base import BaseAgent

IOC_PATTERNS = {
    "urls": re.compile(r"https?://\S+|www\.\S+", re.I),
    "emails": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    "ipv4": re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    "crypto_wallets": re.compile(r"\b(?:bc1|[13])[a-zA-HJ-NP-Z0-9]{25,39}\b"),
    "hashes_md5": re.compile(r"\b[a-fA-F0-9]{32}\b"),
}


class ForensicEvidenceAgent(BaseAgent):
    name = "ForensicEvidenceAgent"
    role = "digital_forensics"

    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        texts: list[str] = context.get("texts", [])
        predictions = context.get("predictions", [])
        evidence_rows = []
        aggregate_iocs: dict[str, set[str]] = {k: set() for k in IOC_PATTERNS}

        for i, text in enumerate(texts):
            iocs = {}
            for name, pattern in IOC_PATTERNS.items():
                found = pattern.findall(text)
                iocs[name] = found
                aggregate_iocs[name].update(found)
            digest = hashlib.sha256(text.encode("utf-8", errors="ignore")).hexdigest()
            pred = predictions[i] if i < len(predictions) else None
            evidence_rows.append(
                {
                    "index": i,
                    "sha256": digest,
                    "length": len(text),
                    "iocs": iocs,
                    "predicted_label": getattr(pred, "label", None) if pred else None,
                    "risk_level": (
                        pred.risk_level.value if pred and hasattr(pred, "risk_level") else None
                    ),
                    "preservation_note": "hash-locked content fingerprint for chain-of-custody demo",
                }
            )

        findings = {
            "analyzed_at": datetime.now(timezone.utc).isoformat(),
            "item_count": len(texts),
            "ioc_summary": {k: sorted(v) for k, v in aggregate_iocs.items() if v},
            "evidence_items": evidence_rows,
            "integrity": "SHA-256 fingerprints generated for each evidence unit",
        }
        msg = self.message(
            f"Extracted IoCs from {len(texts)} evidence units and generated integrity hashes.",
            {"ioc_summary": findings["ioc_summary"]},
        )
        return {"forensic_findings": findings, "agent_messages": [msg]}
