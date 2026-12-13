# Phase 3 – Consumption analysis

```bash
python -m src.phase3_consumption.consumption_analysis
```

Reads `data/processed/phase2_cleaned_readings.csv`. Energy numbers use valid readings only; every table also shows how many readings each group had and what share were valid.

| Output (`outputs/phase3/`) | What it shows |
|---|---|
| `building_consumption.csv` | Per building: total and average kWh, valid-reading rate, intensity |
| `type_consumption.csv` | Per type: same, plus number of buildings and median building intensity |
| `monthly_consumption.csv` | Per month; 2024-01 is marked as a partial month |
| `hourly_consumption.csv` | Per hour of day |
| `weekday_weekend.csv` | Weekday vs weekend |
| `*_chart.png` | Top 10 buildings, intensity by type, monthly, hourly, weekday/weekend |

Types are compared by intensity, not total kWh, because Academic has 20 buildings and Library only 5. Rules P3-01 to P3-03 in `docs/rule_register.md`.
