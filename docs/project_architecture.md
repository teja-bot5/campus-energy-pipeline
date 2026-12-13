# How the pipeline fits together

The README covers what the project does and how to run it. This page covers which file each phase reads and writes, and where the checks are.

## Files passed between phases

| Phase | Reads | Writes (big, in `data/processed/`, not committed) | Writes (small, in `outputs/phaseN/`) |
|---|---|---|---|
| 1 | `data/raw/UC01_Campus_Energy_Unclean_888k.csv` | `phase1_unique_readings.csv`, `phase1_conflict_rows.csv`, `phase1_row_reconciliation.csv` | `run_summary.json`, `dataset_overview.md`, `duplicate_groups.csv`, `column_profile.csv` |
| 2 | `phase1_unique_readings.csv` | `phase2_cleaned_readings.csv`, `phase2_audit_log.csv` | `validation_report.md`, `coverage_summary.csv`, `rule_register.csv` |
| 3 | `phase2_cleaned_readings.csv` | – | consumption tables + 5 charts |
| 4 | `phase2_cleaned_readings.csv` | – | `energy_intensity.csv`, `type_medians.csv`, `building_ranking.csv`, `top_five_buildings.csv`, `ranking_summary.json` |
| 5 | `phase2_cleaned_readings.csv`, Phase 3/4 outputs | MySQL database `campus_energy_db` | `sql_*.csv`, `sql_python_reconciliation.csv`, `integration_validation.csv` |

Column-level details for each hand-off are in `data_contract.md`. Shared paths and column names live in `src/common/config.py`, so a rename only happens in one place.

## MySQL tables

| Table | Grain | Key | Rows |
|---|---|---|---|
| `building_reference` | one building | `building_id` | 50 |
| `meter_readings` | one building at one hour | `meter_reading_id` | 876,000 |

Phase 2 checked that every `building_id` has one `building_type` and one `floor_area_sqm` before the reference table was built, so joining the two tables never multiplies readings.

## Where things are checked

| Check | Done in | Expected |
|---|---|---|
| Every received row lands in exactly one category | Phase 1 `run_summary.json` | categories sum to 888,000 |
| Published file read back after writing | Phase 1 | 876,000 rows |
| No invalid energy or non-OK status marked valid | Phase 2 checks (8) | all pass |
| Building, type and monthly totals agree with each other | Phase 5 integration checks (10) | 34,533,570.90 kWh everywhere |
| SQL and Python give the same answers | Phase 5 reconciliation (20) | counts and totals exact; averages within rounding |

## Rerunning

Running Phases 1–5 again from the same raw file gives the same counts, totals and shortlist. Only run IDs and timestamps in the summary files change.

