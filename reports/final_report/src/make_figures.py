"""
Campus Energy Use and Conservation Planning - report figures.

Reads ONLY the committed analytical outputs (Phase 2-4 CSV/JSON) and writes
high-resolution PNGs to reports/final_report/figures/. Nothing in outputs/ or
data/ is modified.

Run from the repository root:
    python reports/final_report/src/make_figures.py
"""
from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.ticker import FuncFormatter, MultipleLocator
import pandas as pd

# --------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------
REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "outputs"
FIG = REPO / "reports" / "final_report" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

P2, P3, P4 = OUT / "phase2", OUT / "phase3", OUT / "phase4"

# --------------------------------------------------------------------------
# Visual system (one blue for data, one orange for highlights, greys for context)
# --------------------------------------------------------------------------
INK = "#14212e"        # titles, primary text
INK2 = "#5b6773"       # secondary text, axis labels
GRID = "#e4e7eb"
AXIS = "#b9c0c8"
BLUE = "#2370cd"       # primary data series
BLUE_LIGHT = "#9dc8f7"
ORANGE = "#e8622a"     # highlight / flagged items
GREY = "#a9b1ba"       # context data
GREY_LIGHT = "#d5dae0"

for f in ["Inter", "Segoe UI", "Helvetica Neue", "Arial", "DejaVu Sans"]:
    if any(f == x.name for x in font_manager.fontManager.ttflist):
        FONT = f
        break
else:
    FONT = "DejaVu Sans"

plt.rcParams.update({
    "font.family": FONT,
    "font.size": 9.5,
    "text.color": INK,
    "axes.labelcolor": INK2,
    "axes.edgecolor": AXIS,
    "axes.linewidth": 0.8,
    "axes.titlesize": 10.5,
    "axes.titleweight": "semibold",
    "axes.titlecolor": INK,
    "axes.titlelocation": "left",
    "axes.titlepad": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": GRID,
    "grid.linewidth": 0.7,
    "xtick.color": INK2,
    "ytick.color": INK2,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "xtick.major.size": 0,
    "ytick.major.size": 0,
    "legend.frameon": False,
    "legend.fontsize": 8.5,
    "figure.dpi": 100,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.12,
    "savefig.facecolor": "white",
})

SOURCE = "Source: project analytical outputs ({}). Valid readings only (is_valid_reading = True)."


_FLOAT = []  # header/footer texts, re-aligned to the plot's left edge at save time


def header(fig, title, subtitle, y=1.0, gap=0.0):
    """Figure-level title + subtitle. gap = extra space between subtitle and the plots."""
    _FLOAT.append(fig.text(0.0, y + 0.085 + gap, title, fontsize=12.5, fontweight="semibold", color=INK,
                           ha="left", va="bottom"))
    _FLOAT.append(fig.text(0.0, y + 0.04 + gap, subtitle, fontsize=9, color=INK2, ha="left", va="bottom"))


def footer(fig, text, y=-0.04):
    _FLOAT.append(fig.text(0.0, y, text, fontsize=7.5, color="#8a949e", ha="left", va="top"))


def save(fig, name):
    # Align title/subtitle/footer with the left-most drawn element (tick labels etc.)
    for t in _FLOAT:
        t.set_visible(False)
    fig.canvas.draw()
    x0 = fig.get_tightbbox(fig.canvas.get_renderer()).x0 / fig.get_figwidth()
    for t in _FLOAT:
        t.set_x(x0)
        t.set_visible(True)
    _FLOAT.clear()
    fig.savefig(FIG / name)
    plt.close(fig)
    print("wrote", FIG / name)


thousands = FuncFormatter(lambda v, _: f"{v:,.0f}")

# --------------------------------------------------------------------------
# Load data
# --------------------------------------------------------------------------
monthly = pd.read_csv(P3 / "monthly_consumption.csv")
hourly = pd.read_csv(P3 / "hourly_consumption.csv")
types = pd.read_csv(P3 / "type_consumption.csv")
week = pd.read_csv(P3 / "weekday_weekend.csv")
bld = pd.read_csv(P3 / "building_consumption.csv")
rank = pd.read_csv(P4 / "building_ranking.csv")
top5 = pd.read_csv(P4 / "top_five_buildings.csv")
status = pd.read_csv(P2 / "status_vs_energy.csv")
clean = json.loads((P2 / "cleaning_summary.json").read_text())

