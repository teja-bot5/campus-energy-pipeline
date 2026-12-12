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
_Member 2 fills this in: the cleaned file name, column types, `is_valid_reading` flag, and coverage numerator/denominator._

## Phase 3 / 4 → Phase 5
_Members 3 & 4 fill this in: the output tables/CSVs and the chart files._
