"""
Phase 5 - Integration and Validation (Member 5)

Purpose:
    Integrate Phase 3 and Phase 4 outputs.
    Verify building intensity, coverage, ranking and shortlist.
    Reconcile consumption totals across reports.

Run from repository root:
    python -m src.phase5_integration.integration_analysis
"""

import json
import pandas as pd

from pathlib import Path

from src.common.config import ROOT


# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

PHASE3 = ROOT / "outputs" / "phase3"
PHASE4 = ROOT / "outputs" / "phase4"
OUT = ROOT / "outputs" / "phase5"

OUT.mkdir(parents=True, exist_ok=True)

BUILDING_FILE = PHASE3 / "building_consumption.csv"
TYPE_FILE = PHASE3 / "type_consumption.csv"
MONTHLY_FILE = PHASE3 / "monthly_consumption.csv"

INTENSITY_FILE = PHASE4 / "energy_intensity.csv"
RANKING_FILE = PHASE4 / "building_ranking.csv"
TOP_FIVE_FILE = PHASE4 / "top_five_buildings.csv"
MEDIAN_FILE = PHASE4 / "type_medians.csv"
SUMMARY_FILE = PHASE4 / "ranking_summary.json"


# --------------------------------------------------
# 2. LOAD INPUT FILES
# --------------------------------------------------

print("\nPHASE 5: INTEGRATION AND VALIDATION")
print("=" * 55)

required_files = [
    BUILDING_FILE,
    TYPE_FILE,
    MONTHLY_FILE,
    INTENSITY_FILE,
    RANKING_FILE,
    TOP_FIVE_FILE,
    MEDIAN_FILE,
    SUMMARY_FILE,
]

for file in required_files:
    if not file.exists():
        raise FileNotFoundError(f"Required file not found: {file}")

building = pd.read_csv(BUILDING_FILE)
types = pd.read_csv(TYPE_FILE)
monthly = pd.read_csv(MONTHLY_FILE)

intensity = pd.read_csv(INTENSITY_FILE)
ranking = pd.read_csv(RANKING_FILE)
top_five = pd.read_csv(TOP_FIVE_FILE)
medians = pd.read_csv(MEDIAN_FILE)

with open(SUMMARY_FILE, "r", encoding="utf-8") as f:
    summary = json.load(f)

print("All Phase 3 and Phase 4 files loaded successfully.")


# --------------------------------------------------
# 3. VALIDATION FRAMEWORK
# --------------------------------------------------

checks = []


def add_check(name, condition, details):
    checks.append({
        "check": name,
        "status": "PASS" if condition else "FAIL",
        "details": details,
    })


# --------------------------------------------------
# 4. BUILDING COUNT VALIDATION
# --------------------------------------------------

add_check(
    "Building count",
    len(building) == summary["buildings_total"],
    f"Phase 3 buildings: {len(building)}, "
    f"Phase 4 expected: {summary['buildings_total']}"
)

add_check(
    "Unique building IDs",
    building["building_id"].is_unique,
    "Each building must appear exactly once."
)


# --------------------------------------------------
# 5. COVERAGE VALIDATION
# --------------------------------------------------

minimum_coverage = summary["min_coverage_pct"]

expected_eligible = (
    intensity["coverage_pct"] >= minimum_coverage
)

actual_eligible = intensity["eligible"].astype(str).str.lower().eq("true")

coverage_match = expected_eligible.equals(actual_eligible)

add_check(
    "Coverage eligibility",
    coverage_match,
    f"Minimum coverage: {minimum_coverage}%"
)


# --------------------------------------------------
# 6. INTENSITY VALIDATION
# --------------------------------------------------

calculated_intensity = (
    intensity["total_kwh"]
    / (
        intensity["valid_hours"]
        * intensity["floor_area_sqm"]
    )
)

calculated_intensity = calculated_intensity.where(
    intensity["valid_hours"] > 0
)

intensity_match = (
    calculated_intensity - intensity["intensity"]
).abs().fillna(0).le(1e-10).all()

add_check(
    "Energy intensity calculation",
    intensity_match,
    "Intensity = total kWh / (valid hours x floor area)"
)


# --------------------------------------------------
# 7. PEER-RELATIVE INTENSITY VALIDATION
# --------------------------------------------------

