from __future__ import annotations

import shutil
import sys
import uuid
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agents.orchestrator import OrchestratorAgent
from src.core.config import load_config
from src.core.schemas import AnalysisRequest, AnalysisResult
from src.india.ncrb_analytics import NCRBAnalytics

WEB_DIR = ROOT / "web"
UPLOAD_DIR = ROOT / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="SAKSHYA Platform",
    description="India AI Multilingual Crime Behaviour & Digital-Forensic Evidence Analysis (English + Indic + Audio)",
    version="1.2.0",
)


@lru_cache(maxsize=1)
def get_orchestrator() -> OrchestratorAgent:
    return OrchestratorAgent()


@app.get("/health")
def health():
    cfg = load_config()
    return {
        "status": "ok",
        "brand": "SAKSHYA",
        "platform": cfg["platform"]["name"],
        "version": "1.2.0",
        "algorithm": cfg["hybrid_algorithm"]["name"],
        "language_policy": cfg["platform"].get("language_policy"),
        "audio": True,
    }


@app.post("/analyze", response_model=AnalysisResult)
def analyze(request: AnalysisRequest):
    try:
        orch = get_orchestrator()
        return orch.analyze(request)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/analyze/audio")
async def analyze_audio(
    case_id: str = Form("AUDIO-CASE"),
    language_hint: str = Form(""),
    files: list[UploadFile] = File(...),
    extra_text: str = Form(""),
):
    """Upload one or more audio files (wav/mp3/m4a/webm/ogg) for ASR + crime/forensic analysis."""
    if not files:
        raise HTTPException(status_code=400, detail="No audio files uploaded")

    saved: list[str] = []
    batch = uuid.uuid4().hex[:10]
    batch_dir = UPLOAD_DIR / batch
    batch_dir.mkdir(parents=True, exist_ok=True)

    try:
        for f in files:
            suffix = Path(f.filename or "audio.wav").suffix.lower() or ".wav"
            if suffix not in {".wav", ".mp3", ".m4a", ".webm", ".ogg", ".flac", ".mp4"}:
                raise HTTPException(status_code=400, detail=f"Unsupported audio type: {suffix}")
            dest = batch_dir / f"{uuid.uuid4().hex}{suffix}"
            with dest.open("wb") as out:
                shutil.copyfileobj(f.file, out)
            saved.append(str(dest))

        texts = [t.strip() for t in extra_text.splitlines() if t.strip()]
        orch = get_orchestrator()
        result = orch.analyze(
            AnalysisRequest(
                case_id=case_id,
                texts=texts,
                target_language=language_hint or "en",
            ),
            audio_paths=saved,
        )
        payload = result.model_dump(mode="json")
        payload["uploaded_files"] = [Path(p).name for p in saved]
        return JSONResponse(payload)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/audio/samples")
def audio_samples():
    sample_dir = ROOT / "data" / "audio_samples"
    if not sample_dir.exists():
        return {"samples": []}
    samples = []
    for wav in sorted(sample_dir.glob("*.wav")):
        side = wav.with_suffix(".json")
        samples.append(
            {
                "name": wav.name,
                "path": str(wav),
                "url": f"/api/audio/sample/{wav.name}",
                "has_transcript_sidecar": side.exists(),
            }
        )
    return {"samples": samples}


@app.get("/api/audio/sample/{name}")
def get_sample(name: str):
    path = ROOT / "data" / "audio_samples" / name
    if not path.exists() or path.suffix.lower() != ".wav":
        raise HTTPException(status_code=404, detail="Sample not found")
    return FileResponse(path, media_type="audio/wav", filename=name)


@app.post("/api/audio/analyze-sample")
def analyze_sample(name: str = Form(...), case_id: str = Form("AUDIO-SAMPLE")):
    path = ROOT / "data" / "audio_samples" / name
    if not path.exists():
        raise HTTPException(status_code=404, detail="Sample not found")
    orch = get_orchestrator()
    result = orch.analyze(AnalysisRequest(case_id=case_id, texts=[]), audio_paths=[str(path)])
    return result


@app.get("/api/ncrb")
def ncrb_snapshot():
    return NCRBAnalytics().snapshot()


@app.get("/papers")
def list_papers():
    cfg = load_config()
    papers_dir = Path(cfg["paths"]["papers_dir"])
    india_dir = Path(cfg["paths"].get("india_papers_dir", papers_dir / "india"))
    root_pdfs = sorted(p.name for p in papers_dir.glob("*.pdf"))
    india_pdfs = sorted(p.name for p in india_dir.glob("*.pdf")) if india_dir.exists() else []
    return JSONResponse(
        {
            "count": len(root_pdfs) + len(india_pdfs),
            "pdfs": root_pdfs,
            "india_pdfs": india_pdfs,
        }
    )


@app.get("/")
def home():
    index = WEB_DIR / "index.html"
    if not index.exists():
        raise HTTPException(status_code=404, detail="Website not found. Expected web/index.html")
    return FileResponse(index)


if WEB_DIR.exists():
    app.mount("/css", StaticFiles(directory=WEB_DIR / "css"), name="css")
    app.mount("/js", StaticFiles(directory=WEB_DIR / "js"), name="js")
    assets = WEB_DIR / "assets"
    if assets.exists():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")
