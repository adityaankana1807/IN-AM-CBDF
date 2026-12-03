"""English + Indic audio transcription with optional Whisper / sidecar fallback."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# Whisper language codes useful for India
INDIC_WHISPER_LANGS = {
    "en",
    "hi",
    "bn",
    "ta",
    "te",
    "mr",
    "gu",
    "kn",
    "ml",
    "pa",
    "ur",
    "as",
    "or",
}


@dataclass
class TranscriptionResult:
    text: str
    language: str | None
    confidence: float
    engine: str
    segments: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


class AudioTranscriber:
    """
    Transcription backends (first available wins):
      1. openai-whisper / whisper
      2. Sidecar JSON/TXT next to the audio (for demos / offline labeled evidence)
      3. Explicit failure message (still returns acoustic-only path upstream)
    """

    def __init__(self, model_size: str = "tiny") -> None:
        self.model_size = model_size
        self._whisper_model = None
        self._engine = self._detect_engine()

    def _detect_engine(self) -> str:
        try:
            import whisper  # noqa: F401

            return "whisper"
        except Exception:
            return "sidecar"

    @property
    def engine(self) -> str:
        return self._engine

    def _load_whisper(self):
        if self._whisper_model is not None:
            return self._whisper_model
        import whisper

        self._whisper_model = whisper.load_model(self.model_size)
        return self._whisper_model

    def _sidecar(self, path: Path) -> TranscriptionResult | None:
        for ext in (".json", ".txt"):
            side = path.with_suffix(ext)
            if not side.exists():
                continue
            if ext == ".json":
                data = json.loads(side.read_text(encoding="utf-8"))
                text = data.get("text") or data.get("transcript") or ""
                return TranscriptionResult(
                    text=text.strip(),
                    language=data.get("language"),
                    confidence=float(data.get("confidence", 0.9)),
                    engine="sidecar_json",
                    segments=data.get("segments", []),
                    metadata={"sidecar": str(side)},
                )
            text = side.read_text(encoding="utf-8").strip()
            return TranscriptionResult(
                text=text,
                language=None,
                confidence=0.85,
                engine="sidecar_txt",
                metadata={"sidecar": str(side)},
            )
        return None

    def transcribe(self, path: str | Path, language_hint: str | None = None) -> TranscriptionResult:
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(path)

        # Prefer labeled sidecar when present (deterministic forensic demos)
        forced = os.environ.get("SAKSHYA_AUDIO_FORCE_SIDECAR", "").lower() in {"1", "true", "yes"}
        side = self._sidecar(path)
        if forced and side:
            return side

        if self._engine == "whisper":
            try:
                model = self._load_whisper()
                kwargs: dict[str, Any] = {"task": "transcribe", "fp16": False}
                if language_hint and language_hint in INDIC_WHISPER_LANGS:
                    kwargs["language"] = language_hint
                result = model.transcribe(str(path), **kwargs)
                text = (result.get("text") or "").strip()
                lang = result.get("language")
                segments = [
                    {
                        "start": s.get("start"),
                        "end": s.get("end"),
                        "text": (s.get("text") or "").strip(),
                    }
                    for s in result.get("segments", [])
                ]
                if text:
                    return TranscriptionResult(
                        text=text,
                        language=lang,
                        confidence=0.8,
                        engine=f"whisper:{self.model_size}",
                        segments=segments,
                    )
            except Exception as exc:  # noqa: BLE001
                if side:
                    side.metadata["whisper_error"] = str(exc)
                    return side
                raise RuntimeError(f"Whisper transcription failed: {exc}") from exc

        if side:
            return side

        raise RuntimeError(
            "No transcription engine available. Install openai-whisper "
            "(py -3 -m pip install -U openai-whisper) or provide a .txt/.json sidecar "
            "with the same basename as the audio file."
        )
