# Data contract between phases

Changing a file name or column in this list? Tell the whole team **before** you push.

## Source
| Item | Value |
|---|---|
| File | `data/raw/UC01_Campus_Energy_Unclean_888k.csv` |
| Data rows | 888,000 |
| SHA-256 | `82f8310c8b075728a5fade9abfba6391a993101dfede625a66717cde54437652` |
| Size (bytes) | 87,076,138 |
| Distinct meter_reading_id | 876,000 |
| Accepted unique readings (Phase 1) | 876,000 (864,000 single + 12,000 kept from exact repeats; 12,000 replayed copies dropped) |

## Phase 1 → Phase 2

**`data/processed/phase1_unique_readings.csv`**: one row per accepted reading, i.e. one unique `meter_reading_id`.
- Includes every original column, **as raw text** (not trimmed, not converted). Phase 2 owns type conversion.
- Adds `source_row_number`: the 1-based data row in the raw file. Use it to trace any value back to the source.
- Adds `phase1_category`, which is one of `unique_single`, `exact_repeat_kept` or `format_variant_kept`.

**`data/processed/phase1_conflict_rows.csv`**: rows whose `meter_reading_id` appears more than once with values that disagree. They are **not** in the unique file. They stay visible here until the team agrees on a rule for them.

**`data/processed/phase1_row_reconciliation.csv`**: every received row, with its category. Adding up the categories gives exactly 888,000.

## Phase 2 → Phase 3 / 4

**`data/processed/phase2_cleaned_readings.csv`**: all `876,000` accepted unique readings from Phase 1 with standardized types, derived time columns, quality flags, and reading validity (`0` rows dropped).
- Preserves `source_row_number` (`int64`), `phase1_category`, and string identifiers (`record_id`, `meter_reading_id`, `building_id`, `source_batch`) with leading zeros intact.
- Standardized columns: `building_type` (`Academic`, `Residence`, `Administration`, `Library`, `Recreation`), `reading_time` (ISO-8601 `YYYY-MM-DDTHH:MM:SS`), `floor_area_sqm` (`float64`), `occupancy_count` (`Int64`, blanks → `pd.NA`), `outdoor_temp_c` (`float64`, `"N/A"` → `NaN`), `energy_kwh` (`float64`, blanks/`"UNKNOWN"` → `NaN`, negatives preserved for audit), `meter_status` (`OK`, `ESTIMATED`, `MISSING`).
- Derived calendar columns: `reading_date`, `reading_hour` (`0`–`23`), `reading_quarter` (`2024Q1`–`2025Q4`), `day_of_week`, `is_weekend`.
- Core validity flags:
  - `is_valid_reading` (`bool`): `True` (`861,108` rows, `98.3000%`) when identifiers, timestamp, `energy_kwh` (`>= 0`), and `meter_status == "OK"` all pass without contradiction. Supporting-field nulls (`occupancy_count`, `outdoor_temp_c`) do not invalidate `is_valid_reading`.
  - `is_valid_for_intensity` (`bool`): `is_valid_reading & ~invalid_floor_area` (`861,108` rows).
  - `is_usable_with_estimated` (`bool`): includes otherwise valid `ESTIMATED` rows (`869,868` rows, `99.3000%`) for sensitivity checks.
  - `high_energy_review` (`bool`): `True` (`9,382` rows) when a valid `OK` reading exceeds its `(building_id, reading_hour)` 99th percentile (`n >= 30`); values remain `is_valid_reading=True`.
  - `needs_review` (`bool`): `True` (`24,274` rows) when a reading is excluded (`is_valid_reading=False`), flagged `high_energy_review=True`, or has invalid floor area/occupancy/temperature or unknown building type. Missing occupancy or missing temperature alone does not trigger `needs_review`.
- **Coverage numerator & denominator (`outputs/phase2/coverage_summary.csv`)**:
  - `coverage_numerator = valid_reading_count` (`is_valid_reading == True` in window).
  - `coverage_denominator = expected_reading_count` (calendar hours in window: `17,520` per building / `876,000` campus total for `FULL_PERIOD`; `2,208` per building / `110,400` campus total for `LATEST_COMPLETE_QUARTER_2025Q4`).
  - Full-period campus coverage: `861,108 / 876,000` (`98.3000%`). Latest complete quarter (`2025Q4`): `108,524 / 110,400` (`98.3007%`); all `50` buildings exceed `90%`.
- Audit trail & reports: `data/processed/phase2_audit_log.csv` (`37,688` events across `35,605` rows) and `outputs/phase2/` (`data_quality_before.csv`, `data_quality_after.csv`, `quality_flag_summary.csv`, `rule_register.csv`, `status_vs_energy.csv`, `coverage_summary.csv`, `cleaning_summary.json`, `validation_report.md`).

## Phase 3 / 4 → Phase 5
Both scripts read `data/processed/phase2_cleaned_readings.csv` and use only `is_valid_reading == True` rows for kWh. All rows are the denominator for valid-reading rates.

**Phase 3 (`outputs/phase3/`)**: `building_consumption.csv`, `type_consumption.csv`, `monthly_consumption.csv`, `hourly_consumption.csv`, `weekday_weekend.csv`.
- Each table has `total_readings`, `valid_readings`, `valid_reading_rate_pct`, `total_kwh`, `average_kwh`, `intensity_kwh_per_sqm_hr`.
- Building types are compared by intensity (kWh per sqm per valid hour), not total kWh, because the types have different numbers of buildings (Academic 20, Residence 12, Administration 8, Library 5, Recreation 5).
- `monthly_consumption.csv` marks 2024-01 as a partial month (data starts 2024-01-02).
- Charts: `building_chart.png`, `type_chart.png`, `monthly_chart.png`, `hourly_chart.png`, `weekday_weekend_chart.png`.

**Phase 4 (`outputs/phase4/`)**
- `energy_intensity.csv`: all 50 buildings for the latest complete quarter, with `valid_hours`, `expected_hours`, `coverage_pct`, `eligible`, `intensity`.
- `type_medians.csv`: median intensity per building type (eligible buildings only).
- `building_ranking.csv`: eligible buildings ranked by `relative_intensity` = intensity ÷ type median.
- `top_five_buildings.csv`: the shortlist (up to 5).
- `ranking_summary.json`: period, expected hours, coverage threshold, shortlist, rules.
