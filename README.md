# India AI Crime Behaviour & Digital-Forensic Platform (English + Indic)

Executable multi-agent system for **English and Indic-language** cybercrime behaviour classification and digital-forensic evidence triage, aligned with **NCRB / IT Act / IPC / BNS** contexts.

## Language focus

| Priority | Languages |
|----------|-----------|
| Primary | **English**, **Hindi** (incl. Hinglish) |
| Indic | Bengali, Tamil, Telugu, Marathi, Gujarati, Kannada, Malayalam, Punjabi, Urdu (incl. Roman), Odia, Assamese |

`LanguageAgent` detects script/code-mixing and normalizes forensic glossary terms into English for the hybrid classifier.

## Hybrid algorithm (many → one)

`HybridStackedForensicEnsemble` fuses:
**Logistic Regression + Random Forest + Gradient Boosting + Linear SVM + Multinomial NB** via stacking + soft voting, plus **Isolation Forest** anomaly scoring.

## Quick start

```bash
py -3 -m pip install -r requirements.txt
py -3 main.py fetch-india          # NCRB data + ~50 EN/Indic papers
py -3 main.py train                # train hybrid model on EN+Indic samples
py -3 main.py demo                 # multi-agent India demo
py -3 main.py ncrb                 # NCRB cybercrime snapshot
py -3 main.py analyze -t "पैसे भेजो OTP" -t "Click fake bank link"
py -3 main.py serve                # Website + API on http://127.0.0.1:8000/
```

### Local website (SAKSHYA)

```bash
py -3 main.py serve
```

Open **http://127.0.0.1:8000/** for the full interface (text analyze, **audio evidence**, NCRB pulse, method). API docs at `/docs`.

### Audio evidence

```bash
py -3 main.py make-audio          # demo WAVs + Indic/English sidecar transcripts
py -3 main.py audio-demo -s hi_fraud_call.wav
```

Pipeline: **AudioAgent** (acoustics + ASR/sidecar) → Language → Crime → Forensic → Report.  
Optional live ASR: `py -3 -m pip install -U openai-whisper` (needs ffmpeg for non-WAV).

## Project layout

```
├── main.py
├── configs/platform.yaml
├── data/ncrb/              # NCRB-derived CSVs
├── data/samples|models
├── papers/                 # general OA PDFs
├── papers/india/           # English+Indic / India / NCRB PDFs
├── scripts/                # fetch_ncrb_data, download_indic_papers
└── src/
    ├── multilingual/       # English + Indic lexicon & detection
    ├── india/              # IT Act/IPC/BNS map + NCRB analytics
    ├── algorithms/         # HybridStackedForensicEnsemble
    ├── agents/             # Language → Crime → Forensic → Report
    ├── pipeline/           # train + demo
    └── api/
```

## Ethics

Research / investigative-support prototype for provided text evidence. Not a court finding; suggested legal sections are advisory only.
