"""Map hybrid model labels → IT Act / IPC / BNS heads used in Indian cyber cells."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LegalMapping:
    label: str
    primary_sections: list[str]
    laws: list[str]
    ncrb_motive_hint: str
    severity: str


MAPPINGS: dict[str, LegalMapping] = {
    "benign": LegalMapping("benign", [], [], "other", "none"),
    "fraud": LegalMapping(
        "fraud",
        ["IT Act 66D", "IT Act 66C", "IPC 420", "BNS 318"],
        ["IT Act 2000", "IPC", "BNS 2023"],
        "fraud_illegal_gain",
        "high",
    ),
    "online_cheating": LegalMapping(
        "online_cheating",
        ["IT Act 66D", "IPC 419", "IPC 420"],
        ["IT Act 2000", "IPC"],
        "fraud_illegal_gain",
        "high",
    ),
    "identity_theft": LegalMapping(
        "identity_theft",
        ["IT Act 66C", "IPC 419"],
        ["IT Act 2000", "IPC"],
        "fraud_illegal_gain",
        "high",
    ),
    "phishing": LegalMapping(
        "phishing",
        ["IT Act 66C", "IT Act 66D", "IPC 420"],
        ["IT Act 2000", "IPC"],
        "fraud_illegal_gain",
        "high",
    ),
    "harassment": LegalMapping(
        "harassment",
        ["IPC 509", "IT Act 67", "BNS 79"],
        ["IPC", "IT Act 2000", "BNS 2023"],
        "causing_disrepute",
        "medium",
    ),
    "threat": LegalMapping(
        "threat",
        ["IPC 503", "IPC 507", "BNS 351"],
        ["IPC", "BNS 2023"],
        "extortion",
        "high",
    ),
    "obscene_content": LegalMapping(
        "obscene_content",
        ["IT Act 67", "IT Act 67A"],
        ["IT Act 2000"],
        "sexual_exploitation",
        "high",
    ),
    "hacking_computer_related": LegalMapping(
        "hacking_computer_related",
        ["IT Act 66", "IT Act 43"],
        ["IT Act 2000"],
        "other",
        "high",
    ),
    "malware_indicator": LegalMapping(
        "malware_indicator",
        ["IT Act 66", "IT Act 43"],
        ["IT Act 2000"],
        "terror_disrupt",
        "critical",
    ),
    "evidence_tampering": LegalMapping(
        "evidence_tampering",
        ["IT Act 65", "IPC 201", "BNS 238"],
        ["IT Act 2000", "IPC", "BNS 2023"],
        "other",
        "critical",
    ),
    "trafficking_signal": LegalMapping(
        "trafficking_signal",
        ["IT Act 67B", "IPC 370", "BNS 143"],
        ["IT Act 2000", "IPC", "BNS 2023"],
        "sexual_exploitation",
        "critical",
    ),
    "cyber_terrorism": LegalMapping(
        "cyber_terrorism",
        ["IT Act 66F"],
        ["IT Act 2000"],
        "terror_disrupt",
        "critical",
    ),
}


class IndiaLegalMapper:
    def map_label(self, label: str) -> LegalMapping:
        return MAPPINGS.get(label, LegalMapping(label, [], [], "other", "medium"))

    def enrich(self, label: str, confidence: float) -> dict:
        m = self.map_label(label)
        return {
            "behaviour_label": label,
            "confidence": confidence,
            "suggested_sections": m.primary_sections,
            "laws": m.laws,
            "ncrb_motive_hint": m.ncrb_motive_hint,
            "legal_severity_hint": m.severity,
            "disclaimer": "Advisory mapping for research triage only — not a legal determination.",
        }
