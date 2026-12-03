"""Download OA papers focused on English + Indic languages for crime/NLP/forensics."""

from __future__ import annotations

import csv
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "papers" / "india"
OUT.mkdir(parents=True, exist_ok=True)

# English + Indic language resources (crime, hate, aggression, cyber, NLP)
PAPERS = [
    {"id": "IND_L01", "title": "IndicNLP Suite", "url": "https://arxiv.org/pdf/2005.00085"},
    {"id": "IND_L02", "title": "Hate Speech Hindi English Code Mixed", "url": "https://arxiv.org/pdf/1808.04444"},
    {"id": "IND_L03", "title": "Aggression Identification Social Media", "url": "https://arxiv.org/pdf/1803.08982"},
    {"id": "IND_L04", "title": "Code-Mixed Hate Speech Detection", "url": "https://arxiv.org/pdf/2102.09666"},
    {"id": "IND_L05", "title": "Offensive Language Multilingual", "url": "https://arxiv.org/pdf/2104.12239"},
    {"id": "IND_L06", "title": "Cyberbullying Detection Multilingual", "url": "https://arxiv.org/pdf/2207.03319"},
    {"id": "IND_L07", "title": "Hate Speech Detection Survey", "url": "https://arxiv.org/pdf/2202.07170"},
    {"id": "IND_L08", "title": "Fake News Detection India", "url": "https://arxiv.org/pdf/2005.07996"},
    {"id": "IND_L09", "title": "Roman Urdu Cybercrime PLMs", "url": "https://aclanthology.org/2024.lrec-main.422.pdf"},
    {"id": "IND_L10", "title": "Ensem_SLDR IT Act India", "url": "https://www.mecs-press.org/ijcnis/ijcnis-v14-n1/IJCNIS-V14-N1-7.pdf"},
    {"id": "IND_L11", "title": "ML Cybercrime India IOSR", "url": "https://iosrjournals.org/iosr-jce/papers/Vol26-issue2/Ser-3/H2602034149.pdf"},
    {"id": "IND_L12", "title": "Cybercrime Forensics AI India", "url": "https://arxiv.org/pdf/2512.15799"},
    {"id": "IND_L13", "title": "Fake Profiles Cyber Law", "url": "https://arxiv.org/pdf/1803.08810"},
    {"id": "IND_L14", "title": "IoT Cyber Crimes IT Act", "url": "https://arxiv.org/pdf/2009.05708"},
    {"id": "IND_L15", "title": "AI Cybersecurity Threats India Legal", "url": "https://arxiv.org/pdf/2601.03304"},
    {"id": "IND_L16", "title": "BERT Cybersecurity Text", "url": "https://arxiv.org/pdf/2106.10926"},
    {"id": "IND_L17", "title": "Phishing Detection Survey", "url": "https://arxiv.org/pdf/2101.04828"},
    {"id": "IND_L18", "title": "Digital Forensics AI Survey", "url": "https://arxiv.org/pdf/2105.01774"},
    {"id": "IND_L19", "title": "SMS Spam Detection", "url": "https://arxiv.org/pdf/1905.12690"},
    {"id": "IND_L20", "title": "Online Fraud Detection ML", "url": "https://arxiv.org/pdf/2009.07421"},
    {"id": "IND_L21", "title": "Crime Prediction ML Survey", "url": "https://arxiv.org/pdf/2206.00478"},
    {"id": "IND_L22", "title": "NLP Cyber Threat Intelligence", "url": "https://arxiv.org/pdf/2102.08807"},
    {"id": "IND_L23", "title": "Explainable AI Cybersecurity", "url": "https://arxiv.org/pdf/2104.14041"},
    {"id": "IND_L24", "title": "Social Media Crime Analysis", "url": "https://arxiv.org/pdf/1912.00572"},
    {"id": "IND_L25", "title": "Cyber Harassment Detection", "url": "https://arxiv.org/pdf/1803.09417"},
    {"id": "IND_L26", "title": "Intention Recognition Cybercrime", "url": "https://www.mdpi.com/2078-2489/15/5/263/pdf"},
    {"id": "IND_L27", "title": "AI Social Media Forensics", "url": "https://www.mdpi.com/2079-9292/13/9/1671/pdf"},
    {"id": "IND_L28", "title": "Hybrid DF Classification", "url": "https://www.mdpi.com/2079-9292/11/12/1903/pdf"},
    {"id": "IND_L29", "title": "AI ML Digital Forensics FSI", "url": "https://repository.londonmet.ac.uk/8914/8/1-s2.0-S2666281723001944-main.pdf"},
    {"id": "IND_L30", "title": "Sentiment DM Forensics", "url": "https://eprints.bbk.ac.uk/id/eprint/53681/1/harrys-sentiment-FSI-DI24.pdf"},
    {"id": "IND_L31", "title": "Forensic Translation Cybercrime", "url": "https://link.springer.com/content/pdf/10.1007/s11196-023-10102-2.pdf"},
    {"id": "IND_L32", "title": "Multilingual Forensic ASR", "url": "https://www.mdpi.com/1424-8220/23/4/1843/pdf"},
    {"id": "IND_L33", "title": "Image Forensics DL Survey", "url": "https://www.mdpi.com/2227-7390/11/14/3134/pdf"},
    {"id": "IND_L34", "title": "Source Image Forensics", "url": "https://www.mdpi.com/2313-433X/6/3/9/pdf"},
    {"id": "IND_L35", "title": "Arabic Multilingual Crime BERT", "url": "https://thesai.org/Downloads/Volume16No5/Paper_44-Fine_Tuning_Arabic_and_Multilingual_BERT_Models.pdf"},
    {"id": "IND_L36", "title": "Crime Classification ML", "url": "https://arxiv.org/pdf/2105.04985"},
    {"id": "IND_L37", "title": "Spatio Temporal Crime Prediction", "url": "https://arxiv.org/pdf/2106.01486"},
    {"id": "IND_L38", "title": "Deep Crime Hotspot", "url": "https://arxiv.org/pdf/1811.06837"},
    {"id": "IND_L39", "title": "Ransomware ML Survey", "url": "https://arxiv.org/pdf/2102.01687"},
    {"id": "IND_L40", "title": "Malware DL Survey", "url": "https://arxiv.org/pdf/2002.08609"},
    {"id": "IND_L41", "title": "Mobile Forensics Survey", "url": "https://arxiv.org/pdf/2109.09835"},
    {"id": "IND_L42", "title": "Cloud Forensics Survey", "url": "https://arxiv.org/pdf/1709.05300"},
    {"id": "IND_L43", "title": "Dark Web Cybercrime Survey", "url": "https://arxiv.org/pdf/2107.07356"},
    {"id": "IND_L44", "title": "OSINT Cybercrime", "url": "https://arxiv.org/pdf/2107.06087"},
    {"id": "IND_L45", "title": "Financial Fraud Ensemble", "url": "https://arxiv.org/pdf/2009.13609"},
    {"id": "IND_L46", "title": "Identity Theft Detection", "url": "https://arxiv.org/pdf/2101.06365"},
    {"id": "IND_L47", "title": "Transformer Security Apps", "url": "https://arxiv.org/pdf/2202.07757"},
    {"id": "IND_L48", "title": "GNN Cybersecurity", "url": "https://arxiv.org/pdf/2106.04742"},
    {"id": "IND_L49", "title": "Anomaly Detection Intrusion", "url": "https://arxiv.org/pdf/2004.07220"},
    {"id": "IND_L50", "title": "Multimodal Digital Forensics", "url": "https://arxiv.org/pdf/2103.03019"},
    {"id": "IND_L51", "title": "NCRB Table 9A.1 2023", "url": "https://www.ncrb.mha.gov.in/uploads/files/TABLE9A1.pdf"},
    {"id": "IND_L52", "title": "NCRB Table 9A.1 2024", "url": "https://www.ncrb.gov.in/uploads/files/TABLE9A12.pdf"},
    {"id": "IND_L53", "title": "NCRB CII 2024 Vol II", "url": "https://www.ncrb.mha.gov.in/uploads/files/2CrimeinIndia2024-VolumeII.pdf"},
    {"id": "IND_L54", "title": "NCRB CII 2023 Part II", "url": "https://www.ncrb.mha.gov.in/uploads/files/2CrimeinIndia2023PartII2.pdf"},
    {"id": "IND_L55", "title": "AI Anomaly Detection India Thesis", "url": "https://repository.rit.edu/cgi/viewcontent.cgi?article=13138&context=theses"},
]

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/122.0.0.0 Safari/537.36"


