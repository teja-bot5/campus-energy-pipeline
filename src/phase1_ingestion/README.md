# Phase 1 – Data understanding & duplicate handling (Member 1)

```bash
python -m src.phase1_ingestion.ingest_and_reconcile            # uses data/raw/UC01_...csv
python -m src.phase1_ingestion.ingest_and_reconcile --csv other.csv
```

Outputs
| File | What |
|---|---|
| `outputs/phase1/run_summary.json` | run id, checksum, counts, checks, PASS/CHECK_FAILED |
| `outputs/phase1/dataset_overview.md` | header, row accounting, column issues, first/middle/last record |
| `outputs/phase1/row_count_summary.csv` | categories that don't overlap and add up to the received total |
| `outputs/phase1/duplicate_groups.csv` | every repeated id: type, kept row, columns that differ |
| `outputs/phase1/column_profile.csv` | empty / null markers / untrimmed per column |
| `outputs/phase1/category_values_raw.csv` | raw spellings of category columns (for Member 2) |
| `outputs/phase1/building_hour_collisions.csv` | building-hours with more than 1 accepted reading id |
| `data/processed/phase1_unique_readings.csv` | **Phase 2 input** |
| `data/processed/phase1_conflict_rows.csv` | unresolved conflicting deliveries |
| `data/processed/phase1_row_reconciliation.csv` | every received row → category |

Rules: `docs/rule_register.md` P1-01 to P1-07.
TODO for Member 1: fill the meaning of each column in `docs/data_dictionary.md` after the first run.
