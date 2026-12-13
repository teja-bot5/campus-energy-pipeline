# Phase 2 – Data Quality Assessment and Data Cleaning (Member 2)

## 1. Project Overview

The **Campus Energy Data Pipeline** transforms 888,000 raw hourly campus electricity meter rows into a clean, auditable, and comparable analytical dataset so the campus facilities manager can shortlist up to five buildings for conservation review. Phase 2 sits directly between Phase 1 (raw ingestion and duplicate delivery reconciliation) and Phases 3 and 4 (consumption analysis and energy-intensity ranking).

---

## 2. Member 2 Responsibilities

Member 2 owns **Data Quality Assessment and Data Cleaning**:
- Profile every received column before cleaning without silently coercing types.
- Standardize text formatting, null markers, and data types while preserving original identifiers and `source_row_number` traceability.
- Validate identifiers, local timestamps, `energy_kwh`, `floor_area_sqm`, `occupancy_count`, `outdoor_temp_c`, and `meter_status` against documented rules.
- Cross-check `meter_status` against `energy_kwh` and flag contradictions.
- Screen valid readings for high-consumption outliers in building-hour context without deleting or capping valid measurements.
- Compute `is_valid_reading`, supporting flags, and valid-reading coverage (`coverage_numerator` / `coverage_denominator`) per building and for the latest complete quarter (`2025Q4`).
- Generate the Phase 2 cleaned dataset, row-level audit log, rule register, and before/after quality reports for Member 3 and Member 4.

---

## 3. Connection with Member 1

- **What Member 1 completed:** `src/phase1_ingestion/ingest_and_reconcile.py` fingerprinted `data/raw/UC01_Campus_Energy_Unclean_888k.csv` (`888,000` rows, SHA-256 `82f8310c8b075728a5fade9abfba6391a993101dfede625a66717cde54437652`), verified `864,000` single deliveries, retained the first copy of `12,000` exact repeats (`REPLAY_Q4_2025`), removed `12,000` redundant replay rows, and confirmed `0` conflicts, `0` missing IDs, and `0` building-hour collisions.
- **Input file received by Phase 2:** `data/processed/phase1_unique_readings.csv` (`876,000` accepted unique readings, all stored as raw text with `source_row_number` and `phase1_category`).
- **How Phase 2 continues:** `src/phase2_cleaning/data_cleaning.py` imports shared paths and column constants from `src/common/config.py`, loads `phase1_unique_readings.csv` strictly as text (`dtype=str`, `keep_default_na=False`, `na_filter=False`), and preserves all `876,000` rows in `data/processed/phase2_cleaned_readings.csv`.

---

## 4. Project Folder Structure

```text
campus-energy-pipeline/
├── data/
│   ├── raw/
│   │   └── UC01_Campus_Energy_Unclean_888k.csv        # Original raw file (888,000 rows, untouched)
│   └── processed/
│       ├── phase1_unique_readings.csv                 # Phase 1 output -> Phase 2 input (876,000 rows)
│       ├── phase1_conflict_rows.csv                   # Phase 1 conflicts (0 rows)
│       ├── phase1_row_reconciliation.csv              # Phase 1 full row accounting (888,000 rows)
│       ├── phase2_cleaned_readings.csv                # Phase 2 cleaned dataset (876,000 rows, 43 cols)
│       └── phase2_audit_log.csv                       # Phase 2 row-level audit trail (37,688 events)
├── docs/
│   ├── branching.md
│   ├── data_contract.md                               # Updated with Phase 2 -> Phase 3/4 contract
│   ├── data_dictionary.md
│   └── rule_register.md                               # Updated with P2-01..P2-15
├── outputs/
│   ├── phase1/                                        # Member 1 reports
│   └── phase2/                                        # Member 2 committed quality & coverage reports
│       ├── cleaning_summary.json
│       ├── coverage_summary.csv
│       ├── data_quality_after.csv
│       ├── data_quality_before.csv
│       ├── quality_flag_summary.csv
│       ├── rule_register.csv
│       ├── status_vs_energy.csv
│       └── validation_report.md
└── src/
    ├── common/config.py                               # Shared configuration (unchanged)
    ├── phase1_ingestion/ingest_and_reconcile.py       # Member 1 script (unchanged)
    └── phase2_cleaning/
        ├── __init__.py
        ├── data_cleaning.py                           # Member 2 standalone cleaning pipeline
        ├── test_data_cleaning.py                      # Automated edge-case & regression tests (13 tests)
        ├── phase2_cleaned_readings.csv                # Additional local convenience copy (git-excluded via .git/info/exclude)
        └── README.md                                  # This document
```

