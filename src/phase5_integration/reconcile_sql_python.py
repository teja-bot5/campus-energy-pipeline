import pandas as pd
import numpy as np
from pathlib import Path
import json

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]

PHASE3_DIR = BASE_DIR / "outputs" / "phase3"
PHASE4_DIR = BASE_DIR / "outputs" / "phase4"
PHASE5_DIR = BASE_DIR / "outputs" / "phase5"

print("=" * 70)
print("SQL VS PYTHON RECONCILIATION")
print("=" * 70)

results = []


# --------------------------------------------------
# RECONCILIATION FUNCTION
# --------------------------------------------------

def record_result(name, passed, details):

    results.append({
        "check": name,
        "status": "PASS" if passed else "FAIL",
        "details": details
    })

    print(
        f"{'PASS' if passed else 'FAIL'}: "
        f"{name} - {details}"
    )


def compare_numeric(
    name,
    python_values,
    sql_values,
    tolerance=0.02
):

    python_values = np.asarray(python_values, dtype=float)
    sql_values = np.asarray(sql_values, dtype=float)

    if len(python_values) != len(sql_values):
        record_result(
            name,
            False,
            "Different number of records"
        )
        return

    differences = np.abs(python_values - sql_values)

    max_difference = (
        float(differences.max()) if len(differences) else 0
    )

    passed = bool(np.all(differences <= tolerance))

    record_result(
        name,
        passed,
        f"Maximum difference = {max_difference:.8f}"
    )


# --------------------------------------------------
# 1. MONTHLY CONSUMPTION
# --------------------------------------------------

python_monthly = pd.read_csv(
    PHASE3_DIR / "monthly_consumption.csv"
)

sql_monthly = pd.read_csv(
    PHASE5_DIR / "sql_monthly_consumption.csv"
)

python_monthly = python_monthly.sort_values("month")
sql_monthly = sql_monthly.sort_values("month")

record_result(
    "Monthly record count",
    len(python_monthly) == len(sql_monthly) == 24,
    f"Python={len(python_monthly)}, SQL={len(sql_monthly)}"
)

record_result(
    "Monthly period alignment",
    python_monthly["month"].tolist()
    == sql_monthly["month"].tolist(),
    "Month labels match"
)

compare_numeric(
    "Monthly valid readings",
    python_monthly["valid_readings"],
    sql_monthly["valid_readings"],
    tolerance=0
)

compare_numeric(
    "Monthly total energy",
    python_monthly["total_kwh"],
    sql_monthly["total_energy_kwh"]
)

compare_numeric(
    "Monthly average energy",
    python_monthly["average_kwh"],
    sql_monthly["average_energy_kwh"],
    tolerance=0.01
)


# --------------------------------------------------
# 2. BUILDING CONSUMPTION
# --------------------------------------------------

python_building = pd.read_csv(
    PHASE3_DIR / "building_consumption.csv"
)

sql_building = pd.read_csv(
    PHASE5_DIR / "sql_building_consumption.csv"
)

python_building = python_building.sort_values("building_id")
sql_building = sql_building.sort_values("building_id")

record_result(
    "Building count",
    len(python_building) == len(sql_building) == 50,
    f"Python={len(python_building)}, SQL={len(sql_building)}"
)

record_result(
    "Building ID alignment",
    python_building["building_id"].tolist()
    == sql_building["building_id"].tolist(),
    "All building IDs match"
)

compare_numeric(
    "Building total energy",
    python_building["total_kwh"],
    sql_building["total_energy_kwh"]
)

compare_numeric(
    "Building valid readings",
    python_building["valid_readings"],
    sql_building["valid_readings"],
    tolerance=0
)


# --------------------------------------------------
# 3. BUILDING TYPE CONSUMPTION
# --------------------------------------------------

python_type = pd.read_csv(
    PHASE3_DIR / "type_consumption.csv"
)

sql_type = pd.read_csv(
    PHASE5_DIR / "sql_building_type_consumption.csv"
)

python_type = python_type.sort_values("building_type")
sql_type = sql_type.sort_values("building_type")

record_result(
    "Building type alignment",
    python_type["building_type"].tolist()
    == sql_type["building_type"].tolist(),
    "All building types match"
)

compare_numeric(
    "Building type total energy",
    python_type["total_kwh"],
    sql_type["total_energy_kwh"]
)


