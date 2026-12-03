from __future__ import annotations

from pathlib import Path
from typing import Any

from src.agents.base import BaseAgent
from src.audio.acoustics import AcousticForensics
from src.audio.transcriber import AudioTranscriber


class AudioAgent(BaseAgent):
    name = "AudioAgent"
    role = "audio_forensics_asr"

    def __init__(self, model_size: str = "tiny") -> None:
        self.transcriber = AudioTranscriber(model_size=model_size)
        self.acoustics = AcousticForensics()

    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        audio_paths: list[str] = context.get("audio_paths", [])
        language_hint = context.get("target_language")
        transcripts: list[str] = []
        audio_findings: list[dict[str, Any]] = []

        for raw in audio_paths:
            path = Path(raw)
            acoustic = self.acoustics.analyze(path)
            try:
                tr = self.transcriber.transcribe(path, language_hint=language_hint if language_hint != "en" else None)
                item = {
                    "path": str(path),
                    "transcript": tr.text,
                    "asr_language": tr.language,
                    "asr_confidence": tr.confidence,
                    "engine": tr.engine,
                    "segments": tr.segments,
                    "acoustics": acoustic,
                    "status": "ok",
                }
                if tr.text:
                    transcripts.append(tr.text)
            except Exception as exc:  # noqa: BLE001
                item = {
                    "path": str(path),
                    "transcript": "",
                    "acoustics": acoustic,
                    "status": "error",
                    "error": str(exc),
                }
            audio_findings.append(item)

        msg = self.message(
            f"Processed {len(audio_paths)} audio file(s); transcribed {len(transcripts)} via {self.transcriber.engine}.",
            {"audio_findings": audio_findings, "engine": self.transcriber.engine},
        )
        # Merge transcripts into texts for downstream language/crime agents
        existing = list(context.get("texts", []))
        return {
            "texts": existing + transcripts,
            "audio_transcripts": transcripts,
            "audio_findings": audio_findings,
            "agent_messages": [msg],
        }