---

## 5. Input Dataset Information

- **Source file (Phase 1 output):** `data/processed/phase1_unique_readings.csv`
- **Rows:** `876,000` accepted unique building-hour rows (`50` buildings × `17,520` hours from `2024-01-02T00:00:00` to `2025-12-31T23:00:00`).
- **Columns (13 input columns):** `source_row_number`, `record_id`, `meter_reading_id`, `building_id`, `building_type`, `reading_time`, `floor_area_sqm`, `occupancy_count`, `outdoor_temp_c`, `energy_kwh`, `meter_status`, `source_batch`, `phase1_category`.

---

## 6. Technologies and Libraries Used

- **Python 3.11.9**
- **pandas (`>=2.0`, tested on `2.3.2`):** Vectorized CSV ingestion (`dtype=str`), datetime parsing, group transformations, and summary generation.
- **numpy (`>=1.24`, tested on `2.3.3`):** Numeric finiteness checks and vectorized conditional array assignment.
- **pathlib, logging, json, argparse, uuid, datetime, unittest (standard library):** Relative paths, structured logging, machine-readable summaries, CLI arguments, and automated testing.

---

## 7. Data Quality Issues Identified

| Column | Issue Identified | Actual Affected Rows | % of 876,000 | Severity | Treatment Applied |
|---|---|---|---|---|---|
| `building_type` | Mixed casing and extra whitespace (`academic `, `RESIDENCE`, ` administration`, `library `, `RECREATION`) | 9,031 | 1.0309% | Info | Trimmed whitespace and mapped to canonical Title Case (`Academic`, `Residence`, `Administration`, `Library`, `Recreation`) |
| `energy_kwh` | Empty string alongside `meter_status == "MISSING"` | 4,380 | 0.5000% | Error | Converted to `NaN`, flagged `missing_energy=True`, `invalid_energy=True`, `is_valid_reading=False` |
| `energy_kwh` | Null marker `"UNKNOWN"` while `meter_status == "OK"` | 876 | 0.1000% | Error | Converted to `NaN`, flagged `missing_energy=True`, `invalid_energy=True`, `meter_status_mismatch=True`, `is_valid_reading=False` |
| `energy_kwh` | Negative consumption (`-12.00` to `< 0` kWh) while `meter_status == "OK"` | 876 | 0.1000% | Error | Preserved negative number for audit, flagged `negative_energy=True`, `invalid_energy=True`, `meter_status_mismatch=True`, `is_valid_reading=False` |
| `meter_status` | `ESTIMATED` readings rather than direct meter reads | 8,760 | 1.0000% | Review | Flagged `is_estimated_reading=True`, excluded from strict `is_valid_reading`, kept available via `is_usable_with_estimated=True` |
| `occupancy_count` | Empty string missing values | 1,752 | 0.2000% | Review | Converted to nullable `pd.NA` (`Int64`), flagged `missing_occupancy=True`; kept `is_valid_reading` intact |
| `outdoor_temp_c` | Null marker `"N/A"` | 879 | 0.1003% | Review | Converted to `NaN`, flagged `missing_temperature=True`; kept `is_valid_reading` intact |
| `energy_kwh` | Valid readings above `(building_id, reading_hour)` 99th percentile | 9,382 | 1.0710% | Review | Flagged `high_energy_review=True` and `needs_review=True`; preserved values and kept `is_valid_reading=True` |

---

## 8. Missing Value Handling

- Every file read keeps `keep_default_na=False` and `na_filter=False` so markers are inspected explicitly before conversion.
- Blank cells, whitespace-only cells, and confirmed markers (`"UNKNOWN"`, `"N/A"`, `"null"`, `"none"`, etc.) are converted to `NaN`/`pd.NA` for numeric columns and nullable string columns.
- **Exception for `meter_status`:** `"MISSING"` is a valid documented status code (`4,380` rows), not an empty `meter_status` cell, so it is preserved as `"MISSING"`.
- Missing values are **never** replaced with `0`, mean, median, or mode.

