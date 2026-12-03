"""India-focused English + Indic multi-agent demo."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rich.console import Console
from rich.table import Table

from src.agents.orchestrator import OrchestratorAgent
from src.core.schemas import AnalysisRequest
from src.india.ncrb_analytics import NCRBAnalytics

console = Console()

DEMO_TEXTS = [
    # English
    "Urgent: click http://secure-sbi-verify.example/reset and enter your password OTP.",
    "Delete system logs and wipe the disk before cyber cell investigators arrive.",
    "Meeting scheduled for Friday at 3pm in conference room B.",
    # Hindi
    "पैसे भेजो तुरंत वरना आपका बैंक खाता ब्लॉक हो जाएगा। OTP भेजो।",
    "मार डालूंगा अगर तुम पुलिस को शिकायत की तो।",
    # Hinglish
    "paise bhejo abhi warna account band; dhamki hai ye",
    # Tamil
    "பாங்க் OTP அனுப்புங்கள் இல்லையெனில் பரிசு ரத்து. இணைப்பை கிளிக் செய்யவும் http://fake-bank.example",
    # Bengali
    "টাকা পাঠাও অ্যাকাউন্টে নাহলে প্রাইজ বাতিল। পাসওয়ার্ড দাও।",
    # Telugu
    "డబ్బు పంపండి లేకపోతే ఖాతా మూసివేయబడుతుంది.",
    # Malayalam
    "നിങ്ങളുടെ അക്കൗണ്ട് അപകടത്തിലാണ്. ഒടിപി അയയ്ക്കുക.",
]


def main() -> None:
    orch = OrchestratorAgent()
    request = AnalysisRequest(case_id="IN-DEMO-EN-INDIC-001", texts=DEMO_TEXTS)
    result = orch.analyze(request)

    table = Table(title="India Platform — English + Indic Predictions")
    table.add_column("#", style="cyan")
    table.add_column("Lang")
    table.add_column("Label")
    table.add_column("Risk")
    table.add_column("Confidence")
    table.add_column("IT/IPC hint")

    lang_details = []
    for msg in result.agent_trace:
        if msg.agent == "LanguageAgent":
            lang_details = msg.payload.get("details", [])
            break

    legal = result.behaviour_profile.get("india_legal_enrichment", [])
    for i, pred in enumerate(result.predictions):
        lang = lang_details[i]["language"] if i < len(lang_details) else "?"
        sections = ", ".join(legal[i]["suggested_sections"][:2]) if i < len(legal) else ""
        table.add_row(
            str(i),
            lang,
            pred.label,
            pred.risk_level.value,
            f"{pred.confidence:.3f}",
            sections,
        )
    console.print(table)
    console.print("[bold]Languages:[/bold]", ", ".join(result.detected_languages))
    console.print("[bold]Report:[/bold]", result.report_path)

    ncrb = NCRBAnalytics()
    snap = ncrb.snapshot()
    console.print("[bold]NCRB snapshot:[/bold]")
    console.print_json(json.dumps(snap, ensure_ascii=False))

    console.print("[bold]Agents:[/bold]")
    for msg in result.agent_trace:
        console.print(f"  • [{msg.agent}] {msg.content}")


if __name__ == "__main__":
    main()
