#!/usr/bin/env python
"""CLI entrypoint for the AM-CBDF platform."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Optional

import typer
import uvicorn
from rich.console import Console

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

app = typer.Typer(
    add_completion=False,
    help="AI-Driven Multilingual Crime Behaviour & Digital-Forensic Evidence Analysis Platform",
)
console = Console()


@app.command()
def train():
    """Train the hybrid multi-algorithm ensemble."""
    from src.pipeline.train import main as train_main

    train_main()


@app.command()
def demo():
    """Run the multi-agent end-to-end demonstration."""
    from src.pipeline.demo import main as demo_main

    demo_main()


@app.command()
def analyze(
    text: list[str] = typer.Option(..., "--text", "-t", help="Evidence text (repeatable)"),
    case_id: str = typer.Option("CLI-CASE", "--case-id"),
):
    """Analyze one or more evidence texts via the agent orchestrator."""
    from src.agents.orchestrator import OrchestratorAgent
    from src.core.schemas import AnalysisRequest

    orch = OrchestratorAgent()
    result = orch.analyze(AnalysisRequest(case_id=case_id, texts=list(text)))
    console.print_json(json.dumps(result.model_dump(mode="json"), ensure_ascii=False))


@app.command()
def serve(host: str = "127.0.0.1", port: int = 8000, reload: bool = False):
    """Start the SAKSHYA website + API on localhost."""
    console.print(f"[green]SAKSHYA website[/green] → http://{host}:{port}/")
    console.print(f"[dim]API docs[/dim] → http://{host}:{port}/docs")
    uvicorn.run("src.api.app:app", host=host, port=port, reload=reload)


@app.command("list-papers")
def list_papers():
    """List open-access research PDFs stored in papers/ (incl. India/Indic)."""
    papers = sorted((ROOT / "papers").rglob("*.pdf"))
    if not papers:
        console.print("[yellow]No PDFs found in papers/[/yellow]")
        raise typer.Exit(code=1)
    for p in papers:
        rel = p.relative_to(ROOT / "papers")
        console.print(f"{rel} ({p.stat().st_size:,} bytes)")


@app.command("fetch-india")
def fetch_india():
    """Fetch NCRB datasets and English+Indic research PDFs."""
    import runpy

    console.print("[bold]Fetching NCRB / institutional data...[/bold]")
    runpy.run_path(str(ROOT / "scripts" / "fetch_ncrb_data.py"), run_name="__main__")
    console.print("[bold]Downloading English + Indic / India papers...[/bold]")
    runpy.run_path(str(ROOT / "scripts" / "download_indic_papers.py"), run_name="__main__")


@app.command("ncrb")
def ncrb_snapshot():
    """Show NCRB cybercrime snapshot from local data."""
    from src.india.ncrb_analytics import NCRBAnalytics

    console.print_json(json.dumps(NCRBAnalytics().snapshot(), ensure_ascii=False))


@app.command("make-audio")
def make_audio():
    """Generate demo WAV evidence + sidecar transcripts."""
    from src.pipeline.make_sample_audio import main as make_main

    make_main()


@app.command("audio-demo")
def audio_demo(
    path: Optional[str] = typer.Option(None, "--path", "-p", help="Audio file path"),
    sample: str = typer.Option("hi_fraud_call.wav", "--sample", "-s"),
):
    """Run audio → language → crime → forensic pipeline on a file or demo sample."""
    from src.agents.orchestrator import OrchestratorAgent
    from src.core.schemas import AnalysisRequest

    audio_path = Path(path) if path else ROOT / "data" / "audio_samples" / sample
    if not audio_path.exists():
        console.print("[yellow]Sample missing — generating demos…[/yellow]")
        from src.pipeline.make_sample_audio import main as make_main

        make_main()
        audio_path = ROOT / "data" / "audio_samples" / sample
    orch = OrchestratorAgent()
    result = orch.analyze(AnalysisRequest(case_id="AUDIO-DEMO", texts=[]), audio_paths=[str(audio_path)])
    console.print_json(json.dumps(result.model_dump(mode="json"), ensure_ascii=False))


if __name__ == "__main__":
    app()
