"""Lightweight acoustic forensic features from WAV audio (no ML deps)."""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path
from typing import Any


class AcousticForensics:
    """Extract basic digital-forensic audio signals for triage reports."""

    def analyze(self, path: str | Path) -> dict[str, Any]:
        path = Path(path)
        if path.suffix.lower() != ".wav":
            return {
                "path": str(path),
                "format": path.suffix.lower().lstrip(".") or "unknown",
                "note": "Detailed acoustics currently computed for WAV; other formats go through transcription only.",
                "sha256": self._sha256(path),
                "size_bytes": path.stat().st_size if path.exists() else 0,
            }

        with wave.open(str(path), "rb") as wf:
            channels = wf.getnchannels()
            sampwidth = wf.getsampwidth()
            framerate = wf.getframerate()
            nframes = wf.getnframes()
            duration = nframes / float(framerate) if framerate else 0.0
            raw = wf.readframes(nframes)

        samples = self._to_mono_floats(raw, channels, sampwidth)
        if not samples:
            return {"path": str(path), "duration_sec": duration, "empty": True}

        abs_vals = [abs(x) for x in samples]
        peak = max(abs_vals)
        rms = math.sqrt(sum(x * x for x in samples) / len(samples))
        zcr = self._zero_crossing_rate(samples)
        silence_ratio = sum(1 for x in abs_vals if x < 0.02) / len(abs_vals)
        clipping = sum(1 for x in abs_vals if x >= 0.98) / len(abs_vals)

        return {
            "path": str(path),
            "format": "wav",
            "channels": channels,
            "sample_width_bytes": sampwidth,
            "sample_rate_hz": framerate,
            "duration_sec": round(duration, 3),
            "rms_energy": round(rms, 5),
            "peak_amplitude": round(peak, 5),
            "zero_crossing_rate": round(zcr, 5),
            "silence_ratio": round(silence_ratio, 4),
            "clipping_ratio": round(clipping, 5),
            "possible_edit_hint": silence_ratio > 0.55 or clipping > 0.01,
            "sha256": self._sha256(path),
            "size_bytes": path.stat().st_size,
        }

    @staticmethod
    def _sha256(path: Path) -> str:
        import hashlib

        h = hashlib.sha256()
        with path.open("rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()

    @staticmethod
    def _to_mono_floats(raw: bytes, channels: int, sampwidth: int) -> list[float]:
        if sampwidth == 1:
            fmt = f"{len(raw)}B"
            vals = struct.unpack(fmt, raw)
            floats = [(v - 128) / 128.0 for v in vals]
        elif sampwidth == 2:
            count = len(raw) // 2
            fmt = f"<{count}h"
            vals = struct.unpack(fmt, raw)
            floats = [v / 32768.0 for v in vals]
        else:
            return []
        if channels <= 1:
            return floats
        mono = []
        for i in range(0, len(floats), channels):
            frame = floats[i : i + channels]
            mono.append(sum(frame) / len(frame))
        return mono

    @staticmethod
    def _zero_crossing_rate(samples: list[float]) -> float:
        if len(samples) < 2:
            return 0.0
        crosses = sum(1 for i in range(1, len(samples)) if (samples[i - 1] >= 0) != (samples[i] >= 0))
        return crosses / (len(samples) - 1)