# ==========================================================================
# Figure 1 - Data quality: what was excluded, and where it sits in the day
# ==========================================================================
v = clean["validity_summary"]
valid, invalid = v["valid_readings"], v["invalid_or_excluded_readings"]
total = valid + invalid

excl = status[status["invalid_or_excluded_count"] > 0].copy()
label_map = {
    ("ESTIMATED", "positive"): "Meter status ESTIMATED",
    ("MISSING", "missing_or_null_marker"): "Meter status MISSING, no energy value",
    ("OK", "missing_or_null_marker"): "Status OK but energy value missing",
    ("OK", "negative"): "Status OK but negative energy value",
}
excl["label"] = [label_map[(a, b)] for a, b in zip(excl.meter_status, excl.energy_quality_bucket)]
excl = excl.sort_values("invalid_or_excluded_count")
assert excl["invalid_or_excluded_count"].sum() == invalid  # categories are mutually exclusive

fig = plt.figure(figsize=(7.6, 4.6))
gs = fig.add_gridspec(2, 2, width_ratios=[1, 1.55], height_ratios=[1, 1.05], hspace=0.75, wspace=0.12)

# (a) valid share as a single proportion bar
ax = fig.add_subplot(gs[0, :])
ax.barh([0], [valid], color=BLUE, height=0.5)
ax.barh([0], [invalid], left=[valid], color=ORANGE, height=0.5)
ax.set_xlim(0, total)
ax.set_ylim(-0.6, 0.9)
ax.set_yticks([])
ax.grid(False)
ax.spines["left"].set_visible(False)
ax.xaxis.set_major_formatter(thousands)
ax.set_xticks([0, 200_000, 400_000, 600_000, total])
ax.set_xlabel("Accepted unique readings")
ax.text(valid / 2, 0, f"Valid  {valid:,}  ({valid / total:.2%})", color="white", ha="center", va="center",
        fontsize=10, fontweight="semibold")
ax.annotate(f"Invalid or excluded  {invalid:,}  ({invalid / total:.2%})", xy=(valid + invalid / 2, 0.26),
            xytext=(total * 0.985, 0.72), ha="right", va="center", fontsize=8.5, color=INK,
            arrowprops=dict(arrowstyle="-", color=INK2, lw=0.7))
ax.set_title("a   Validity of the 876,000 accepted readings", pad=4)

# (b) exclusion reasons (mutually exclusive)
ax = fig.add_subplot(gs[1, 0])
ax.barh(excl["label"], excl["invalid_or_excluded_count"], color=ORANGE, height=0.6)
for y, val in enumerate(excl["invalid_or_excluded_count"]):
    ax.text(val + 150, y, f"{val:,}", va="center", fontsize=8.5, color=INK)
ax.set_xlim(0, 11_000)
ax.xaxis.set_major_formatter(thousands)
ax.grid(axis="y", visible=False)
ax.set_xlabel("Readings")
ax.set_title("b   Why readings were excluded\n     (mutually exclusive, sum = 14,892)", pad=6, fontsize=9.5)
ax.tick_params(axis="y", labelsize=8)

# (c) valid-reading rate by hour
ax = fig.add_subplot(gs[1, 1])
colors = [ORANGE if r < 95 else BLUE for r in hourly.valid_reading_rate_pct]
ax.bar(hourly.hour, hourly.valid_reading_rate_pct, color=colors, width=0.7)
ax.set_ylim(0, 100)
ax.set_xlim(-0.7, 23.7)
ax.set_xticks(range(0, 24, 3))
ax.set_xticklabels([f"{h:02d}:00" for h in range(0, 24, 3)])
ax.yaxis.set_major_locator(MultipleLocator(25))
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}%"))
ax.grid(axis="x", visible=False)
ax.set_xlabel("Hour of day")
ax.set_title("c   Valid-reading rate by hour of day\n     (orange = 88%; all other hours 99.2–100%)", pad=6, fontsize=9.5)
for h in hourly.loc[hourly.valid_reading_rate_pct < 95, "hour"]:
    ax.text(h, 84, "88%", ha="center", va="top", fontsize=6.8, color="white", fontweight="semibold",
            rotation=90)
ax.yaxis.tick_right()
ax.yaxis.set_label_position("right")

header(fig, "98.30% of accepted readings are valid for energy analysis",
       "Exclusions are dominated by estimated readings and concentrate in three hours of the day (07:00, 15:00, 23:00)",
       y=0.93)
footer(fig, SOURCE.format("phase2/cleaning_summary.json, status_vs_energy.csv; phase3/hourly_consumption.csv"),
       y=0.0)
