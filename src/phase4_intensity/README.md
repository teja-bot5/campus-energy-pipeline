# Phase 4 – Energy intensity and ranking

```bash
python -m src.phase4_intensity.energy_intensity
```

Reads `data/processed/phase2_cleaned_readings.csv` and works on the latest complete quarter in the data (2025 Q4, 2,208 hours per building).

1. Valid hours and kWh per building (valid readings only).
2. Coverage = valid hours ÷ 2,208. Buildings under 90% are not ranked.
3. Intensity = kWh ÷ (valid hours × floor area).
4. Relative intensity = intensity ÷ median of eligible buildings of the same type.
5. Rank highest first, keep up to 5.

| Output (`outputs/phase4/`) | What it shows |
|---|---|
| `energy_intensity.csv` | All 50 buildings with coverage, eligibility and intensity |
| `type_medians.csv` | Median intensity per type |
| `building_ranking.csv` | Eligible buildings ranked |
| `top_five_buildings.csv` | The shortlist |
| `ranking_summary.json` | Period, threshold, shortlist and rules in one place |

Result: BLD041, BLD007, BLD019, BLD033, BLD050. Rules P4-01 to P4-03 in `docs/rule_register.md`.
