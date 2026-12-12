# Phase 1 - Dataset overview

- File: `UC01_Campus_Energy_Unclean_888k.csv`  (87,076,138 bytes)
- SHA-256: `82f8310c8b075728a5fade9abfba6391a993101dfede625a66717cde54437652`
- Run: `20261212T165837Z-fdca82`  status **PASS**
- Received data rows: **888,000** (expected 888,000)
- Distinct meter_reading_id: 876,000
- Accepted unique readings passed to Phase 2: **876,000**

## Row accounting (each received row counted once)

| Category | Rows |
|---|---|
| unique_single | 864,000 |
| exact_repeat_kept | 12,000 |
| exact_repeat_dropped | 12,000 |
| format_variant_kept | 0 |
| format_variant_dropped | 0 |
| conflict_unresolved | 0 |
| missing_id | 0 |
| **Total** | **888,000** |

## Columns

| Column | Empty | Null markers | Untrimmed |
|---|---|---|---|
| record_id | 0 | 0 | 0 |
| meter_reading_id | 0 | 0 | 0 |
| building_id | 0 | 0 | 0 |
| building_type | 0 | 0 | 6,051 |
| reading_time | 0 | 0 | 0 |
| floor_area_sqm | 0 | 0 | 0 |
| occupancy_count | 1,781 | 0 | 0 |
| outdoor_temp_c | 0 | 895 | 0 |
| energy_kwh | 4,446 | 892 | 0 |
| meter_status | 0 | 4,446 | 0 |
| source_batch | 0 | 0 | 0 |

## First record
| Field | Raw value |
|---|---|
| record_id | `ROW000000001` |
| meter_reading_id | `MR000000001` |
| building_id | `BLD001` |
| building_type | `Academic` |
| reading_time | `2024-01-02T00:00:00` |
| floor_area_sqm | `3319` |
| occupancy_count | `8` |
| outdoor_temp_c | `23.9` |
| energy_kwh | `UNKNOWN` |
| meter_status | `OK` |
| source_batch | `CAMPUS_2024` |

## Middle record
| Field | Raw value |
|---|---|
| record_id | `ROW000444000` |
| meter_reading_id | `MR000444000` |
| building_id | `BLD050` |
| building_type | `Recreation` |
| reading_time | `2025-01-05T23:00:00` |
| floor_area_sqm | `2950` |
| occupancy_count | `5` |
| outdoor_temp_c | `23.5` |
| energy_kwh | `` |
| meter_status | `MISSING` |
| source_batch | `CAMPUS_2025` |

## Last record
| Field | Raw value |
|---|---|
| record_id | `ROW000888000` |
| meter_reading_id | `MR000875947` |
| building_id | `BLD048` |
| building_type | `Recreation` |
| reading_time | `2025-12-31T18:00:00` |
| floor_area_sqm | `10412` |
| occupancy_count | `407` |
| outdoor_temp_c | `24.0` |
| energy_kwh | `66.57` |
| meter_status | `OK` |
| source_batch | `REPLAY_Q4_2025` |