save(fig, "fig01_data_quality.png")

# ==========================================================================
# Figure 2 - Monthly consumption, all 24 months
# ==========================================================================
m = monthly.copy()
m["date"] = pd.to_datetime(m["month"] + "-01")
m["mkwh"] = m["total_kwh"] / 1_000  # thousand kWh
x = range(len(m))

fig, ax = plt.subplots(figsize=(7.6, 3.7))
ax.axvspan(11.5, 23.5, color="#f4f6f8", zorder=0, lw=0)
ax.plot(x, m["mkwh"], color=BLUE, lw=2, zorder=3)
ax.scatter(list(x)[1:], m["mkwh"].iloc[1:], s=22, color=BLUE, zorder=4, edgecolor="white", linewidth=0.8)
# partial January 2024: hollow marker
ax.scatter([0], [m["mkwh"].iloc[0]], s=26, facecolor="white", edgecolor=BLUE, linewidth=1.4, zorder=5)
ax.annotate("Jan 2024 is partial\n(data starts 2 Jan)", xy=(0, m["mkwh"].iloc[0]), xytext=(0.6, 1190),
            fontsize=7.8, color=INK2, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6))

i_max = m["total_kwh"].idxmax()
i_min = m["total_kwh"].idxmin()
i_jul24 = m.index[m["month"] == "2024-07"][0]
for i, txt, dy, col in [
    (i_max, f"Highest: Jul 2025\n{m.total_kwh[i_max]:,.2f} kWh", 55, ORANGE),
    (i_min, f"Lowest: Feb 2025\n{m.total_kwh[i_min]:,.2f} kWh\n(28-day month)", None, ORANGE),
    (i_jul24, f"Jul 2024\n{m.total_kwh[i_jul24]:,.2f} kWh", 55, INK2),
]:
    ax.scatter([i], [m.mkwh[i]], s=40, color=col, zorder=6, edgecolor="white", linewidth=1)
    if dy is None:
        ax.annotate(txt, xy=(i, m.mkwh[i]), xytext=(i - 1.2, 1175), ha="right", va="center", fontsize=7.8,
                    color=INK, arrowprops=dict(arrowstyle="-", color=AXIS, lw=0.6))
        continue
    ax.annotate(txt, xy=(i, m.mkwh[i]), xytext=(i, m.mkwh[i] + dy), ha="center",
                va="bottom" if dy > 0 else "top", fontsize=7.8, color=INK if col == ORANGE else INK2,
                arrowprops=dict(arrowstyle="-", color=AXIS, lw=0.6))

ax.set_xticks(list(x))
ax.set_xticklabels([d.strftime("%b") if d.month not in (1,) else d.strftime("%b\n%Y") for d in m["date"]],
                   fontsize=7.8)
ax.set_xlim(-0.6, 23.6)
ax.set_ylim(1100, 1760)
ax.yaxis.set_major_formatter(thousands)
ax.set_ylabel("Valid energy (thousand kWh)")
ax.grid(axis="x", visible=False)
ax.text(5.5, 1735, "2024", ha="center", fontsize=8.5, color=INK2, fontweight="semibold")
ax.text(17.5, 1735, "2025", ha="center", fontsize=8.5, color=INK2, fontweight="semibold")
header(fig, "Consumption follows the same mid-year rise in both years",
       "Total valid energy per calendar month, January 2024 – December 2025 (24 observations). Y-axis starts at 1,100.",
       y=0.9)
footer(fig, SOURCE.format("phase3/monthly_consumption.csv") + " Totals are not adjusted for month length.")
save(fig, "fig02_monthly_consumption.png")

# ==========================================================================
# Figure 3 - Building type: total energy vs intensity (two separate scales)
# ==========================================================================
t = types.sort_values("total_kwh", ascending=True).reset_index(drop=True)
fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.3), sharey=True, gridspec_kw={"wspace": 0.12})
ax = axes[0]
ax.barh(t.building_type, t.total_kwh / 1e6, color=BLUE, height=0.62)
for y, (val, n) in enumerate(zip(t.total_kwh / 1e6, t.buildings)):
    ax.text(val + 0.18, y, f"{val:.2f}M", va="center", fontsize=8.5, color=INK, fontweight="semibold")
ax.set_yticks(range(len(t)))
ax.set_yticklabels([f"{bt}  ({n} bldgs)" for bt, n in zip(t.building_type, t.buildings)])
ax.set_xlim(0, 13.8)
ax.set_xlabel("Total valid energy (million kWh)")
ax.grid(axis="y", visible=False)
ax.set_title("a   How much each type used in total", fontsize=9.5)