def is_pdf(path: Path) -> bool:
    try:
        return path.read_bytes()[:5] == b"%PDF-"
    except OSError:
        return False


def main() -> None:
    rows = []
    for i, item in enumerate(PAPERS, 1):
        fname = f"{item['id']}.pdf"
        out = OUT / fname
        print(f"[{i}/{len(PAPERS)}] {item['id']} {item['title']}")
        row = {**item, "file": fname, "ok": False, "bytes": 0, "error": ""}
        if out.exists() and is_pdf(out) and out.stat().st_size > 8000:
            row["ok"] = True
            row["bytes"] = out.stat().st_size
            row["error"] = "cached"
        else:
            try:
                req = urllib.request.Request(item["url"], headers={"User-Agent": UA, "Accept": "application/pdf,*/*"})
                with urllib.request.urlopen(req, timeout=90) as resp:
                    data = resp.read()
                out.write_bytes(data)
                if is_pdf(out) and out.stat().st_size > 5000:
                    row["ok"] = True
                    row["bytes"] = out.stat().st_size
                else:
                    row["error"] = "not_pdf"
                    out.unlink(missing_ok=True)
            except Exception as exc:  # noqa: BLE001
                row["error"] = str(exc)
                out.unlink(missing_ok=True)
        print("  ", "OK" if row["ok"] else f"FAIL {row['error'][:70]}", row["bytes"])
        rows.append(row)
        time.sleep(0.25)

    with (OUT / "INDIC_EN_PAPERS_CATALOG.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    ok = [r for r in rows if r["ok"]]
    summary = {"requested": len(rows), "ok": len(ok), "failed": len(rows) - len(ok)}
    (OUT / "indic_download_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    lines = [
        "# English + Indic Focused Papers / NCRB Docs",
        "",
        f"Downloaded **{len(ok)} / {len(rows)}** PDFs.",
        "",
        "| ID | Title | File | Bytes |",
        "|----|-------|------|------|",
    ]
    for r in ok:
        lines.append(f"| {r['id']} | {r['title']} | `{r['file']}` | {r['bytes']} |")
    (OUT / "README.md").write_text("\n".join(lines), encoding="utf-8")
    print(summary)


if __name__ == "__main__":
    main()
