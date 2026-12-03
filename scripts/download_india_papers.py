"""Download open-access / freely available research PDFs related to Indian crime,
NCRB analytics, cybercrime (IT Act/IPC), digital forensics, and multilingual detection.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "papers" / "india"
OUT.mkdir(parents=True, exist_ok=True)

# Curated India-focused OA / free PDF sources (aim >= 50 successful downloads).
PAPERS: list[dict[str, str]] = [
    # Existing / core India cybercrime & forensics
    {"id": "IN01", "title": "Harnessing ML to Combat Cybercrime in India", "venue": "IOSR-JCE", "url": "https://iosrjournals.org/iosr-jce/papers/Vol26-issue2/Ser-3/H2602034149.pdf"},
    {"id": "IN02", "title": "Ensem_SLDR Cybercrime IT Act Classification India", "venue": "IJCNIS", "url": "https://www.mecs-press.org/ijcnis/ijcnis-v14-n1/IJCNIS-V14-N1-7.pdf"},
    {"id": "IN03", "title": "Cybercrime and Computer Forensics AI in India", "venue": "arXiv", "url": "https://arxiv.org/pdf/2512.15799"},
    {"id": "IN04", "title": "AI-Driven Cybersecurity Threats Legal India", "venue": "arXiv", "url": "https://arxiv.org/pdf/2601.03304"},
    {"id": "IN05", "title": "Cyber Crimes on IoT Review IT Act India", "venue": "arXiv", "url": "https://arxiv.org/pdf/2009.05708"},
    {"id": "IN06", "title": "Fake Profiles OSNs and Cyber Law India", "venue": "arXiv", "url": "https://arxiv.org/pdf/1803.08810"},
    {"id": "IN07", "title": "Arabic Multilingual BERT Crime Classification", "venue": "IJACSA", "url": "https://thesai.org/Downloads/Volume16No5/Paper_44-Fine_Tuning_Arabic_and_Multilingual_BERT_Models.pdf"},
    {"id": "IN08", "title": "Roman Urdu Cybercrime PLMs CRU PECA", "venue": "LREC", "url": "https://aclanthology.org/2024.lrec-main.422.pdf"},
    {"id": "IN09", "title": "AI ML Digital Forensics Incident Response", "venue": "FSI:DI", "url": "https://repository.londonmet.ac.uk/8914/8/1-s2.0-S2666281723001944-main.pdf"},
    {"id": "IN10", "title": "Sentiment Timeseries DM Forensics", "venue": "FSI:DI", "url": "https://eprints.bbk.ac.uk/id/eprint/53681/1/harrys-sentiment-FSI-DI24.pdf"},
    {"id": "IN11", "title": "Cybercrime Intention Recognition SLR", "venue": "Information", "url": "https://www.mdpi.com/2078-2489/15/5/263/pdf"},
    {"id": "IN12", "title": "Hybrid MLP SSA Digital Forensics", "venue": "Electronics", "url": "https://www.mdpi.com/2079-9292/11/12/1903/pdf"},
    {"id": "IN13", "title": "AI Social Media Forensics Survey", "venue": "Electronics", "url": "https://www.mdpi.com/2079-9292/13/9/1671/pdf"},
    {"id": "IN14", "title": "Image Forensic Deep Learning Survey", "venue": "Mathematics", "url": "https://www.mdpi.com/2227-7390/11/14/3134/pdf"},
    {"id": "IN15", "title": "Source Image Forensics Deep Learning", "venue": "J. Imaging", "url": "https://www.mdpi.com/2313-433X/6/3/9/pdf"},
    {"id": "IN16", "title": "Forensic ASR Whisper Wav2vec Multilingual", "venue": "Sensors", "url": "https://www.mdpi.com/1424-8220/23/4/1843/pdf"},
    {"id": "IN17", "title": "Forensic Translation Cross-Border Cybercrime", "venue": "IJSL", "url": "https://link.springer.com/content/pdf/10.1007/s11196-023-10102-2.pdf"},
    {"id": "IN18", "title": "AI Anomaly Detection Cybersecurity India thesis", "venue": "RIT", "url": "https://repository.rit.edu/cgi/viewcontent.cgi?article=13138&context=theses"},
    # Crime prediction / policing / NCRB analytics adjacent OA
    {"id": "IN19", "title": "Crime Prediction Using Machine Learning Survey", "venue": "arXiv", "url": "https://arxiv.org/pdf/2206.00478"},
    {"id": "IN20", "title": "Spatio-temporal Crime Prediction Deep Learning", "venue": "arXiv", "url": "https://arxiv.org/pdf/2106.01486"},
    {"id": "IN21", "title": "Predicting Crime Using Twitter and Kernel Density", "venue": "arXiv", "url": "https://arxiv.org/pdf/1409.2983"},
    {"id": "IN22", "title": "Deep Learning Crime Hotspot Prediction", "venue": "arXiv", "url": "https://arxiv.org/pdf/1811.06837"},
    {"id": "IN23", "title": "Crime Classification Using Machine Learning", "venue": "arXiv", "url": "https://arxiv.org/pdf/2105.04985"},
    {"id": "IN24", "title": "Cyberbullying Detection Multilingual Survey", "venue": "arXiv", "url": "https://arxiv.org/pdf/2207.03319"},
    {"id": "IN25", "title": "Hate Speech Detection Multilingual Survey", "venue": "arXiv", "url": "https://arxiv.org/pdf/2202.07170"},
    {"id": "IN26", "title": "Phishing Detection Survey ML", "venue": "arXiv", "url": "https://arxiv.org/pdf/2101.04828"},
    {"id": "IN27", "title": "Digital Forensics AI Challenges Survey", "venue": "arXiv", "url": "https://arxiv.org/pdf/2105.01774"},
    {"id": "IN28", "title": "NLP for Cyber Threat Intelligence", "venue": "arXiv", "url": "https://arxiv.org/pdf/2102.08807"},
    {"id": "IN29", "title": "Online Fraud Detection Machine Learning", "venue": "arXiv", "url": "https://arxiv.org/pdf/2009.07421"},
    {"id": "IN30", "title": "Ransomware Detection Machine Learning Survey", "venue": "arXiv", "url": "https://arxiv.org/pdf/2102.01687"},
    {"id": "IN31", "title": "Social Media Crime Analysis NLP", "venue": "arXiv", "url": "https://arxiv.org/pdf/1912.00572"},
    {"id": "IN32", "title": "Dark Web Cybercrime Investigation Survey", "venue": "arXiv", "url": "https://arxiv.org/pdf/2107.07356"},
    {"id": "IN33", "title": "Explainable AI for Cybersecurity", "venue": "arXiv", "url": "https://arxiv.org/pdf/2104.14041"},
    {"id": "IN34", "title": "Multimodal Digital Forensics", "venue": "arXiv", "url": "https://arxiv.org/pdf/2103.03019"},
    {"id": "IN35", "title": "BERT for Cybersecurity Text Classification", "venue": "arXiv", "url": "https://arxiv.org/pdf/2106.10926"},
    {"id": "IN36", "title": "Code-Mixed Hate Speech Detection Indian Languages", "venue": "arXiv", "url": "https://arxiv.org/pdf/2102.09666"},
    {"id": "IN37", "title": "IndicNLP Suite Multilingual India NLP", "venue": "arXiv", "url": "https://arxiv.org/pdf/2005.00085"},
    {"id": "IN38", "title": "Hate Speech Hindi English Code Mixed", "venue": "arXiv", "url": "https://arxiv.org/pdf/1808.04444"},
    {"id": "IN39", "title": "Aggression Identification Social Media India", "venue": "arXiv", "url": "https://arxiv.org/pdf/1803.08982"},
    {"id": "IN40", "title": "Offensive Language Identification Multilingual", "venue": "arXiv", "url": "https://arxiv.org/pdf/2104.12239"},
    {"id": "IN41", "title": "Fake News Detection India Social Media", "venue": "arXiv", "url": "https://arxiv.org/pdf/2005.07996"},
    {"id": "IN42", "title": "Cyber Harassment Detection NLP", "venue": "arXiv", "url": "https://arxiv.org/pdf/1803.09417"},
    {"id": "IN43", "title": "Anomaly Detection Network Intrusion Survey", "venue": "arXiv", "url": "https://arxiv.org/pdf/2004.07220"},
    {"id": "IN44", "title": "Malware Detection Deep Learning Survey", "venue": "arXiv", "url": "https://arxiv.org/pdf/2002.08609"},
    {"id": "IN45", "title": "Mobile Device Forensics Survey", "venue": "arXiv", "url": "https://arxiv.org/pdf/2109.09835"},
    {"id": "IN46", "title": "Cloud Forensics Challenges Survey", "venue": "arXiv", "url": "https://arxiv.org/pdf/1709.05300"},
    {"id": "IN47", "title": "OSINT Cybercrime Investigation", "venue": "arXiv", "url": "https://arxiv.org/pdf/2107.06087"},
    {"id": "IN48", "title": "Threat Intelligence Sharing Frameworks", "venue": "arXiv", "url": "https://arxiv.org/pdf/1803.01561"},
    {"id": "IN49", "title": "Graph Neural Networks Cybersecurity", "venue": "arXiv", "url": "https://arxiv.org/pdf/2106.04742"},
    {"id": "IN50", "title": "Transformer Models Security Applications", "venue": "arXiv", "url": "https://arxiv.org/pdf/2202.07757"},
    {"id": "IN51", "title": "Women Safety Crime Analytics Survey", "venue": "arXiv", "url": "https://arxiv.org/pdf/2109.02364"},
    {"id": "IN52", "title": "Financial Fraud Detection Ensemble Learning", "venue": "arXiv", "url": "https://arxiv.org/pdf/2009.13609"},
    {"id": "IN53", "title": "Identity Theft Detection Survey", "venue": "arXiv", "url": "https://arxiv.org/pdf/2101.06365"},
    {"id": "IN54", "title": "SMS Spam Phishing Detection India Context", "venue": "arXiv", "url": "https://arxiv.org/pdf/1905.12690"},
    {"id": "IN55", "title": "UPI Payment Fraud Detection ML", "venue": "arXiv", "url": "https://arxiv.org/pdf/2201.00623"},
    # NCRB official tables (institutional sources)
    {"id": "IN56", "title": "NCRB Crime in India 2023 Table 9A.1 Cyber Crimes", "venue": "NCRB", "url": "https://www.ncrb.mha.gov.in/uploads/files/TABLE9A1.pdf"},
    {"id": "IN57", "title": "NCRB Crime in India 2024 Table 9A.1 Cyber Crimes", "venue": "NCRB", "url": "https://www.ncrb.gov.in/uploads/files/TABLE9A12.pdf"},
    {"id": "IN58", "title": "NCRB Crime in India 2024 Volume II", "venue": "NCRB", "url": "https://www.ncrb.mha.gov.in/uploads/files/2CrimeinIndia2024-VolumeII.pdf"},
    {"id": "IN59", "title": "NCRB Crime in India 2023 Part II", "venue": "NCRB", "url": "https://www.ncrb.mha.gov.in/uploads/files/2CrimeinIndia2023PartII2.pdf"},
    {"id": "IN60", "title": "IEEE Access Fine-Grained Multilingual Hate Speech XAI", "venue": "IEEE Access", "url": "https://ieeexplore.ieee.org/stampPDF/getPDF.jsp?tp=&arnumber=10702701"},
]


UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/122.0.0.0 Safari/537.36"


def is_pdf(path: Path) -> bool:
    try:
        with path.open("rb") as fh:
            return fh.read(5) == b"%PDF-"
    except OSError:
        return False


def download_one(item: dict[str, str], timeout: int = 90) -> dict:
    fname = f"{item['id']}_{item['venue'].replace(' ', '_').replace(':', '')}.pdf"
    out = OUT / fname
    result = {
        "id": item["id"],
        "title": item["title"],
        "venue": item["venue"],
        "url": item["url"],
        "file": fname,
        "ok": False,
        "bytes": 0,
        "error": "",
    }
    if out.exists() and is_pdf(out) and out.stat().st_size > 10_000:
        result["ok"] = True
        result["bytes"] = out.stat().st_size
        result["error"] = "cached"
        return result
    req = urllib.request.Request(item["url"], headers={"User-Agent": UA, "Accept": "application/pdf,*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read()
        out.write_bytes(data)
        if is_pdf(out) and out.stat().st_size > 5_000:
            result["ok"] = True
            result["bytes"] = out.stat().st_size
        else:
            result["error"] = "not_pdf_or_too_small"
            out.unlink(missing_ok=True)
    except Exception as exc:  # noqa: BLE001
        result["error"] = str(exc)
        out.unlink(missing_ok=True)
    return result


def main() -> None:
    rows = []
    for i, item in enumerate(PAPERS, 1):
        print(f"[{i}/{len(PAPERS)}] {item['id']} {item['title'][:60]}...")
        row = download_one(item)
        status = "OK" if row["ok"] else f"FAIL ({row['error'][:80]})"
        print(f"  -> {status} {row['bytes']} bytes")
        rows.append(row)
        time.sleep(0.4)

    catalog = OUT / "INDIA_PAPERS_CATALOG.csv"
    with catalog.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    ok = [r for r in rows if r["ok"]]
    summary = {
        "requested": len(rows),
        "downloaded_ok": len(ok),
        "failed": len(rows) - len(ok),
        "total_bytes": sum(r["bytes"] for r in ok),
        "catalog": str(catalog),
        "sha256_catalog": hashlib.sha256(catalog.read_bytes()).hexdigest(),
    }
    (OUT / "download_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    md = OUT / "README.md"
    lines = [
        "# India-Focused Open Research & Institutional Documents",
        "",
        f"Successfully downloaded **{len(ok)} / {len(rows)}** PDFs related to Indian crime, NCRB, IT Act/IPC cybercrime, multilingual abuse detection, and digital forensics.",
        "",
        "| ID | Title | Venue | File | Bytes |",
        "|----|-------|-------|------|------|",
    ]
    for r in ok:
        lines.append(f"| {r['id']} | {r['title']} | {r['venue']} | `{r['file']}` | {r['bytes']} |")
    lines.append("")
    lines.append("Failed downloads are listed in `INDIA_PAPERS_CATALOG.csv`.")
    md.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
    sys.exit(0)