ax = axes[1]
ax.barh(t.building_type, t.intensity_kwh_per_sqm_hr * 1000, color=GREY, height=0.62)
for y, val in enumerate(t.intensity_kwh_per_sqm_hr * 1000):
    ax.text(val + 0.12, y, f"{val:.2f}", va="center", fontsize=8.5, color=INK)
ax.set_xlim(0, 9.4)
ax.set_xlabel("Energy intensity (Wh per m² per valid hour)")
ax.grid(axis="y", visible=False)
ax.set_title("b   How intensively each type used energy", fontsize=9.5)
ax.tick_params(axis="y", length=0)

header(fig, "Large totals reflect building count and size, not efficiency",
       "Academic buildings rank second on total energy but have the second-lowest intensity of the five types",
       y=0.92, gap=0.06)
footer(fig, SOURCE.format("phase3/type_consumption.csv")
       + " Intensity = total kWh / Σ(floor area × valid hour), full period.")
save(fig, "fig03_building_type.png")

# ==========================================================================
# Figure 4 - Top 10 buildings by total energy (ranking)
# ==========================================================================
b10 = bld.sort_values("total_kwh", ascending=False).head(10).iloc[::-1].reset_index(drop=True)
fig, ax = plt.subplots(figsize=(7.6, 3.6))
ax.barh(range(10), b10.total_kwh / 1e6, color=BLUE, height=0.62)
for y, (val, area) in enumerate(zip(b10.total_kwh / 1e6, b10.floor_area_sqm)):
    ax.text(val + 0.015, y, f"{val:.2f}M kWh", va="center", fontsize=8.3, color=INK)
    ax.text(1.97, y, f"{area:,.0f} m²", va="center", ha="right", fontsize=8.3, color=INK2)
ax.text(1.97, 9.75, "Floor area", ha="right", va="bottom", fontsize=8, color=INK2, fontweight="semibold")
ax.set_yticks(range(10))
ax.set_yticklabels([f"{i}  ·  {bt}" for i, bt in zip(b10.building_id, b10.building_type)])
ax.set_xlim(0, 1.98)
ax.set_xticks([0, 0.4, 0.8, 1.2, 1.6])
ax.set_ylim(-0.6, 10.1)
ax.set_xlabel("Total valid energy (million kWh), Jan 2024 – Dec 2025")
ax.grid(axis="y", visible=False)
header(fig, "The ten largest consumers are all Residence or Recreation buildings",
       "Top 10 of 50 buildings by total valid energy. Each is also among the larger buildings in its type.",
       y=0.9)
footer(fig, SOURCE.format("phase3/building_consumption.csv"))
save(fig, "fig04_top10_buildings.png")

# ==========================================================================
# Figure 5 - Every building: floor area vs total energy, faceted by type
# ==========================================================================
order = ["Residence", "Academic", "Recreation", "Administration", "Library"]
flag = set(top5.building_id)
fig, axes = plt.subplots(1, 5, figsize=(7.6, 2.9), sharey=True, gridspec_kw={"wspace": 0.08})
for ax, bt in zip(axes, order):
    d = bld[bld.building_type == bt]
    med_int = d.intensity_kwh_per_sqm_hr.median()
    hrs = d.valid_readings.median()
    xs = pd.Series([0, 12_000])
    ax.plot(xs / 1000, med_int * xs * hrs / 1e6, color=GREY, lw=1, ls="--", zorder=1)
    normal = d[~d.building_id.isin(flag)]
    hot = d[d.building_id.isin(flag)]
    ax.scatter(normal.floor_area_sqm / 1000, normal.total_kwh / 1e6, s=26, color=BLUE, edgecolor="white",
               linewidth=0.8, zorder=3)
    ax.scatter(hot.floor_area_sqm / 1000, hot.total_kwh / 1e6, s=40, color=ORANGE, edgecolor="white",
               linewidth=0.9, zorder=4)
    for _, r in hot.iterrows():
        off, ha = ((6, 8), "left") if r.building_id == "BLD007" else ((-5, 6), "right")
        if r.building_id == "BLD019":
            off = (-5, -12)
        ax.annotate(r.building_id, (r.floor_area_sqm / 1000, r.total_kwh / 1e6), xytext=off,
                    textcoords="offset points", fontsize=7.3, color=INK, ha=ha, fontweight="semibold")
    ax.set_title(f"{bt} ({len(d)})", fontsize=8.8, pad=5)
    ax.set_xlim(0, 12.5)
    ax.set_xticks([0, 4, 8, 12])
    ax.set_ylim(0, 1.6)
    ax.tick_params(labelsize=7.8)