---

## 9. Data Type Conversion

- `source_row_number`: `int64`
- `record_id`, `meter_reading_id`, `building_id`, `source_batch`, `phase1_category`: string (`object`) with leading zeros preserved.
- `building_type`, `meter_status`: standardized categorical strings.
- `reading_time`: parsed `datetime64[ns]` exported in ISO-8601 (`YYYY-MM-DDTHH:MM:SS`), plus derived `reading_date`, `reading_hour` (`Int64`), `reading_quarter`, `day_of_week`, `is_weekend`.
- `floor_area_sqm`, `outdoor_temp_c`, `energy_kwh`: `float64`.
- `occupancy_count`: nullable `Int64` when no fractional values are present (falls back to `float64` without rounding if invalid fractional values appear).

---

## 10. Text Standardization

Confirmed category mappings applied after outer whitespace trimming and internal space collapsing:
- `building_type`: `academic` → `Academic`, `residence` → `Residence`, `administration` → `Administration`, `library` → `Library`, `recreation` → `Recreation` (`9,031` rows corrected; `5` canonical categories confirmed across `50` buildings).
- `meter_status`: `ok` → `OK`, `estimated` → `ESTIMATED`, `missing` → `MISSING`.
- Any unrecognized category is preserved verbatim and flagged (`unknown_building_type` / `unknown_meter_status`) instead of being guessed.

---

## 11. Duplicate Verification

- Member 1 already reconciled all `888,000` raw deliveries down to `876,000` unique `meter_reading_id` rows (`12,000` exact repeats dropped).
- Phase 2 independently verifies uniqueness of `meter_reading_id`, `record_id`, and `(building_id, reading_time)` across the `876,000` input rows (`duplicate_reading = 0`, `repeated_building_timestamp = 0`).
- If duplicates ever appear in future runs, all participating rows are flagged without silently deleting records.

---

## 12. Timestamp Validation

- Unambiguous formats (`%Y-%m-%dT%H:%M:%S` and `%Y-%m-%d %H:%M:%S`) are parsed; ambiguous `DD/MM/YYYY` vs `MM/DD/YYYY` strings are never guessed and are flagged `invalid_timestamp=True`.
- Checks hourly alignment (`minute == 0 and second == 0`) and study window (`2024-01-02 00:00:00` to `2025-12-31 23:00:00`).
- Result on real data: `0` invalid timestamps, `0` non-hourly timestamps, `0` out-of-range timestamps, `0` building-hour collisions.

---

## 13. Energy Consumption Validation

- Valid readings (`861,108` `OK` rows + `8,760` `ESTIMATED` rows) range from `7.50` to `139.27` kWh (valid `OK` median `34.90` kWh, mean `40.1036` kWh).
- `0` zero-kWh rows exist in this dataset (legitimate zero readings are preserved by rule when present).
- `876` negative rows (`-12.00` to `< 0` kWh) are kept numerically for auditability and flagged `negative_energy=True`, `invalid_energy=True`, `is_valid_reading=False`.
- `5,256` missing rows (`4,380` empty + `876` `"UNKNOWN"`) are converted to `NaN` and flagged `missing_energy=True`, `invalid_energy=True`, `is_valid_reading=False`.

---

## 14. Floor Area Validation

- All `50` buildings report positive integer `floor_area_sqm` (`2,775` to `11,403` sqm) with exactly 1 distinct floor area per `building_id` (`invalid_floor_area = 0`).

---

## 15. Occupancy Validation

- `1,752` blank rows converted to `pd.NA` and flagged `missing_occupancy=True` without invalidating `is_valid_reading`.
- `874,248` valid integer counts range from `4` to `879` (`0` negative, `0` fractional, `0` above `10,000`).

---

## 16. Temperature Validation

- `879` `"N/A"` rows converted to `NaN` and flagged `missing_temperature=True` without invalidating `is_valid_reading`.
- `875,121` valid temperatures range from `18.3` °C to `33.7` °C (`0` out of `[-50, 60]` °C bounds; negative temperatures inside `[-50, 0)` are explicitly allowed by rule).

---

## 17. Meter Status Validation

