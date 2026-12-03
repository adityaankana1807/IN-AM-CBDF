# Complete Code Index — IN-AM-CBDF (English + Indic)

Root: `d:\DOWNLOADS\CAPSTONE PROJECT`

## How to run (Windows)

```bat
py -3 -m pip install -r requirements.txt
py -3 main.py train
py -3 main.py demo
py -3 main.py ncrb
py -3 main.py analyze -t "पैसे भेजो OTP" -t "Click http://fake-bank.example"
py -3 main.py serve
```

## Entrypoints

| File | Role |
|------|------|
| `main.py` | CLI: train / demo / analyze / serve / fetch-india / ncrb / list-papers |
| `src/api/app.py` | FastAPI: `GET /health`, `POST /analyze`, `GET /papers` |
| `src/pipeline/train.py` | Train HybridStackedForensicEnsemble |
| `src/pipeline/demo.py` | End-to-end English+Indic India demo |
| `scripts/fetch_ncrb_data.py` | NCRB / institutional CSV ingest |
| `scripts/download_indic_papers.py` | ~55 OA English/Indic/India PDFs |

## Source modules

### `src/core/`
- `config.py` — YAML config loader
- `schemas.py` — Pydantic request/result models

### `src/algorithms/` — multiple algorithms → one
- `features.py` — forensic handcrafted features
- `hybrid_ensemble.py` — LR + RF + GB + SVM + NB + IsolationForest + stacking/voting

### `src/multilingual/` — English + Indic only
- `indic_lexicon.py` — hi/bn/ta/te/mr/gu/kn/ml/pa/ur/or/as glossaries
- `language_service.py` — detect + normalize + code-mix handling

### `src/india/`
- `legal_map.py` — label → IT Act / IPC / BNS
- `ncrb_analytics.py` — local NCRB trend/top-state analytics

### `src/agents/`
- `base.py`, `language_agent.py`, `crime_agent.py`, `forensic_agent.py`, `reporting_agent.py`, `orchestrator.py`

### `src/pipeline/`
- `dataset.py` — English + Indic training samples
- `train.py`, `demo.py`

## Data & papers

| Path | Contents |
|------|----------|
| `data/ncrb/` | State cybercrime CSVs, legal heads, motives, trend |
| `data/samples/` | Training CSV |
| `data/models/` | Trained `hybrid_stacked_forensic.joblib` |
| `papers/` | General OA PDFs |
| `papers/india/` | 53 English+Indic/India/NCRB PDFs + catalog |
| `reports/` | JSON case reports from demos |

## Config

- `configs/platform.yaml` — India region, English+Indic language policy, hybrid algorithm weights
- `requirements.txt` — Python dependencies
