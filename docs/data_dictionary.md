# Data dictionary

Source: `UC01_Campus_Energy_Unclean_888k.csv`, 888,000 rows, 11 columns.
Counts below are from the raw file (Phase 1 `outputs/phase1/column_profile.csv` and `category_values_raw.csv`).

| Column | Meaning | Raw type | Example | Issues found in raw file | Handled in |
|---|---|---|---|---|---|
| record_id | Row number of the delivery (one per delivered row) | text | `ROW000000001` | None. Differs between a reading and its replayed copy | Ignored when comparing repeats (P1-08) |
| meter_reading_id | Business key: one building at one hour | text | `MR000000001` | 12,000 IDs delivered twice (replay batch) | Phase 1: first copy kept, replay dropped |
| building_id | Building identifier | text | `BLD001` | None. 50 buildings | Reference table key (Phase 5) |
| building_type | Building category, used for peer medians | text | `Academic` | 6,051 values with extra spaces; casing variants (`academic `, `RESIDENCE`, ` administration`, `library `, `RECREATION`) | Phase 2: mapped to 5 standard types (9,031 rows) |
| reading_time | Hour of the reading | datetime (ISO text) | `2024-01-02T00:00:00` | None. Range 2024-01-02 00:00 to 2025-12-31 23:00, hourly | Phase 2: parsed; quarter, hour, weekday derived |
| floor_area_sqm | Building floor area, m² | number | `3319` | None. Same value for every row of a building | Intensity denominator (Phase 4) |
| occupancy_count | People in the building that hour | integer | `8` | 1,781 empty | Phase 2: null, flagged; reading stays valid |
| outdoor_temp_c | Outside temperature, °C | number | `23.9` | 895 null markers (`N/A`) | Phase 2: null, flagged; reading stays valid |
| energy_kwh | Electricity used in that hour, kWh | number | `66.57` | 4,446 empty, 892 `UNKNOWN`, negative values | Phase 2: invalid, excluded from energy figures |
| meter_status | Meter's own status | text | `OK` | Values `OK`, `ESTIMATED` (8,869), `MISSING` (4,446) | Phase 2: only `OK` counts as valid |
| source_batch | Delivery batch | text | `CAMPUS_2024` | `CAMPUS_2024` 438,000, `CAMPUS_2025` 438,000, `REPLAY_Q4_2025` 12,000 | Ignored when comparing repeats (P1-08) |

Raw counts include the 12,000 replayed rows, so they are slightly higher than the Phase 2 counts on 876,000 unique readings.