if not ranking.empty:

    calculated_relative = (
        ranking["intensity"] / ranking["type_median"]
    )

    relative_match = (
        calculated_relative - ranking["relative_intensity"]
    ).abs().le(1e-10).all()

    descending_order = (
        ranking["relative_intensity"].is_monotonic_decreasing
    )

else:
    relative_match = False
    descending_order = False

add_check(
    "Peer-relative intensity",
    relative_match,
    "Relative intensity = building intensity / type median"
)

add_check(
    "Ranking order",
    descending_order,
    "Buildings must be ranked from highest to lowest relative intensity."
)


# --------------------------------------------------
# 8. SHORTLIST VALIDATION
# --------------------------------------------------

expected_shortlist = summary["shortlist"]

actual_shortlist = top_five["building_id"].tolist()

shortlist_match = expected_shortlist == actual_shortlist

add_check(
    "Top-five shortlist",
    shortlist_match,
    f"Expected: {expected_shortlist}; Actual: {actual_shortlist}"
)

add_check(
    "Shortlist size",
    len(top_five) <= 5,
    f"Number of shortlisted buildings: {len(top_five)}"
)


# --------------------------------------------------
# 9. CONSUMPTION RECONCILIATION
# --------------------------------------------------

building_kwh = building["total_kwh"].sum()
type_kwh = types["total_kwh"].sum()
monthly_kwh = monthly["total_kwh"].sum()

building_valid = building["valid_readings"].sum()
type_valid = types["valid_readings"].sum()
monthly_valid = monthly["valid_readings"].sum()

tolerance = 0.01

kwh_match = (
    abs(building_kwh - type_kwh) <= tolerance
    and abs(building_kwh - monthly_kwh) <= tolerance
)

valid_match = (
    building_valid == type_valid == monthly_valid
)

add_check(
    "Total energy reconciliation",
    kwh_match,
    f"Building: {building_kwh:.2f} kWh | "
    f"Type: {type_kwh:.2f} kWh | "
    f"Monthly: {monthly_kwh:.2f} kWh"
)

add_check(
    "Valid reading reconciliation",
    valid_match,
    f"Building: {building_valid} | "
    f"Type: {type_valid} | "
    f"Monthly: {monthly_valid}"
)


# --------------------------------------------------
# 10. CREATE INTEGRATED BUILDING ANALYSIS
# --------------------------------------------------

integrated = building.merge(
    intensity[
        [
            "building_id",
            "valid_hours",
            "expected_hours",
            "coverage_pct",
            "eligible",
            "intensity",
        ]
    ],
    on="building_id",
    how="left",
    validate="one_to_one",
)

ranking_columns = [
    "building_id",
    "type_median",
    "relative_intensity",
    "rank",
]

integrated = integrated.merge(
    ranking[ranking_columns],
    on="building_id",
    how="left",
    validate="one_to_one",
)

integrated["shortlisted"] = integrated["building_id"].isin(
    expected_shortlist
)

integrated.to_csv(
    OUT / "integrated_building_analysis.csv",
    index=False
)


# --------------------------------------------------
# 11. CREATE VALIDATION REPORT
# --------------------------------------------------

validation_df = pd.DataFrame(checks)

validation_df.to_csv(
    OUT / "integration_validation.csv",
    index=False
)

failed_checks = validation_df[
    validation_df["status"] == "FAIL"
]

report = {
    "phase": "Phase 5 - Integration and Validation",
    "quarter": summary["period"],
    "total_buildings": len(building),
    "eligible_buildings": int(actual_eligible.sum()),
    "shortlisted_buildings": actual_shortlist,
    "total_valid_readings": int(building_valid),
    "total_energy_kwh": round(float(building_kwh), 2),
    "checks_passed": int(
        (validation_df["status"] == "PASS").sum()
    ),
    "checks_failed": int(len(failed_checks)),
    "overall_status": (
        "PASS" if len(failed_checks) == 0 else "FAIL"
    ),
}

with open(
    OUT / "integration_summary.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(report, f, indent=4)


# --------------------------------------------------
# 12. DISPLAY RESULTS
# --------------------------------------------------

print("\nVALIDATION RESULTS")
print("=" * 55)

print(validation_df.to_string(index=False))

print("\nINTEGRATION SUMMARY")
print("=" * 55)

print(json.dumps(report, indent=4))

print("\nIntegrated building analysis saved:")
print(OUT / "integrated_building_analysis.csv")

print("\nValidation report saved:")
print(OUT / "integration_validation.csv")

print("\nPhase 5 integration completed.")