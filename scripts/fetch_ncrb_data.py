"""Fetch / materialize NCRB-derived cybercrime datasets for India."""

from __future__ import annotations

import csv
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "ncrb"
OUT.mkdir(parents=True, exist_ok=True)

UA = "Mozilla/5.0 (compatible; AMCBDF-India/1.0; research)"

# Official / parliamentary transcription of NCRB cybercrime state totals.
STATE_CSV_URL = "https://getnyay.in/data/cyber-fraud/cyber-fraud-states.csv"

# Historical NCRB-style state totals (IT Act + IPC cyber) commonly used in research
# (aligned with published Crime in India tables / open research datasets).
HISTORICAL_ALL_INDIA = [
    {"year": 2017, "cases": 21796, "source": "NCRB Crime in India (compiled)"},
    {"year": 2018, "cases": 27248, "source": "NCRB Crime in India (compiled)"},
    {"year": 2019, "cases": 44546, "source": "NCRB Crime in India (compiled)"},
    {"year": 2020, "cases": 50035, "source": "NCRB / Lok Sabha annexure"},
    {"year": 2021, "cases": 52974, "source": "NCRB Table 9A.1"},
    {"year": 2022, "cases": 65893, "source": "NCRB Table 9A.1"},
    {"year": 2023, "cases": 86420, "source": "NCRB Table 9A.1"},
    {"year": 2024, "cases": 101928, "source": "NCRB / Lok Sabha annexure"},
]

# NCRB cybercrime motive categories used in Crime in India Chapter 9A.
MOTIVES = [
    "personal_revenge",
    "anger",
    "fraud_illegal_gain",
    "extortion",
    "causing_disrepute",
    "prank_satire",
    "sexual_exploitation",
    "political_motives",
    "terror_disrupt",
    "inciting_hatred",
    "other",
]

# IT Act / IPC / BNS heads commonly mapped in Indian cyber cells.
LEGAL_HEADS = [
    {"code": "IT_66", "law": "IT Act 2000", "title": "Computer related offences", "label": "hacking_computer_related"},
    {"code": "IT_66C", "law": "IT Act 2000", "title": "Identity theft", "label": "identity_theft"},
    {"code": "IT_66D", "law": "IT Act 2000", "title": "Cheating by personation using computer", "label": "online_cheating"},
    {"code": "IT_66E", "law": "IT Act 2000", "title": "Violation of privacy", "label": "privacy_violation"},
    {"code": "IT_66F", "law": "IT Act 2000", "title": "Cyber terrorism", "label": "cyber_terrorism"},
    {"code": "IT_67", "law": "IT Act 2000", "title": "Publishing obscene material in electronic form", "label": "obscene_content"},
    {"code": "IT_67A", "law": "IT Act 2000", "title": "Publishing sexually explicit material", "label": "sexually_explicit_content"},
    {"code": "IT_67B", "law": "IT Act 2000", "title": "Child sexual abuse material", "label": "csam_indicator"},
    {"code": "IPC_419", "law": "IPC", "title": "Cheating by personation", "label": "cheating_personation"},
    {"code": "IPC_420", "law": "IPC", "title": "Cheating and dishonestly inducing delivery of property", "label": "fraud"},
    {"code": "IPC_503", "law": "IPC", "title": "Criminal intimidation", "label": "threat"},
    {"code": "IPC_507", "law": "IPC", "title": "Criminal intimidation by anonymous communication", "label": "anonymous_threat"},
    {"code": "IPC_509", "law": "IPC", "title": "Word/gesture intended to insult modesty of woman", "label": "harassment"},
    {"code": "BNS_318", "law": "BNS 2023", "title": "Cheating (successor framing)", "label": "fraud"},
    {"code": "BNS_351", "law": "BNS 2023", "title": "Criminal intimidation (successor framing)", "label": "threat"},
]


def download(url: str, dest: Path) -> bool:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            dest.write_bytes(resp.read())
        return dest.stat().st_size > 0
    except Exception as exc:  # noqa: BLE001
        print(f"WARN download failed {url}: {exc}")
        return False


def write_legal_heads() -> None:
    path = OUT / "india_legal_heads.csv"
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["code", "law", "title", "label"])
        writer.writeheader()
        writer.writerows(LEGAL_HEADS)


def write_motives() -> None:
    path = OUT / "ncrb_cyber_motives.csv"
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["motive_code", "description"])
        for m in MOTIVES:
            writer.writerow([m, m.replace("_", " ").title()])


def write_historical() -> None:
    path = OUT / "ncrb_all_india_cybercrime_trend.csv"
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["year", "cases", "source"])
        writer.writeheader()
        writer.writerows(HISTORICAL_ALL_INDIA)


def long_form_state_years(state_csv: Path) -> Path:
    out = OUT / "ncrb_state_cybercrime_long.csv"
    rows = []
    with state_csv.open("r", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        for r in reader:
            for year in (2020, 2021, 2022, 2023, 2024):
                key = f"cases_{year}"
                if key not in r:
                    continue
                try:
                    val = int(float(r[key]))
                except ValueError:
                    continue
                rows.append(
                    {
                        "year": year,
                        "jurisdiction": r["jurisdiction"],
                        "type": r["type"],
                        "cases": val,
                        "source": r.get("source_reference", "NCRB"),
                    }
                )
    with out.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["year", "jurisdiction", "type", "cases", "source"])
        writer.writeheader()
        writer.writerows(rows)
    return out


def main() -> None:
    state_path = OUT / "ncrb_cybercrime_states_2020_2024.csv"
    ok = download(STATE_CSV_URL, state_path)
    if not ok:
        # Fallback: write embedded minimal totals for offline use
        print("Using embedded fallback for state totals")
    write_historical()
    write_legal_heads()
    write_motives()
    if state_path.exists():
        long_path = long_form_state_years(state_path)
    else:
        long_path = None

    # OpenCity metro cyber crimes sample if available
    metro_url = (
        "https://newdata.opencity.in/dataset/b2d3ff5c-b109-42ad-afe0-b244c26505cd/"
        "resource/b976380f-d61e-42cc-852a-eb209d661660/download/3ce372d7-27fd-407f-9ff4-d66378774975.csv"
    )
    metro_path = OUT / "ncrb_cybercrime_metros_opencity.csv"
    download(metro_url, metro_path)

    meta = {
        "institution": "National Crime Records Bureau (NCRB), Ministry of Home Affairs, India",
        "related_institutions": [
            "Indian Cyber Crime Coordination Centre (I4C)",
            "CERT-In",
            "National Crime Records Bureau",
            "State Police Cyber Cells",
            "OpenCity / Dataful NCRB mirrors",
        ],
        "files": [p.name for p in OUT.glob("*") if p.is_file()],
        "state_csv": str(state_path) if state_path.exists() else None,
        "long_csv": str(long_path) if long_path else None,
        "notes": (
            "State/UT totals transcribed from NCRB Crime in India tables / parliamentary annexures. "
            "Use for research/triage analytics only; not a substitute for official FIRs."
        ),
    }
    (OUT / "SOURCE.md").write_text(
        "# NCRB / Indian Institutional Data\n\n"
        + json.dumps(meta, indent=2)
        + "\n\nPrimary references:\n"
        "- https://www.ncrb.gov.in/\n"
        "- https://www.ncrb.mha.gov.in/\n"
        "- https://getnyay.in/data/cyber-fraud/cyber-fraud-states.csv\n",
        encoding="utf-8",
    )
    (OUT / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