axes[0].set_ylabel("Total valid energy (million kWh)")
fig.text(0.5, -0.03, "Floor area (thousand m²)", ha="center", fontsize=8.5, color=INK2)
header(fig, "Within each type, consumption tracks floor area; four buildings sit clearly above",
       "Each dot is one building (full period). Dashed line: type-median intensity × floor area × median valid hours.",
       y=0.9, gap=0.06)
footer(fig, SOURCE.format("phase3/building_consumption.csv")
       + " Orange = Q4 2025 peer-relative shortlist.", y=-0.1)
save(fig, "fig05_buildings_by_area.png")

# ==========================================================================
# Figure 6 - Hourly profile
# ==========================================================================
h = hourly
fig, ax = plt.subplots(figsize=(7.6, 3.4))
ax.plot(h.hour, h.average_kwh, color=BLUE, lw=2, zorder=3)
ax.scatter(h.hour, h.average_kwh, s=20, color=BLUE, edgecolor="white", linewidth=0.8, zorder=4)
pk = h.loc[h.average_kwh.idxmax()]
ax.scatter([pk.hour], [pk.average_kwh], s=55, color=ORANGE, edgecolor="white", linewidth=1, zorder=5)
ax.annotate(f"17:00 · {pk.average_kwh:.2f} kWh\nhighest hourly average", xy=(pk.hour, pk.average_kwh),
            xytext=(pk.hour - 3.2, pk.average_kwh + 1.6), fontsize=8.3, color=INK, ha="right", va="center",
            arrowprops=dict(arrowstyle="-", color=AXIS, lw=0.7))
lo = h.loc[h.average_kwh.idxmin()]
ax.annotate(f"Lowest: {int(lo.hour):02d}:00 · {lo.average_kwh:.2f} kWh", xy=(lo.hour, lo.average_kwh),
            xytext=(lo.hour + 1.0, lo.average_kwh - 2.2), fontsize=8, color=INK2, va="center",
            arrowprops=dict(arrowstyle="-", color=AXIS, lw=0.6))
ax.set_xticks(range(24))
ax.set_xticklabels([f"{i:02d}" for i in range(24)], fontsize=7.8)
ax.set_xlim(-0.5, 23.5)
ax.set_ylim(28, 54)
ax.set_xlabel("Hour of day (00 = 00:00–00:59)")
ax.set_ylabel("Average kWh per valid reading")
ax.grid(axis="x", visible=False)
header(fig, "Average energy per reading rises from 08:00 and spikes at 17:00",
       "Average kWh per valid hourly reading, all buildings and days pooled (24 hours). Y-axis starts at 28.",
       y=0.9)
footer(fig, SOURCE.format("phase3/hourly_consumption.csv")
       + " A pooled per-reading average, not a campus demand (kW) profile.")
save(fig, "fig06_hourly_profile.png")

# ==========================================================================
# Figure 7 - Weekday vs weekend: three measures, three axes
# ==========================================================================
fig, axes = plt.subplots(1, 3, figsize=(7.6, 2.9), gridspec_kw={"wspace": 0.42})
specs = [
    ("valid_readings", 1e3, "Valid readings (thousand)", "a   Valid readings", "{:,.0f}k", 750),
    ("total_kwh", 1e6, "Total valid energy (million kWh)", "b   Total energy", "{:.2f}M", 30),
    ("average_kwh", 1, "kWh per valid reading", "c   Average per reading", "{:.2f}", 48),
]
for ax, (col, div, ylab, title, fmt, ymax) in zip(axes, specs):
    vals = week[col] / div
    ax.bar(week.day_type, vals, color=[BLUE, BLUE_LIGHT], width=0.55)
    for i, val in enumerate(vals):
        ax.text(i, val + ymax * 0.02, fmt.format(val), ha="center", va="bottom", fontsize=8.5,
                fontweight="semibold", color=INK)
    ax.set_ylim(0, ymax)
    ax.set_ylabel(ylab, fontsize=8)
    ax.set_title(title, fontsize=9.3)
    ax.grid(axis="x", visible=False)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
header(fig, "Weekdays carry more energy in total and per reading",
       "Totals mainly reflect that weekdays supply 71.5% of valid readings; the per-reading average is the like-for-like comparison",
       y=0.9, gap=0.07)
