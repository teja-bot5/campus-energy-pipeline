# Report figures

The final report is `reports/Campus_Energy_Analytics_Final_Report.pdf`.

`src/make_figures.py` draws the report charts from the committed outputs in `outputs/phase2` to `outputs/phase4` and saves them in `figures/`. It does not change anything in `outputs/`.

```bash
python reports/final_report/src/make_figures.py
```

`src/verify_report_numbers.py`, `src/build_report.py` and `src/report.css` were used to build an earlier, longer draft of the report and are kept for reference.
