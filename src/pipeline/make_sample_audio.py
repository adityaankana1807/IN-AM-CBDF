"""Generate demo WAV evidence + sidecar transcripts (English / Indic scenarios)."""

from __future__ import annotations

import json
import math
import struct
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

OUT = ROOT / "data" / "audio_samples"


def write_tone_wav(path: Path, seconds: float = 2.0, freq: float = 220.0, rate: int = 16000) -> None:
    """Synthetic speech-like modulated tone (placeholder carrier for sidecar transcript)."""
    n = int(seconds * rate)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        frames = bytearray()
        for i in range(n):
            t = i / rate
            # amplitude envelope + slight FM to look less like a pure beep
            env = 0.35 * (0.55 + 0.45 * math.sin(2 * math.pi * 2.5 * t))
            val = env * math.sin(2 * math.pi * (freq + 30 * math.sin(2 * math.pi * 3 * t)) * t)
            frames += struct.pack("<h", int(max(-1, min(1, val)) * 32767))
        wf.writeframes(frames)


SAMPLES = [
    {
        "file": "en_phishing_call.wav",
        "language": "en",
        "text": "Urgent: click the secure bank link and share your password OTP to unlock the account.",
        "freq": 196,
    },
    {
        "file": "hi_fraud_call.wav",
        "language": "hi",
        "text": "पैसे भेजो तुरंत वरना आपका बैंक खाता ब्लॉक हो जाएगा। OTP भेजो।",
        "freq": 210,
    },
    {
        "file": "ta_threat_call.wav",
        "language": "ta",
        "text": "நீ காவல்துறையிடம் பேசினால் உன்னை முடித்துவிடுவேன். OTP அனுப்பு.",
        "freq": 240,
    },
    {
        "file": "en_tamper_talk.wav",
        "language": "en",
        "text": "Delete system logs and wipe the disk before cyber cell investigators arrive.",
        "freq": 180,
    },
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = []
    for s in SAMPLES:
        wav = OUT / s["file"]
        write_tone_wav(wav, seconds=2.2, freq=s["freq"])
        side = {
            "text": s["text"],
            "language": s["language"],
            "confidence": 0.92,
            "note": "Demo sidecar transcript for SAKSHYA audio pipeline (replace with Whisper ASR in production).",
        }
        wav.with_suffix(".json").write_text(json.dumps(side, ensure_ascii=False, indent=2), encoding="utf-8")
        manifest.append({"wav": str(wav), "language": s["language"], "text": s["text"]})
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(manifest)} sample audio files to {OUT}")


if __name__ == "__main__":
    main()
