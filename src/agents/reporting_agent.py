from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.agents.base import BaseAgent


class ReportingAgent(BaseAgent):
    name = "ReportingAgent"
    role = "case_reporter"

    def __init__(self, reports_dir: str | Path) -> None:
        self.reports_dir = Path(reports_dir)
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        case_id = context.get("case_id", "case")
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        out = self.reports_dir / f"{case_id}_{stamp}.json"

        serializable_preds = []
        for p in context.get("predictions", []):
            if hasattr(p, "model_dump"):
                serializable_preds.append(p.model_dump(mode="json"))
            else:
                serializable_preds.append(p)

        report = {
            "case_id": case_id,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "detected_languages": context.get("detected_languages", []),
            "behaviour_profile": context.get("behaviour_profile", {}),
            "predictions": serializable_preds,
            "forensic_findings": context.get("forensic_findings", {}),
            "algorithm": "HybridStackedForensicEnsemble (LR+RF+GB+SVM+NB + IsolationForest stacking)",
        }
        out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        msg = self.message(f"Wrote case report to {out}", {"report_path": str(out)})
        return {"report_path": str(out), "agent_messages": [msg]}
