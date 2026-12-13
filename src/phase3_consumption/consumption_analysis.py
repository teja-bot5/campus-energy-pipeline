"""
Phase 3 - Electricity consumption analysis (Member 3)

Input : data/processed/phase2_cleaned_readings.csv  (Phase 2 output)
Rule  : only rows with is_valid_reading == True are used for kWh numbers.
        All rows are used as the denominator for valid-reading rates.
Output: outputs/phase3/*.csv and *.png

Run from repo root:  python src/phase3_consumption/consumption_analysis.py
"""
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

CLEAN_FILE = "data/processed/phase2_cleaned_readings.csv"
OUT = Path("outputs/phase3")
OUT.mkdir(parents=True, exist_ok=True)

# Load cleaned dataset (all 876,000 rows; ids stay as text)
df = pd.read_csv(CLEAN_FILE, dtype={"meter_reading_id": str, "building_id": str})
df["is_valid_reading"] = df["is_valid_reading"].astype(str).str.lower().eq("true")
df["reading_time"] = pd.to_datetime(df["reading_time"], errors="coerce")
df["energy_kwh"] = pd.to_numeric(df["energy_kwh"], errors="coerce")
df["floor_area_sqm"] = pd.to_numeric(df["floor_area_sqm"], errors="coerce")

df["month"] = df["reading_time"].dt.to_period("M").astype(str)
df["hour"] = df["reading_time"].dt.hour
df["day_type"] = df["reading_time"].dt.dayofweek.map(lambda x: "Weekend" if x >= 5 else "Weekday")

valid = df[df["is_valid_reading"]].copy()


def summarise(keys):
    """kWh stats from valid rows + valid-reading rate against all delivered rows."""
    k = keys if isinstance(keys, list) else [keys]
    allrows = df.groupby(k).agg(total_readings=("meter_reading_id", "nunique"))
    v = valid.groupby(k).agg(
        valid_readings=("meter_reading_id", "nunique"),
        total_kwh=("energy_kwh", "sum"),
        average_kwh=("energy_kwh", "mean"),
        area_hours=("floor_area_sqm", "sum"),   # sum of floor area over valid hours
    )
    out = allrows.join(v, how="left").fillna({"valid_readings": 0, "total_kwh": 0})
    out["valid_reading_rate_pct"] = (100 * out["valid_readings"] / out["total_readings"]).round(2)
    # kWh per sqm per valid hour (same definition as Phase 4 intensity)
    out["intensity_kwh_per_sqm_hr"] = out["total_kwh"] / out["area_hours"]
    return out.drop(columns="area_hours").reset_index()


# 1. Building-wise consumption
building = summarise("building_id")
info = df.drop_duplicates("building_id")[["building_id", "building_type", "floor_area_sqm"]]
building = info.merge(building, on="building_id")
building.to_csv(OUT / "building_consumption.csv", index=False)

# 2. Building-type comparison (by intensity, because groups have different building counts)
types = summarise("building_type")
types.insert(1, "buildings", types["building_type"].map(info["building_type"].value_counts()))
types["median_building_intensity"] = types["building_type"].map(
    building.groupby("building_type")["intensity_kwh_per_sqm_hr"].median())
types.to_csv(OUT / "type_consumption.csv", index=False)

# 3. Monthly consumption
monthly = summarise("month")
days = df.groupby("month")["reading_time"].apply(lambda s: s.dt.date.nunique())
monthly["days_in_data"] = monthly["month"].map(days)
monthly["note"] = ""
monthly.loc[monthly["month"] == "2024-01", "note"] = "partial month: data starts 2024-01-02"
monthly.to_csv(OUT / "monthly_consumption.csv", index=False)

# 4. Hour-wise consumption
hourly = summarise("hour")
hourly.to_csv(OUT / "hourly_consumption.csv", index=False)

# 5. Weekday vs weekend
day_usage = summarise("day_type")
day_usage.to_csv(OUT / "weekday_weekend.csv", index=False)


# ---------------- Charts ----------------
def save(name, ylabel, note=None):
    plt.ylabel(ylabel)
    if note:
        plt.figtext(0.01, 0.01, note, fontsize=7, color="gray")
    plt.tight_layout()
    plt.savefig(OUT / name, dpi=150)
    plt.close()


NOTE = "Valid readings only (is_valid_reading = True), 2024-01-02 to 2025-12-31"

building.nlargest(10, "total_kwh").plot(
    x="building_id", y="total_kwh", kind="bar", legend=False,
    title="Top 10 Buildings by Total Consumption")
save("building_chart.png", "Energy (kWh)", NOTE)

types.plot(x="building_type", y="intensity_kwh_per_sqm_hr", kind="bar", legend=False,
           title="Energy Intensity by Building Type")
save("type_chart.png", "kWh per sqm per hour", NOTE)

monthly.plot(x="month", y="average_kwh", kind="line", marker="o", legend=False,
             title="Average Hourly Consumption by Month")
plt.xticks(rotation=45)
save("monthly_chart.png", "Average kWh per reading", NOTE + " | Jan 2024 is partial")

hourly.plot(x="hour", y="average_kwh", kind="line", marker="o", legend=False,
            title="Average Consumption by Hour of Day")
plt.xticks(range(0, 24))
save("hourly_chart.png", "Average kWh per reading", NOTE)

day_usage.plot(x="day_type", y="average_kwh", kind="bar", legend=False,
               title="Weekday vs Weekend Average Consumption")
save("weekday_weekend_chart.png", "Average kWh per reading", NOTE)

print("Member 3 analysis completed!")
print(f"Rows: {len(df):,}  valid: {len(valid):,}  ({100*len(valid)/len(df):.2f}%)")
print("Outputs saved in outputs/phase3/")