footer(fig, SOURCE.format("phase3/weekday_weekend.csv") + " Each panel has its own scale; all start at zero.",
       y=-0.06)
save(fig, "fig07_weekday_weekend.png")

# ==========================================================================
# Figure 8 - Q4 2025 top five (relative intensity vs peer median)
# ==========================================================================
t5 = top5.sort_values("relative_intensity").reset_index(drop=True)
fig, ax = plt.subplots(figsize=(7.6, 3.2))
ax.barh(range(5), t5.relative_intensity - 1, left=1, color=ORANGE, height=0.55)
ax.axvline(1, color=INK, lw=1.1, zorder=5)
ax.text(1.004, 4.62, "Peer median = 1.00", ha="left", va="bottom", fontsize=8, color=INK, fontweight="semibold")
for y, r in t5.iterrows():
    pct = (r.relative_intensity - 1) * 100
    ax.text(r.relative_intensity + 0.004, y, f"{r.relative_intensity:.3f}  (+{pct:.1f}%)",
            va="center", fontsize=8.5, color=INK, fontweight="semibold")
    ax.text(1.318, y, f"{r.coverage_pct:.2f}%", va="center", ha="right", fontsize=8.3, color=INK2)
ax.text(1.318, 4.62, "Coverage", ha="right", va="bottom", fontsize=8, color=INK2, fontweight="semibold")
ax.set_yticks(range(5))
ax.set_yticklabels([f"#{int(r["rank"])}  {r.building_id}  ·  {r.building_type}" for _, r in t5.iterrows()])
ax.set_xlim(0.98, 1.32)
ax.set_xticks([1.0, 1.05, 1.10, 1.15, 1.20, 1.25])
ax.set_ylim(-0.6, 5.0)
ax.set_xlabel("Relative intensity  (building intensity ÷ same-type median intensity)")
ax.grid(axis="y", visible=False)
header(fig, "Four buildings run 16–22% above their peer median; the fifth is near it",
       "Q4 2025 (1 Oct – 31 Dec) screening shortlist. Bars measure distance from the same-type median.",
       y=0.9)
footer(fig, "Source: phase4/top_five_buildings.csv. Coverage = valid hours ÷ 2,208 expected hours. "
            "A screening signal for investigation, not evidence of waste.")
save(fig, "fig09_top5_relative_intensity.png")

# ==========================================================================
# Figure 9 - All 50 buildings, Q4 2025 relative intensity by type
# ==========================================================================
fig, ax = plt.subplots(figsize=(7.6, 3.0))
ypos = {bt: i for i, bt in enumerate(order[::-1])}
for bt in order:
    d = rank[rank.building_type == bt]
    normal = d[~d.building_id.isin(flag)]
    hot = d[d.building_id.isin(flag)]
    ax.scatter(normal.relative_intensity, [ypos[bt]] * len(normal), s=34, color=BLUE, alpha=0.55,
               edgecolor="white", linewidth=0.6, zorder=3)
    ax.scatter(hot.relative_intensity, [ypos[bt]] * len(hot), s=50, color=ORANGE, edgecolor="white",
               linewidth=0.9, zorder=4)
    for _, r in hot.iterrows():
        ax.annotate(r.building_id, (r.relative_intensity, ypos[bt]), xytext=(0, 7), textcoords="offset points",
                    ha="center", fontsize=7.5, fontweight="semibold", color=INK)
ax.axvline(1, color=INK, lw=1, zorder=2)
ax.axvspan(0.97, 1.03, color="#eef1f4", zorder=0, lw=0)
ax.text(1.033, 4.55, "Shaded band = within ±3% of median (46 of 50 buildings)", ha="left", fontsize=7.8, color=INK2)
ax.set_yticks(list(ypos.values()))
ax.set_yticklabels([f"{bt} ({(rank.building_type == bt).sum()})" for bt in ypos])
ax.set_ylim(-0.6, 4.9)
ax.set_xlim(0.95, 1.25)
ax.set_xlabel("Q4 2025 relative intensity (1.00 = same-type median)")
ax.grid(axis="y", visible=False)
header(fig, "Most buildings cluster tightly around their peer median",
       "Q4 2025 relative intensity for all 50 eligible buildings; orange = shortlisted top five.",
       y=0.9)
footer(fig, "Source: phase4/building_ranking.csv. All 50 buildings met the ≥90% coverage rule (minimum 94.11%).",
       y=-0.06)
save(fig, "fig08_relative_intensity_all.png")

print("font used:", FONT)

