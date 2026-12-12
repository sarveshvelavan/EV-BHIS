# EV-BHIS — EV Battery Health Intelligence System

Battery State-of-Health (SOH), Remaining Useful Life (RUL) and End-of-Life (EOL)
prediction for EV battery packs, with a FastAPI/React dashboard and a generated
**EV Battery Health Certificate**.

## Repository layout

```
mini project/
├── MINI PROJECT FINAL 1/        # main application
│   ├── app.py                   # FastAPI backend
│   ├── model_loader.py          # loads models + scaler
│   ├── feature_engineering.py   # feature extraction from raw telemetry
│   ├── post_processing.py       # health score / certificate output
│   ├── battery_ttf_model.pkl    # time-to-failure model  (Git LFS)
│   ├── battery_rf_model.pkl     # random-forest SOH model  (Git LFS)
│   ├── dashboard/               # React + Vite frontend (source only)
│   ├── models/                  # SOH / RUL / remaining-time models
│   ├── data/                    # demo + processed + raw sample data
│   ├── notebooks/               # model training notebook
│   ├── scripts/                 # dataset import / analysis helpers
│   ├── src/                     # training + data-generation scripts
│   ├── tests/                   # unit + integration tests
│   └── reports/                 # project audits and phase reports
├── readings/                    # refined discharge logs + merge scripts
├── testing data/                # sample CSVs used for manual testing
└── *.py, *.md, *.pdf, *.pptx     # prototypes, docs, certificate, slides
```

## Setup

```bash
# 1. Python environment
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r "MINI PROJECT FINAL 1/requirements.txt"

# 2. Model files (Git LFS)
git lfs install
git lfs pull

# 3. Dashboard
cd "MINI PROJECT FINAL 1/dashboard"
npm install
npm run dev

# 4. Backend
cd "MINI PROJECT FINAL 1"
uvicorn app:app --reload
```

## Raw dataset (not in git)

The raw **Panasonic 18650PF** battery dataset (~1.4 GB of `.csv` / `.mat` files)
is intentionally **not** committed — it exceeds GitHub's file-size limits.

Place it at `MINI PROJECT FINAL 1/data/external/panasonic_18650pf/` before running
the dataset import scripts, or rebuild it with:

```bash
python "MINI PROJECT FINAL 1/scripts/import_panasonic_matlab.py"
```

Source: Panasonic 18650PF Li-ion battery data (Kollmeyer et al., McMaster University).

## Large model files

The two `.pkl` models are stored with **Git LFS**. If they appear as small text
pointer files, run `git lfs pull` to download the real binaries.
