"""
Cross-check the key numbers quoted in report.md against the analytical outputs.
Run from the repository root:  python reports/final_report/src/verify_report_numbers.py
Exits with status 1 if any check fails.
"""
from pathlib import Path
import json
import sys

import pandas as pd

REPO = Path(__file__).resolve().parents[3]
O = REPO / "outputs"
MD = (REPO / "reports" / "final_report" / "report.md").read_text(encoding="utf-8")

m = pd.read_csv(O / "phase3/monthly_consumption.csv")
t = pd.read_csv(O / "phase3/type_consumption.csv").set_index("building_type")
w = pd.read_csv(O / "phase3/weekday_weekend.csv").set_index("day_type")
h = pd.read_csv(O / "phase3/hourly_consumption.csv")
b = pd.read_csv(O / "phase3/building_consumption.csv")
r = pd.read_csv(O / "phase4/building_ranking.csv")
top = pd.read_csv(O / "phase4/top_five_buildings.csv")
c = json.loads((O / "phase2/cleaning_summary.json").read_text())
p1 = json.loads((O / "phase1/run_summary.json").read_text())

fails = []


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        fails.append(name)


def in_md(s):
    return s in MD


total = 34_533_570.90
check("24 monthly observations", len(m) == 24)
check("monthly totals sum to campus total", abs(m.total_kwh.sum() - total) < 0.01)
check("type totals sum to campus total", abs(t.total_kwh.sum() - total) < 0.01)
check("building totals sum to campus total", abs(b.total_kwh.sum() - total) < 0.01)
check("Phase 1 received / accepted", p1["received_rows"] == 888000 and p1["accepted_unique_readings"] == 876000)
v = c["validity_summary"]
check("valid / invalid readings", v["valid_readings"] == 861108 and v["invalid_or_excluded_readings"] == 14892)
check("valid rate 98.30%", round(100 * 861108 / 876000, 2) == 98.30)
check("Jan 2024 partial (30 days)", int(m.loc[m.month == "2024-01", "days_in_data"].iloc[0]) == 30)
mx, mn = m.loc[m.total_kwh.idxmax()], m.loc[m.total_kwh.idxmin()]
check("highest month Jul 2025", mx.month == "2025-07" and in_md(f"{mx.total_kwh:,.2f}"))
check("lowest month Feb 2025", mn.month == "2025-02" and in_md(f"{mn.total_kwh:,.2f}"))
for bt, n, kwh in [("Residence", 12, "11,279,587.16"), ("Academic", 20, "10,580,398.64"),
                   ("Recreation", 5, "5,051,371.00"), ("Administration", 8, "4,160,971.93"),
                   ("Library", 5, "3,461,242.17")]:
    check(f"type {bt}", t.loc[bt, "buildings"] == n and f"{t.loc[bt, 'total_kwh']:,.2f}" == kwh and in_md(kwh))
check("weekday figures", w.loc["Weekday", "valid_readings"] == 615752 and in_md("25,248,899.01")
      and round(w.loc["Weekday", "average_kwh"], 2) == 41.00)
check("weekend figures", w.loc["Weekend", "valid_readings"] == 245356 and in_md("9,284,671.89")
      and round(w.loc["Weekend", "average_kwh"], 2) == 37.84)
check("24 hours present", sorted(h.hour) == list(range(24)))
pk = h.loc[h.average_kwh.idxmax()]
check("hourly peak 17:00 = 50.02", int(pk.hour) == 17 and round(pk.average_kwh, 2) == 50.02)
expected = [("BLD041", 1.221153, 100.00), ("BLD007", 1.220846, 95.83), ("BLD019", 1.186233, 100.00),
            ("BLD033", 1.157536, 100.00), ("BLD050", 1.012018, 95.83)]
for (bid, ri, cov), (_, row) in zip(expected, top.iterrows()):
    check(f"top five {bid}", row.building_id == bid and round(row.relative_intensity, 6) == ri
          and round(row.coverage_pct, 2) == cov and in_md(f"{ri:.6f}"))
check("all 50 eligible, min coverage >= 90", r.eligible.all() and len(r) == 50 and r.coverage_pct.min() >= 90)
check("46 of 50 within +/-3%", r.relative_intensity.between(0.97, 1.03).sum() == 46)
check("Residence+Academic = 63.3%",
      round(100 * (t.loc["Residence", "total_kwh"] + t.loc["Academic", "total_kwh"]) / total, 1) == 63.3)

print(f"\n{len(fails)} failed" if fails else "\nAll checks passed")
sys.exit(1 if fails else 0)