# --------------------------------------------------
# 4. HOURLY CONSUMPTION
# --------------------------------------------------

python_hourly = pd.read_csv(
    PHASE3_DIR / "hourly_consumption.csv"
)

sql_hourly = pd.read_csv(
    PHASE5_DIR / "sql_hourly_consumption.csv"
)

python_hourly = python_hourly.sort_values("hour")
sql_hourly = sql_hourly.sort_values("reading_hour")

record_result(
    "Hourly record count",
    len(python_hourly) == len(sql_hourly) == 24,
    "24 hourly records expected"
)

compare_numeric(
    "Hourly valid readings",
    python_hourly["valid_readings"],
    sql_hourly["valid_readings"],
    tolerance=0
)

compare_numeric(
    "Hourly total energy",
    python_hourly["total_kwh"],
    sql_hourly["total_energy_kwh"]
)


# --------------------------------------------------
# 5. WEEKDAY VS WEEKEND
# --------------------------------------------------

python_day = pd.read_csv(
    PHASE3_DIR / "weekday_weekend.csv"
)

sql_day = pd.read_csv(
    PHASE5_DIR / "sql_weekday_weekend.csv"
)

python_day = python_day.sort_values(
    "day_type"
).reset_index(drop=True)

sql_day = sql_day.sort_values(
    "day_category"
).reset_index(drop=True)

record_result(
    "Weekday/weekend alignment",
    python_day["day_type"].tolist()
    == sql_day["day_category"].tolist(),
    "Categories match"
)

compare_numeric(
    "Weekday/weekend valid readings",
    python_day["valid_readings"],
    sql_day["valid_readings"]
)

compare_numeric(
    "Weekday/weekend total energy",
    python_day["total_kwh"],
    sql_day["total_energy_kwh"]
)

compare_numeric(
    "Weekday/weekend average energy",
    python_day["average_kwh"],
    sql_day["average_energy_kwh"]
)

# --------------------------------------------------
# 6. PEER-RELATIVE INTENSITY
# --------------------------------------------------

python_intensity = pd.read_csv(
    PHASE4_DIR / "building_ranking.csv"
)

sql_intensity = pd.read_csv(
    PHASE5_DIR / "sql_peer_relative_intensity.csv"
)

expected_ids = [
    "BLD041",
    "BLD007",
    "BLD019",
    "BLD033",
    "BLD050"
]

# Confirm the Python ranking file contains the
# expected top-five eligible buildings.
python_intensity = python_intensity.sort_values(
    "relative_intensity",
    ascending=False
)

python_top_five = python_intensity[
    python_intensity["eligible"] == True
].head(5)

python_ids = python_top_five["building_id"].tolist()
sql_ids = sql_intensity["building_id"].tolist()

record_result(
    "Peer-relative shortlist",
    python_ids == sql_ids == expected_ids,
    f"Python={python_ids}, SQL={sql_ids}"
)

compare_numeric(
    "Peer-relative intensity",
    python_top_five["relative_intensity"],
    sql_intensity["relative_intensity"],
    tolerance=0.00001
)


# --------------------------------------------------
# 7. FINAL RECONCILIATION SUMMARY
# --------------------------------------------------

results_df = pd.DataFrame(results)

output_path = PHASE5_DIR / "sql_python_reconciliation.csv"

results_df.to_csv(output_path, index=False)

passed = int((results_df["status"] == "PASS").sum())
failed = int((results_df["status"] == "FAIL").sum())

summary = {
    "total_checks": len(results_df),
    "passed": passed,
    "failed": failed,
    "overall_status": "PASS" if failed == 0 else "FAIL"
}

with open(
    PHASE5_DIR / "sql_python_reconciliation_summary.json",
    "w"
) as file:

    json.dump(summary, file, indent=4)


print("\n" + "=" * 70)
print("FINAL RECONCILIATION SUMMARY")
print("=" * 70)

print(f"Total checks : {len(results_df)}")
print(f"Passed       : {passed}")
print(f"Failed       : {failed}")
print(f"Overall      : {summary['overall_status']}")

print(f"\nReport saved: {output_path}")

if failed:
    raise SystemExit(
        "\nReconciliation failed. Investigate failed checks."
    )

print("\nALL SQL AND PYTHON RECONCILIATION CHECKS PASSED!")