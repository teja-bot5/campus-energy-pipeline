# Campus Energy Use and Conservation Planning – Data Pipeline

Repeatable analysis of 888,000 campus electricity readings → shortlist of up to **5 buildings** for the facilities manager to review.

## Team

| Member | Phase | Folder | Branch |
|---|---|---|---|
| 1 | Data understanding & duplicate handling | `src/phase1_ingestion/` | `phase1-ingestion` |
| 2 | Cleaning & quality analysis | `src/phase2_cleaning/` | `phase2-cleaning` |
| 3 | Consumption analysis | `src/phase3_consumption/` | `phase3-consumption` |
| 4 | Energy intensity & ranking | `src/phase4_intensity/` | `phase4-intensity` |
| 5 | Visualisation, SQL, integration, report | `src/phase5_integration/`, `sql/` | `phase5-integration` |

## Setup

```bash
git clone <repo-url>
cd campus-energy-pipeline
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**The raw CSV is NOT in Git** (it's too big for GitHub). Download `UC01_Campus_Energy_Unclean_888k.csv` from the team Drive link and put it in `data/raw/`. Don't rename or edit it.

Then run Phase 1. Everyone should do this so each person has the same Phase 2 input locally:

```bash
python -m src.phase1_ingestion.ingest_and_reconcile
```

Check that the `source.sha256` value in `outputs/phase1/run_summary.json` matches the value in `docs/data_contract.md`. If they're different, you have a different file.

## Folder layout

```
data/raw/           raw CSV (gitignored, never modified)
data/processed/     big intermediate CSVs (gitignored, regenerate with scripts)
outputs/phaseN/     small reports/charts (committed)
src/common/         shared config (paths, column names)
src/phaseN_*/       each member's code
sql/                MySQL schema + queries
docs/               data contract, rule register, branching rules
```

## Pipeline order

Phase 1 → Phase 2 → (Phase 3, Phase 4 in parallel) → Phase 5

The file names and columns that pass between phases are listed in [`docs/data_contract.md`](docs/data_contract.md).