| Meter Status | Energy Bucket | Rows | `is_valid_reading=True` | Excluded |
|---|---|---|---|---|
| `OK` | `positive` | 861,108 | 861,108 | 0 |
| `OK` | `negative` | 876 | 0 | 876 |
| `OK` | `missing_or_null_marker` (`UNKNOWN`) | 876 | 0 | 876 |
| `ESTIMATED` | `positive` | 8,760 | 0 | 8,760 |
| `MISSING` | `missing_or_null_marker` (blank) | 4,380 | 0 | 4,380 |

---

## 18. Outlier Detection

- **Method:** Context-aware screening over valid `OK` readings grouped by `(building_id, reading_hour)` using the **99th percentile** (`P2-15`) when the group has at least `30` valid observations.
- **Result:** `9,382` valid readings (`1.0710%`) flagged `high_energy_review=True`.
- **Treatment & Limitations:** Readings are **not deleted or capped** and remain `is_valid_reading=True` because high consumption may reflect real peak campus demand. Screening uses a statistical percentile within each building-hour cell, so small seasonal shifts or genuine events are included until reviewed in context.

---

## 19. Quality Flags and Their Meanings

All 25 boolean quality flags are exported in `phase2_cleaned_readings.csv` and summarized in `outputs/phase2/quality_flag_summary.csv`:
- **Core integrity flags:** `missing_identifier`, `invalid_identifier`, `duplicate_reading`, `repeated_building_timestamp`, `invalid_timestamp`, `non_hourly_timestamp`, `timestamp_out_of_range`
- **Measurement & status flags:** `missing_energy`, `negative_energy`, `invalid_energy`, `missing_meter_status`, `unknown_meter_status`, `is_estimated_reading`, `meter_status_mismatch`
- **Supporting-field flags (do NOT invalidate `is_valid_reading`):** `unknown_building_type`, `invalid_floor_area`, `missing_occupancy`, `invalid_occupancy`, `missing_temperature`, `invalid_temperature`
- **Decision & review flags:** `is_valid_reading`, `is_valid_for_intensity`, `is_usable_with_estimated`, `high_energy_review`, `needs_review`

> **Note on `needs_review` (`24,274` rows):** `needs_review = True` when a reading is excluded from valid readings (`is_valid_reading=False`), flagged as a high-energy outlier (`high_energy_review=True`), or has `invalid_floor_area`, `invalid_occupancy`, `invalid_temperature`, or `unknown_building_type`. Missing occupancy or missing temperature alone does **not** trigger `needs_review` when the electricity reading is otherwise valid.

> **Note on `data_quality_after.csv` metrics:** For each column, `null_count` counts missing/null values, `invalid_value_count` counts non-null invalid values (such as negative `energy_kwh` or contradictory `meter_status`), and `flagged_issue_count` uses a Boolean OR (`missing | invalid`) so each affected row is counted once (`occupancy_count`: `null_count=1,752`, `invalid_value_count=0`, `flagged_issue_count=1,752`; `outdoor_temp_c`: `null_count=879`, `invalid_value_count=0`, `flagged_issue_count=879`). Similarly, `data_quality_before.csv` excludes missing values before checking fractional occupancy (`occupancy_count`: `missing_total=1,752`, `invalid_format_or_value_count=0`).

---

## 20. `is_valid_reading` Calculation

A row receives `is_valid_reading = True` if and only if **all** of the following hold:
1. No missing, invalid, or duplicate identifiers (`~missing_identifier & ~invalid_identifier & ~duplicate_reading`).
2. Valid, hourly, in-range, non-colliding timestamp (`~invalid_timestamp & ~non_hourly_timestamp & ~timestamp_out_of_range & ~repeated_building_timestamp`).
3. Valid non-negative energy measurement (`~invalid_energy`).
4. Confirmed direct meter status (`meter_status == "OK"`) with no contradiction (`~meter_status_mismatch`).

Supporting-field gaps (`missing_occupancy`, `missing_temperature`) do **not** invalidate `is_valid_reading`. On the real dataset: **`861,108` True (`98.3000%`)**, **`14,892` False (`1.7000%`)**.

---

## 21. Coverage Numerator and Denominator

Coverage is measured against the **calendar-expected hourly slots** (not merely delivered rows):
- **Formula:** `coverage_pct = 100 × (valid_reading_count / expected_reading_count)`
- **Full Study Period (`2024-01-02 00:00` to `2025-12-31 23:00`):**
  - Per building: `expected_reading_count = 17,520` hours (`730 × 24`).
  - Campus total: `861,108 / 876,000 = 98.3000%` (`99.3000%` if `ESTIMATED` readings are included).
