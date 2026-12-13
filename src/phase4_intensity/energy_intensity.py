
import pandas as pd
from pathlib import Path

RAW_FILE = "data/raw/UC01_Campus_Energy_Unclean_888k.csv"
OUT = Path("outputs/phase4")
OUT.mkdir(parents=True, exist_ok=True)

# Load raw dataset
df = pd.read_csv(RAW_FILE)

# Convert columns
df["reading_time"] = pd.to_datetime(
    df["reading_time"], errors="coerce"
)
df["energy_kwh"] = pd.to_numeric(
    df["energy_kwh"], errors="coerce"
)
df["floor_area_sqm"] = pd.to_numeric(
    df["floor_area_sqm"], errors="coerce"
)

# Save building information before filtering
buildings = df[
    ["building_id", "building_type", "floor_area_sqm"]
].dropna().drop_duplicates("building_id")

# Select Q4 2025
quarter = df[
    (df["reading_time"] >= "2025-10-01") &
    (df["reading_time"] < "2026-01-01")
].copy()

# Provisional validity rules
quarter = quarter.dropna(subset=[
    "meter_reading_id", "building_id",
    "reading_time", "energy_kwh",
    "floor_area_sqm"
])

quarter = quarter[
    (quarter["meter_status"] == "OK") &
    (quarter["energy_kwh"] >= 0) &
    (quarter["floor_area_sqm"] > 0)
].copy()

# Remove repeated readings provisionally
quarter = quarter.drop_duplicates(
    subset="meter_reading_id", keep="first"
)

# Calculate building-level results
result = quarter.groupby("building_id").agg(
    total_kwh=("energy_kwh", "sum"),
    valid_hours=("reading_time", "nunique")
).reset_index()

result = buildings.merge(
    result, on="building_id", how="left"
)

result["valid_hours"] = result["valid_hours"].fillna(0)
result["total_kwh"] = result["total_kwh"].fillna(0)

# Q4 2025 has 92 days = 2208 expected hours
EXPECTED_HOURS = 2208

result["coverage_pct"] = (
    result["valid_hours"] / EXPECTED_HOURS * 100
)

# Energy intensity
result["intensity"] = (
    result["total_kwh"] /
    (result["valid_hours"] * result["floor_area_sqm"])
).where(result["valid_hours"] > 0)

# Save coverage for all buildings
result.to_csv(OUT / "coverage.csv", index=False)

# Keep buildings with at least 90% coverage
eligible = result[
    result["coverage_pct"] >= 90
].copy()

# Median for each building type
type_medians = eligible.groupby(
    "building_type"
)["intensity"].median()

eligible["type_median"] = (
    eligible["building_type"].map(type_medians)
)

# Relative intensity
eligible["relative_intensity"] = (
    eligible["intensity"] / eligible["type_median"]
)

# Rank buildings
ranking = eligible.sort_values(
    "relative_intensity", ascending=False
)

ranking["rank"] = range(1, len(ranking) + 1)

ranking.to_csv(
    OUT / "building_ranking.csv", index=False
)

# Select maximum five buildings
top_five = ranking.head(5)

top_five.to_csv(
    OUT / "top_five_buildings.csv", index=False
)

# Save intensity results
result.to_csv(
    OUT / "energy_intensity.csv", index=False
)

print("Member 4 analysis completed!")
print("Eligible buildings:", len(eligible))
print("Top five buildings:")
print(top_five[
    ["building_id", "coverage_pct",
     "intensity", "relative_intensity"]
].to_string(index=False))

print("Outputs saved in outputs/phase4/")
print("NOTE: These are provisional raw-data results.")
