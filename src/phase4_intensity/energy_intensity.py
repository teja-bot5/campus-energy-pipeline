"""
Phase 4 - Energy intensity and building ranking (Member 4)

Input : data/processed/phase2_cleaned_readings.csv  (Phase 2 output)
Rules :
  - Period = latest COMPLETE quarter in the data (detected from reading_quarter).
  - Valid hours = readings with is_valid_reading == True in that quarter.
  - Coverage = valid hours / expected hours in the quarter. Eligible if >= 90%.
  - Intensity = total valid kWh / (valid hours x floor_area_sqm).
  - Peer value = building intensity / median intensity of eligible buildings of the same type.
  - Rank by peer value, highest first; shortlist up to 5.
Output: outputs/phase4/*.csv, ranking_summary.json

Run from repo root:  python src/phase4_intensity/energy_intensity.py
"""
import json
import pandas as pd
from pathlib import Path

CLEAN_FILE = "data/processed/phase2_cleaned_readings.csv"
OUT = Path("outputs/phase4")
OUT.mkdir(parents=True, exist_ok=True)
MIN_COVERAGE = 90
SHORTLIST = 5

df = pd.read_csv(CLEAN_FILE, dtype={"meter_reading_id": str, "building_id": str})
df["is_valid_reading"] = df["is_valid_reading"].astype(str).str.lower().eq("true")
df["reading_time"] = pd.to_datetime(df["reading_time"], errors="coerce")
df["energy_kwh"] = pd.to_numeric(df["energy_kwh"], errors="coerce")
df["floor_area_sqm"] = pd.to_numeric(df["floor_area_sqm"], errors="coerce")

# Building reference (one row per building; Phase 2 confirmed type/area are consistent)
buildings = df.drop_duplicates("building_id")[["building_id", "building_type", "floor_area_sqm"]]

# Latest complete quarter: data must reach the last hour of that quarter
q = pd.PeriodIndex(df["reading_quarter"].dropna().unique(), freq="Q").sort_values()
last_ts = df["reading_time"].max()
latest = q[-1] if last_ts >= q[-1].end_time.floor("h") else q[-2]
q_start, q_end = latest.start_time, latest.end_time.floor("h")
EXPECTED_HOURS = int((q_end - q_start) / pd.Timedelta(hours=1)) + 1

quarter = df[(df["reading_quarter"] == str(latest)) & df["is_valid_reading"]]

result = quarter.groupby("building_id").agg(
    total_kwh=("energy_kwh", "sum"),
    valid_hours=("reading_time", "nunique"),
).reset_index()
result = buildings.merge(result, on="building_id", how="left")
result[["valid_hours", "total_kwh"]] = result[["valid_hours", "total_kwh"]].fillna(0)

result["expected_hours"] = EXPECTED_HOURS
result["coverage_pct"] = result["valid_hours"] / EXPECTED_HOURS * 100
result["eligible"] = result["coverage_pct"] >= MIN_COVERAGE
result["intensity"] = (result["total_kwh"] / (result["valid_hours"] * result["floor_area_sqm"])
                       ).where(result["valid_hours"] > 0)

# Peer comparison among eligible buildings
eligible = result[result["eligible"]].copy()
type_medians = eligible.groupby("building_type")["intensity"].median()
eligible["type_median"] = eligible["building_type"].map(type_medians)
eligible["relative_intensity"] = eligible["intensity"] / eligible["type_median"]

ranking = eligible.sort_values("relative_intensity", ascending=False).reset_index(drop=True)
ranking["rank"] = range(1, len(ranking) + 1)
top_five = ranking.head(SHORTLIST)

# Outputs (one file per purpose)
result.to_csv(OUT / "energy_intensity.csv", index=False)          # all 50 buildings + coverage
type_medians.rename("median_intensity").reset_index().to_csv(OUT / "type_medians.csv", index=False)
ranking.to_csv(OUT / "building_ranking.csv", index=False)         # eligible buildings, ranked
top_five.to_csv(OUT / "top_five_buildings.csv", index=False)

summary = {
    "period": str(latest),
    "window": [str(q_start), str(q_end)],
    "expected_hours_per_building": EXPECTED_HOURS,
    "min_coverage_pct": MIN_COVERAGE,
    "buildings_total": int(len(result)),
    "buildings_eligible": int(len(eligible)),
    "shortlist": top_five["building_id"].tolist(),
    "rules": "is_valid_reading == True; intensity = kWh / (valid hours x floor_area_sqm); "
             "rank by intensity / building_type median",
}
(OUT / "ranking_summary.json").write_text(json.dumps(summary, indent=2))

print("Member 4 analysis completed!")
print(f"Period: {latest}  expected hours/building: {EXPECTED_HOURS}")
print("Eligible buildings:", len(eligible))
print("Top five buildings:")
print(top_five[["building_id", "building_type", "coverage_pct", "intensity", "relative_intensity"]]
      .to_string(index=False))
print("Outputs saved in outputs/phase4/")
