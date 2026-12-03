from __future__ import annotations

from pathlib import Path
from typing import Any

from src.agents.audio_agent import AudioAgent
from src.agents.crime_agent import CrimeBehaviourAgent
from src.agents.forensic_agent import ForensicEvidenceAgent
from src.agents.language_agent import LanguageAgent
from src.agents.reporting_agent import ReportingAgent
from src.algorithms.hybrid_ensemble import HybridStackedForensicEnsemble
from src.core.config import load_config
from src.core.schemas import AnalysisRequest, AnalysisResult, AgentMessage


class OrchestratorAgent:
    """Coordinates Audio → Language → Crime Behaviour → Forensic → Reporting agents."""

    name = "OrchestratorAgent"
    role = "coordinator"

    def __init__(
        self,
        model: HybridStackedForensicEnsemble | None = None,
        config_path: str | Path | None = None,
    ) -> None:
        self.config = load_config(config_path)
        models_dir = Path(self.config["paths"]["models_dir"])
        model_path = models_dir / "hybrid_stacked_forensic.joblib"
        if model is not None:
            self.model = model
        elif model_path.exists():
            self.model = HybridStackedForensicEnsemble.load(model_path)
        else:
            raise FileNotFoundError(
                f"No trained model at {model_path}. Run: python -m src.pipeline.train"
            )
        self.audio_agent = AudioAgent()
        self.language_agent = LanguageAgent()
        self.crime_agent = CrimeBehaviourAgent(self.model)
        self.forensic_agent = ForensicEvidenceAgent()
        self.reporting_agent = ReportingAgent(self.config["paths"]["reports_dir"])

    def analyze(
        self,
        request: AnalysisRequest,
        audio_paths: list[str] | None = None,
    ) -> AnalysisResult:
        texts = list(request.texts)
        for item in request.evidence:
            texts.append(item.content)

        context: dict[str, Any] = {
            "case_id": request.case_id,
            "texts": texts,
            "audio_paths": list(audio_paths or []),
            "target_language": request.target_language,
        }
        n_units = len(texts) + len(context["audio_paths"])
        trace: list[AgentMessage] = [
            AgentMessage(
                agent=self.name,
                role=self.role,
                content=f"Starting multi-agent analysis for case {request.case_id} ({n_units} units).",
            )
        ]

        if context["audio_paths"]:
            audio_out = self.audio_agent.run(context)
            context.update(audio_out)
            trace.extend(audio_out["agent_messages"])

        if not context.get("texts"):
            trace.append(
                AgentMessage(
                    agent=self.name,
                    role=self.role,
                    content="No text or audio transcripts available to classify.",
                )
            )
            return AnalysisResult(
                case_id=request.case_id,
                status="empty",
                agent_trace=trace,
                forensic_findings={"audio_findings": context.get("audio_findings", [])},
            )

        lang_out = self.language_agent.run(context)
        context.update(lang_out)
        trace.extend(lang_out["agent_messages"])

        crime_out = self.crime_agent.run(context)
        context.update(crime_out)
        trace.extend(crime_out["agent_messages"])

        forensic_out = self.forensic_agent.run(context)
        context.update(forensic_out)
        # Attach audio acoustics into forensic findings
        findings = dict(context.get("forensic_findings") or {})
        if context.get("audio_findings"):
            findings["audio_findings"] = context["audio_findings"]
        context["forensic_findings"] = findings
        trace.extend(forensic_out["agent_messages"])

        report_out = self.reporting_agent.run(context)
        context.update(report_out)
        trace.extend(report_out["agent_messages"])

        trace.append(
            AgentMessage(
                agent=self.name,
                role=self.role,
                content="Pipeline complete: audio → language → hybrid crime classification → forensic IoC → report.",
            )
        )

        return AnalysisResult(
            case_id=request.case_id,
            status="completed",
            detected_languages=context.get("detected_languages", []),
            predictions=context.get("predictions", []),
            forensic_findings=context.get("forensic_findings", {}),
            behaviour_profile=context.get("behaviour_profile", {}),
            agent_trace=trace,
            report_path=context.get("report_path"),
        )
