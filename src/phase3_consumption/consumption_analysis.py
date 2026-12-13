
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# File locations
RAW_FILE = "data/raw/UC01_Campus_Energy_Unclean_888k.csv"
OUT = Path("outputs/phase3")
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

# PROVISIONAL analysis filters
df = df.dropna(subset=[
    "meter_reading_id", "building_id",
    "building_type", "reading_time",
    "energy_kwh", "floor_area_sqm"
])

df = df[
    (df["meter_status"] == "OK") &
    (df["energy_kwh"] >= 0) &
    (df["floor_area_sqm"] > 0)
].copy()

# Remove repeated meter readings provisionally
df = df.drop_duplicates(
    subset="meter_reading_id", keep="first"
)

# 1. Building-wise consumption
building = df.groupby("building_id").agg(
    total_kwh=("energy_kwh", "sum"),
    average_kwh=("energy_kwh", "mean"),
    reading_count=("meter_reading_id", "nunique")
).reset_index()

building.to_csv(
    OUT / "building_consumption.csv", index=False
)

# 2. Building-type consumption
types = df.groupby("building_type").agg(
    total_kwh=("energy_kwh", "sum"),
    average_kwh=("energy_kwh", "mean"),
    reading_count=("meter_reading_id", "nunique")
).reset_index()

types.to_csv(
    OUT / "type_consumption.csv", index=False
)

# 3. Monthly consumption
df["month"] = df["reading_time"].dt.to_period("M").astype(str)

monthly = df.groupby("month").agg(
    total_kwh=("energy_kwh", "sum"),
    average_kwh=("energy_kwh", "mean"),
    reading_count=("meter_reading_id", "nunique")
).reset_index()

monthly.to_csv(
    OUT / "monthly_consumption.csv", index=False
)

# 4. Hour-wise consumption
df["hour"] = df["reading_time"].dt.hour

hourly = df.groupby("hour").agg(
    total_kwh=("energy_kwh", "sum"),
    average_kwh=("energy_kwh", "mean")
).reset_index()

hourly.to_csv(OUT / "hourly_consumption.csv", index=False)

# 5. Weekday vs weekend
df["day_type"] = (
    df["reading_time"].dt.dayofweek
    .map(lambda x: "Weekend" if x >= 5 else "Weekday")
)

day_usage = df.groupby("day_type").agg(
    total_kwh=("energy_kwh", "sum"),
    average_kwh=("energy_kwh", "mean"),
    reading_count=("meter_reading_id", "nunique")
).reset_index()

day_usage.to_csv(
    OUT / "weekday_weekend.csv", index=False
)

# Charts
building.nlargest(10, "total_kwh").plot(
    x="building_id", y="total_kwh",
    kind="bar", legend=False, title="Top 10 Buildings"
)
plt.ylabel("Energy (kWh)")
plt.tight_layout()
plt.savefig(OUT / "building_chart.png")
plt.close()

types.plot(
    x="building_type", y="total_kwh",
    kind="bar", legend=False,
    title="Consumption by Building Type"
)
plt.ylabel("Energy (kWh)")
plt.tight_layout()
plt.savefig(OUT / "type_chart.png")
plt.close()

monthly.plot(
    x="month", y="total_kwh",
    kind="line", marker="o", legend=False,
    title="Monthly Electricity Consumption"
)
plt.xticks(rotation=45)
plt.ylabel("Energy (kWh)")
plt.tight_layout()
plt.savefig(OUT / "monthly_chart.png")
plt.close()

print("Member 3 analysis completed!")
print("Outputs saved in outputs/phase3/")
print("NOTE: These are provisional raw-data results.")
