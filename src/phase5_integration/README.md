# Phase 5 – MySQL and SQL–Python reconciliation

Loads the cleaned readings into MySQL, recomputes the Phase 3 and 4 results in SQL, and checks they match Python. Full run order is in the main README.

| Script | Does |
|---|---|
| `integration_analysis.py` | 10 cross-checks on Phase 3/4 outputs (totals agree, shortlist size, ranking order) |
| `load_mysql_data.py` | Loads `building_reference` (50 rows) and `meter_readings` (876,000 rows) |
| `export_sql_results.py` | Runs the SQL analysis and saves results as `outputs/phase5/sql_*.csv` |
| `reconcile_sql_python.py` | Compares SQL and Python outputs, 20 checks |

Both MySQL scripts ask for the password when they run; it is never saved.

Result: 10/10 integration checks and 20/20 reconciliation checks pass. Counts and kWh totals match exactly; averages differ by at most 0.005 kWh (rounding).
