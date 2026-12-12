# Rule register

Each member adds their own rules. Use the same columns throughout.

| ID | Phase | Field | Condition | Severity | Action | Reason |
|---|---|---|---|---|---|---|
| P1-01 | 1 | (file) | Source file | Info | Record size + SHA-256; never modify | Proves which file the results came from |
| P1-02 | 1 | (all) | Reading | Info | Read every value as raw text; no auto-NaN | Keeps original values before any conversion |
| P1-03 | 1 | meter_reading_id | Empty or null marker | High | `missing_id`; not accepted | Can't identify the reading |
| P1-04 | 1 | meter_reading_id | Repeated, all values identical | Low | Keep first row (`exact_repeat_kept`); later copies `exact_repeat_dropped` | Same reading delivered twice; count the hour once |
| P1-05 | 1 | meter_reading_id | Repeated, values differ only in spaces/letter case | Low | Keep first row (`format_variant_kept`); others `format_variant_dropped` | Same content, different formatting |
| P1-06 | 1 | meter_reading_id | Repeated, real values disagree | High | All copies `conflict_unresolved`; not accepted; listed in `phase1_conflict_rows.csv` with the columns that differ | Can't tell which copy is correct, so it's left visible and not guessed |
| P1-08 | 1 | record_id, source_batch | Differ between copies of the same meter_reading_id | Info | Ignored when comparing copies | They describe the delivery (row number, batch/replay), not the reading. A replayed batch is still the same reading |
| P1-07 | 1 | building_id + timestamp | More than one accepted id for same building-hour | Medium | Reported in `building_hour_collisions.csv`; not removed in Phase 1 | Phase 2 decides; may be double counting |