- **Latest Complete Quarter (`2025Q4`: `2025-10-01 00:00` to `2025-12-31 23:00`):**
  - Per building: `expected_reading_count = 2,208` hours (`92 × 24`).
  - Campus total: `108,524 / 110,400 = 98.3007%` (`99.3007%` with `ESTIMATED`).
  - All `50` buildings exceed the `90%` eligibility threshold in `2025Q4` (minimum `94.1123%` for `BLD009` and `BLD017`, maximum `100.0000%`).

---

## 22. Audit Trail

`data/processed/phase2_audit_log.csv` logs every standardization, validation failure, and review flag with `source_row_number`, `record_id`, `meter_reading_id`, `building_id`, `column_name`, `original_value`, `cleaned_value`, `issue_type`, `rule_id`, `severity`, `action_taken`, and `reason`.
- **Total audit events:** `37,688` (`Review`: `20,773`, `Info`: `9,031`, `Error`: `7,884`).
- **Unique affected rows:** `35,605` (because `1,752` rows triggered two rules—e.g. `P2-08`/`P2-09` plus `P2-14` `meter_status_mismatch`—and `331` rows also overlapped on `building_type` or `occupancy`/`temperature` review flags).
- Sum of `matched_records` in `outputs/phase2/rule_register.csv` equals `37,688` exactly.

---

## 23. Before and After Cleaning Comparison

| Metric | Before Cleaning | After Cleaning | Status / Explanation |
|---|---|---|---|
| Total rows | 876,000 | 876,000 | Preserved 100% (no silent drops) |
| Distinct `building_type` values | 10 | 5 | `9,031` formatting variants standardized |
| Untrimmed text cells | 5,961 | 0 | All whitespace variations cleaned |
| `energy_kwh` missing / `UNKNOWN` | 5,256 (text) | 5,256 (`NaN`, flagged) | Converted to `NaN` + `missing_energy=True` |
| `energy_kwh` negative values | 876 (text) | 876 (float, flagged) | Numeric preserved for audit + `negative_energy=True` |
| `occupancy_count` blanks | 1,752 (text) | 1,752 (`pd.NA`, flagged) | Converted to null + `missing_occupancy=True` |
| `outdoor_temp_c` `"N/A"` | 879 (text) | 879 (`NaN`, flagged) | Converted to `NaN` + `missing_temperature=True` |
| `meter_status` contradictions | 1,752 unflagged | 1,752 flagged | `meter_status_mismatch=True` (`OK` + invalid kWh) |
| High-energy outlier screening | Unscreened | 9,382 flagged | `high_energy_review=True` (`is_valid_reading=True`) |
| Strict valid metered readings | Undetermined | 861,108 (98.3000%) | `is_valid_reading=True` |

---

## 24. Generated Output Files

- **Official pipeline dataset (used by Member 3 and Member 4):** `data/processed/phase2_cleaned_readings.csv` (`876,000` rows, `43` columns — gitignored by `.gitignore`)
- **Additional local convenience copy (for Phase 2 review/demo):** `src/phase2_cleaning/phase2_cleaned_readings.csv` (exact byte-for-byte copy, excluded from Git via `.git/info/exclude`; not a separate pipeline source of truth)
- `data/processed/phase2_audit_log.csv` (`37,688` audit rows, `12` columns — gitignored by `.gitignore`)
- `outputs/phase2/data_quality_before.csv`
- `outputs/phase2/data_quality_after.csv`
- `outputs/phase2/quality_flag_summary.csv`
- `outputs/phase2/rule_register.csv`
- `outputs/phase2/status_vs_energy.csv`
- `outputs/phase2/coverage_summary.csv`
- `outputs/phase2/cleaning_summary.json` (uses portable project-relative paths)
- `outputs/phase2/validation_report.md` (uses portable project-relative paths)

---

## 25. Installation Instructions

```powershell
cd D:\Calibo\Hackathon\Hackathon-2\campus-energy-pipeline
pip install -r requirements.txt
```

---

## 26. Phase 1 Execution Commands

```powershell
python -m src.phase1_ingestion.ingest_and_reconcile
```

---

