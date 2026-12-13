# Phase 2 - Data Quality & Cleaning Validation Report

- Run ID: `20261213T051053Z-a29362`
- Status: **PASS**
- Input file: `data/processed/phase1_unique_readings.csv`
- Input rows: **876,000**
- Output rows: **876,000**
- Valid metered readings (`is_valid_reading=True`): **861,108**
- Excluded / invalid readings: **14,892**
- Total audit events: **37,688** (across **35,605** unique rows)

## Coverage Summary (Campus Total)

| Period | Numerator (Valid) | Denominator (Expected) | Strict Coverage | With Estimated |
|---|---|---|---|---|
| FULL_PERIOD | 861,108 | 876,000 | 98.3000% | 99.3000% |
| LATEST_COMPLETE_QUARTER_2025Q4 | 108,524 | 110,400 | 98.3007% | 99.3007% |

## Meter Status vs Energy Quality

| Meter Status | Energy Bucket | Rows | Valid Readings | Excluded |
|---|---|---|---|---|
| ESTIMATED | positive | 8,760 | 0 | 8,760 |
| MISSING | missing_or_null_marker | 4,380 | 0 | 4,380 |
| OK | missing_or_null_marker | 876 | 0 | 876 |
| OK | negative | 876 | 0 | 876 |
| OK | positive | 861,108 | 861,108 | 0 |

## Quality Flags

| Flag | True Count | Pct |
|---|---|---|
| `missing_identifier` | 0 | 0.0000% |
| `invalid_identifier` | 0 | 0.0000% |
| `duplicate_reading` | 0 | 0.0000% |
| `repeated_building_timestamp` | 0 | 0.0000% |
| `invalid_timestamp` | 0 | 0.0000% |
| `non_hourly_timestamp` | 0 | 0.0000% |
| `timestamp_out_of_range` | 0 | 0.0000% |
| `unknown_building_type` | 0 | 0.0000% |
| `missing_energy` | 5,256 | 0.6000% |
| `negative_energy` | 876 | 0.1000% |
| `invalid_energy` | 6,132 | 0.7000% |
| `invalid_floor_area` | 0 | 0.0000% |
| `missing_occupancy` | 1,752 | 0.2000% |
| `invalid_occupancy` | 0 | 0.0000% |
| `missing_temperature` | 879 | 0.1003% |
| `invalid_temperature` | 0 | 0.0000% |
| `missing_meter_status` | 0 | 0.0000% |
| `unknown_meter_status` | 0 | 0.0000% |
| `is_estimated_reading` | 8,760 | 1.0000% |
| `meter_status_mismatch` | 1,752 | 0.2000% |
| `high_energy_review` | 9,382 | 1.0710% |
| `needs_review` | 24,274 | 2.7710% |
| `is_valid_reading` | 861,108 | 98.3000% |
| `is_valid_for_intensity` | 861,108 | 98.3000% |
| `is_usable_with_estimated` | 869,868 | 99.3000% |

## Automated Validation Checks

- `row_count_preserved`: **True**
- `source_row_numbers_unique`: **True**
- `no_invalid_energy_marked_valid`: **True**
- `no_non_ok_marked_valid`: **True**
- `no_invalid_ts_marked_valid`: **True**
- `audit_reconciles_with_rule_register`: **True**
- `audit_rows_traceable_to_source`: **True**
- `coverage_rows_generated`: **True**
