# Final Report — Campus Energy Use and Conservation Planning

Redesigned final analytics report for project UC01. Everything here is generated from the committed analytical outputs in `outputs/phase1–4`. Nothing in `data/`, `outputs/` or the Phase 1–4 source code is modified.

## Folder contents

```
reports/final_report/
├── Campus_Energy_Analytics_Report.pdf   final report (A4, 23 pages)
├── report.md                            editable source of the report (Markdown + a little HTML)
├── report.html                          HTML version produced by the build (preview in a browser)
├── figures/                             9 charts, 300 dpi PNG
│   ├── fig01_data_quality.png
│   ├── fig02_monthly_consumption.png
│   ├── fig03_building_type.png
│   ├── fig04_top10_buildings.png
│   ├── fig05_buildings_by_area.png
│   ├── fig06_hourly_profile.png
│   ├── fig07_weekday_weekend.png
│   ├── fig08_relative_intensity_all.png
│   └── fig09_top5_relative_intensity.png
└── src/
    ├── make_figures.py           builds every figure from outputs/phase2–4
    ├── build_report.py           report.md → HTML → PDF (cover, TOC with page numbers, header/footer)
    ├── report.css                print stylesheet
    └── verify_report_numbers.py  cross-checks the key numbers in report.md against the CSV/JSON outputs
```

## Report structure

Cover · Contents and list of figures · 1 Executive Summary · 2 Background and Problem Statement · 3 Objectives and Scope · 4 Dataset Overview · 5 Technology Stack and Methodology · 6 Data Quality Assessment · 7 Data Cleaning and Preparation · 8 Energy Consumption Analysis (overview of the four measures) · 9 Monthly · 10 Building and Building Type · 11 Hourly · 12 Weekday and Weekend · 13 Energy Intensity Methodology · 14 Q4 2025 Peer-Relative Analysis · 15 Top Five Buildings · 16 Key Findings · 17 Recommendations · 18 SQL and Python Integration · 19 Validation and Reconciliation · 20 Limitations · 21 Conclusion.

Each analytical section follows the same order: objective → method → figure → result → interpretation → practical significance. Key Findings labels each finding as *Measured*, *Derived* or *Hypothesis*.

## Regenerate

Run from the repository root:

```bash
pip install pandas matplotlib markdown pypdf playwright
python -m playwright install chromium

python reports/final_report/src/make_figures.py          # 1. charts
python reports/final_report/src/verify_report_numbers.py # 2. number checks (should print "All checks passed")
python reports/final_report/src/build_report.py          # 3. PDF + HTML
```

- To edit the text, change `report.md` and re-run step 3. Section headings must keep the `# N. Title` form so the contents page can find them. Add `{.flow}` after a heading to let it share a page with the previous section; without it, the section starts on a new page.
- The charts use the Inter font if it is installed and fall back to Segoe UI or Arial.
- If you re-run Phases 3–4 and the numbers change, re-run all three steps. `verify_report_numbers.py` will flag any number in the report that no longer matches.

## Data sources

| Figure / table | Source file |
|---|---|
| Data quality (Fig. 1, Section 6) | `outputs/phase2/cleaning_summary.json`, `status_vs_energy.csv`, `quality_flag_summary.csv`; `outputs/phase3/hourly_consumption.csv` |
| Duplicate handling (Section 7) | `outputs/phase1/run_summary.json` |
| Monthly (Fig. 2) | `outputs/phase3/monthly_consumption.csv` |
| Building type (Fig. 3) | `outputs/phase3/type_consumption.csv` |
| Buildings (Fig. 4–5) | `outputs/phase3/building_consumption.csv` |
| Hourly (Fig. 6) | `outputs/phase3/hourly_consumption.csv` |
| Weekday/weekend (Fig. 7) | `outputs/phase3/weekday_weekend.csv` |
| Peer-relative intensity (Fig. 8–9, Section 15) | `outputs/phase4/building_ranking.csv`, `top_five_buildings.csv` |
| Phase 5 integration and reconciliation (Section 19) | Phase 5 run results (10/10 and 20/20 passed); `outputs/phase5/` was empty in this checkout, so these values come from the project brief and the previous report |