## 27. Phase 2 Execution Commands

```powershell
python -m src.phase2_cleaning.data_cleaning
```

If you re-run `data_cleaning.py`, refresh the optional local convenience copy in `src/phase2_cleaning/` so both files stay identical:

```powershell
Copy-Item -Path "data\processed\phase2_cleaned_readings.csv" -Destination "src\phase2_cleaning\phase2_cleaned_readings.csv" -Force
```

Both large CSV files are excluded from Git tracking (`.gitignore` covers `data/processed/*` and `.git/info/exclude` covers `/src/phase2_cleaning/phase2_cleaned_readings.csv`).

---

## 28. Testing Commands

```powershell
python -m py_compile src/phase2_cleaning/data_cleaning.py src/phase2_cleaning/test_data_cleaning.py
python -m unittest src.phase2_cleaning.test_data_cleaning -v
```

---

## 29. Actual Verification Results

- **Unit & Regression Tests:** `13` tests ran — **`OK` (13/13 PASS, 0 failed, 0 skipped)** covering edge cases, pre/post-cleaning report consistency, `needs_review` logic, and portable report paths.
- **Full Dataset Execution (Run 1 & Run 2):** `876,000` input rows → `876,000` output rows, `final_status: "PASS"`, all `8` automated integrity checks `True`.
- **Repeatability & Byte-for-Byte Copy:** SHA-256 checksums across Run 1 and Run 2 matched identically (`True`) for all 8 CSV outputs, and `src/phase2_cleaning/phase2_cleaned_readings.csv` matches `data/processed/phase2_cleaned_readings.csv` byte-for-byte (`c3eb4850053d67157d473072562c9e104961a656270b038fd43574deb8f3ffaa`).
- **Raw & Phase 1 Integrity:** Raw CSV SHA-256 unchanged (`82f8310c8b075728a5fade9abfba6391a993101dfede625a66717cde54437652`); `src/phase1_ingestion/` and `outputs/phase1/` have zero modifications.

---

## 30. Known Limitations

- `8,760` `ESTIMATED` readings (`1.0%`) are excluded from strict `is_valid_reading` by default; downstream phases can test sensitivity using `is_usable_with_estimated`.
- `9,382` valid readings flagged `high_energy_review=True` have not been field-verified by facilities staff and could reflect either genuine peak operations or meter spikes.
- `1,752` missing `occupancy_count` rows and `879` missing `outdoor_temp_c` rows remain `null` and should be handled appropriately if occupancy- or weather-normalized models are built later.

---

## 31. Handover to Member 3 and Member 4

- **Primary dataset:** `data/processed/phase2_cleaned_readings.csv`
- **Member 3 (Consumption Analysis):** Filter `is_valid_reading == True` (`861,108` rows) for strict metered consumption by building, `building_type`, month, `reading_hour`, and `is_weekend`; optionally compare against `is_usable_with_estimated == True` (`869,868` rows) and use `outputs/phase2/coverage_summary.csv` for coverage numerators/denominators.
- **Member 4 (Energy Intensity & Ranking):** Filter `is_valid_for_intensity == True` (`861,108` rows) for `kWh / (valid_hours × floor_area_sqm)`, and use `outputs/phase2/coverage_summary.csv` (`LATEST_COMPLETE_QUARTER_2025Q4`, `meets_90pct_threshold == True`) to filter `>= 90%` coverage buildings in `2025Q4`.

---

## 32. Final Completion Checklist

- [x] Switched to `phase2-cleaning` branch and verified Phase 1 outputs (`876,000` accepted rows)
- [x] Created standalone `src/phase2_cleaning/data_cleaning.py` reusing `src/common/config.py`
- [x] Profiled before cleaning (`outputs/phase2/data_quality_before.csv`)
- [x] Standardized text, nulls, types, identifiers, timestamps, measurements, and `meter_status`
- [x] Screened building-hour 99th-percentile outliers (`high_energy_review`)
- [x] Computed `is_valid_reading`, `is_valid_for_intensity`, `is_usable_with_estimated`, and coverage metrics
- [x] Generated full audit trail (`phase2_audit_log.csv`) and rule register (`P2-01`..`P2-15`)
- [x] Executed on all `876,000` records, passed `9/9` unit tests, verified repeatability, and updated `docs/data_contract.md` and `docs/rule_register.md`
