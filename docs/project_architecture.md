# Campus Energy Use and Conservation Planning
## Project Architecture & Technical Overview

> **Project:** Campus Energy Use and Conservation Planning  
> **Architecture:** Phase-Based Data Analytics Pipeline  
> **Primary Technologies:** Python, Pandas, NumPy, Matplotlib, MySQL  
> **Analysis Period:** January 2024 – December 2025  
> **Latest Complete Quarter:** 2025 Q4

---

## 1. Project Overview

The Campus Energy Use and Conservation Planning project is a data analytics solution designed to analyze electricity consumption patterns across campus buildings.

The project processes raw energy meter readings, performs data quality checks, analyzes consumption patterns, calculates building-level energy intensity, and identifies buildings that may require further energy-efficiency investigation.

The solution follows a structured five-phase pipeline, combining Python-based analytics with MySQL-based data analysis and validation.

### Primary Objectives

- Inspect and reconcile raw energy meter readings.
- Improve data reliability through systematic cleaning.
- Analyze monthly, hourly, building-wise, and building-type energy consumption.
- Calculate energy intensity using floor area and valid reading hours.
- Identify buildings with relatively high energy intensity compared with their building-type peers.
- Integrate Python and MySQL analysis results.
- Produce reliable analytical reports and visualizations.

---

## 2. High-Level System Architecture

The architecture follows a sequential data processing approach.

```mermaid
flowchart TD
    A["Raw Energy Dataset<br/>888,000 Records"]
    B["Phase 1: Data Ingestion<br/>Inspection & Reconciliation"]
    C["Phase 2: Data Cleaning<br/>Quality Checks & Validation"]
    D["Phase 3: Consumption Analysis<br/>Trends & Visualizations"]
    E["Phase 4: Energy Intensity<br/>Building Ranking"]
    F["Phase 5: Integration & Validation"]
    G["MySQL Database<br/>Structured Data Storage"]
    H["SQL Analysis<br/>Consumption & Quality Queries"]
    I["Python vs SQL<br/>Reconciliation"]
    J["Final Analytical Outputs<br/>CSV, JSON & Charts"]
    K["Final Analytical Report<br/>PDF & Documentation"]

    A --> B
    B --> C
    C --> D
    C --> G
    D --> E
    E --> F
    G --> H
    H --> F
    F --> I
    I --> J
    J --> K
```

### Architecture Explanation

1. **Data Source:** Raw campus energy meter readings are provided as a CSV dataset.
2. **Data Ingestion:** Initial inspection, duplicate identification, and record reconciliation are performed.
3. **Data Cleaning:** Invalid readings and quality issues are identified and handled according to defined rules.
4. **Consumption Analysis:** Energy consumption patterns are analyzed using Python.
5. **Energy Intensity:** Building-level energy intensity and peer-relative rankings are calculated.
6. **Database Integration:** Cleaned readings and building reference information are loaded into MySQL.
7. **SQL Analysis:** Independent SQL queries generate corresponding analytical results.
8. **Validation:** Python and SQL results are compared for consistency.
9. **Reporting:** Validated outputs are used to prepare charts and the final analytical report.

---

## 3. Five-Phase Processing Architecture

### Phase 1 – Data Ingestion and Reconciliation

**Source File:** `data/raw/UC01_Campus_Energy_Unclean_888k.csv`

**Python Module:** `src/phase1_ingestion/ingest_and_reconcile.py`

Purpose:

- Inspect the original dataset.
- Understand column structure and data types.
- Identify duplicate records and conflicting readings.
- Reconcile incoming records.
- Generate an accepted dataset for subsequent processing.

Key activities:

| Activity | Description |
|---|---|
| Dataset profiling | Examine columns, records and data characteristics |
| Duplicate detection | Identify exact repeated records |
| Conflict identification | Detect conflicting readings |
| Record reconciliation | Determine which records are accepted |
| Validation | Verify the ingestion results |

**Key output:** `data/processed/phase1_unique_readings.csv`

---

### Phase 2 – Data Cleaning and Quality Validation

**Python Module:** `src/phase2_cleaning/data_cleaning.py`

Purpose:

Prepare a reliable dataset for energy consumption analysis.

Key activities:

- Validate energy readings.
- Identify missing and invalid values.
- Check negative energy values.
- Examine meter status mismatches.
- Apply documented cleaning rules.
- Generate data quality summaries and audit information.

Key results:

| Metric | Result |
|---|---:|
| Input records | 876,000 |
| Valid readings | 861,108 |
| Invalid readings | 14,892 |
| Valid reading percentage | 98.30% |
| Records requiring review | 24,274 |

**Key output:** `data/processed/phase2_cleaned_readings.csv`

---

### Phase 3 – Energy Consumption Analysis

**Python Module:** `src/phase3_consumption/consumption_analysis.py`

Purpose:

Understand campus electricity consumption patterns across different dimensions.

Analysis performed:

1. Monthly energy consumption.
2. Building-wise energy consumption.
3. Building-type consumption comparison.
4. Hourly consumption patterns.
5. Weekday versus weekend comparison.

Visualization approach:

| Analysis | Recommended Visualization |
|---|---|
| Monthly consumption | Line chart |
| Building-wise consumption | Sorted horizontal bar chart |
| Building-type comparison | Bar chart |
| Hourly consumption | Line chart |
| Weekday/weekend comparison | Comparative bar chart |

The visualizations are selected according to the analytical purpose and data characteristics.

**Key output directory:** `outputs/phase3/`

---

### Phase 4 – Energy Intensity Analysis

**Python Module:** `src/phase4_intensity/energy_intensity.py`

Purpose:

Compare energy consumption relative to building size and valid observation hours.

#### Energy Intensity Formula

\[
\text{Energy Intensity} =
\frac{\text{Valid Energy Consumption (kWh)}}
{\text{Valid Reading Hours} \times \text{Floor Area (m²)}}
\]

Unit:

\[
\text{kWh per m² per hour}
\]

#### Peer-Relative Intensity Formula

\[
\text{Relative Intensity} =
\frac{\text{Building Energy Intensity}}
{\text{Median Intensity of Same Building Type}}
\]

Interpretation:

- Relative intensity greater than 1.0 indicates intensity above the building-type median.
- Relative intensity equal to 1.0 indicates intensity equal to the median.
- Relative intensity below 1.0 indicates intensity below the median.

#### Coverage Validation

The analysis uses the latest complete quarter, 2025 Q4.

- Expected hours per building: 2,208.
- Minimum required coverage: 90%.
- Eligible buildings: 50 out of 50.

The coverage threshold helps ensure that buildings are compared using sufficiently complete observation periods.

**Key outputs:** `outputs/phase4/`

---

### Phase 5 – Integration and Validation

**Python Module Directory:** `src/phase5_integration/`

Purpose:

Integrate the analytical results and verify consistency between Python and MySQL.

Major components:

| Module | Responsibility |
|---|---|
| `load_mysql_data.py` | Load cleaned readings and building reference data |
| `integration_analysis.py` | Integrate and validate analytical outputs |
| `export_sql_results.py` | Export SQL analysis results to CSV |
| `reconcile_sql_python.py` | Compare Python and SQL results |

#### MySQL Database Structure

Database name: `campus_energy_db`

Main tables:

| Table | Purpose |
|---|---|
| `building_reference` | Stores building identification and reference information |
| `meter_readings` | Stores processed energy meter readings and quality information |

#### Python–SQL Reconciliation

The reconciliation process checks:

- Monthly record counts.
- Monthly energy totals.
- Monthly average energy.
- Building-level consumption.
- Building-type consumption.
- Hourly consumption.
- Weekday/weekend results.
- Peer-relative intensity rankings.

**Validation result:**

| Metric | Result |
|---|---:|
| Total reconciliation checks | 20 |
| Passed | 20 |
| Failed | 0 |
| Overall status | PASS |

**Key output directory:** `outputs/phase5/`

---

## 4. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Main programming language |
| Pandas | Data manipulation and analysis |
| NumPy | Numerical calculations |
| Matplotlib | Data visualization |
| MySQL 9.4 | Relational database management |
| MySQL Connector/Python | Python–MySQL connectivity |
| SQL | Database queries and analytical validation |
| JSON | Structured summaries and validation results |
| CSV | Dataset storage and analytical exports |
| Git & GitHub | Version control and project collaboration |

---

## 5. Project Directory Architecture

The project follows a modular folder structure.

```text
campus-energy-pipeline/
│
├── .github/
│
├── data/
│   ├── raw/
│   └── processed/
│
├── docs/
│   ├── project_architecture.md
│   ├── branching.md
│   ├── data_contract.md
│   ├── data_dictionary.md
│   └── rule_register.md
│
│
├── outputs/
│   ├── phase1/
│   ├── phase2/
│   ├── phase3/
│   ├── phase4/
│   ├── phase5/
│   └── report_charts/
│
├── reports/
│   ├── Campus_Energy_Analytics_Final_Report.pdf
│   ├── Campus_Energy_Analytics_Final_Report.docx
│   └── Campus_Energy_Analytics_Final_Report.md
│
├── sql/
│   ├── 02_create_tables.sql
│   ├── 03_data_quality_analysis.sql
│   └── 04_energy_analysis.sql
│
├── src/
│   ├── common/
│   ├── phase1_ingestion/
│   ├── phase2_cleaning/
│   ├── phase3_consumption/
│   ├── phase4_intensity/
│   └── phase5_integration/
│
├── .gitignore
├── README.md
└── requirements.txt
```

### Directory Responsibilities

- `data/`: Raw and processed datasets.
- `docs/`: Technical documentation and data rules.
- `notebooks/`: Space for exploratory analysis.
- `outputs/`: Phase-wise analytical results.
- `reports/`: Final project reports.
- `sql/`: Database creation and analytical SQL scripts.
- `src/`: Modular Python implementation.
- `requirements.txt`: Python package dependencies.
- `.gitignore`: Prevents unnecessary and restricted files from being tracked by Git.

**Data protection:** Raw and processed datasets are excluded from GitHub through `.gitignore`.

---

## 6. Data Quality and Validation Strategy

Data quality is maintained through multiple validation stages.

| Stage | Validation |
|---|---|
| Phase 1 | Duplicate and record reconciliation |
| Phase 2 | Missing values, invalid readings and quality flags |
| Phase 3 | Consumption aggregation consistency |
| Phase 4 | Coverage and intensity calculation |
| Phase 5 | Integrated result validation |
| SQL Integration | Python–SQL reconciliation |

The pipeline emphasizes traceability, consistency and reproducibility.

---

## 7. Key Analytical Results

The completed analysis produced the following results:

| Metric | Result |
|---|---:|
| Original dataset records | 888,000 |
| Accepted records after Phase 1 | 876,000 |
| Cleaned records | 876,000 |
| Valid readings | 861,108 |
| Total valid energy consumption | 34,533,570.90 kWh |
| Number of buildings | 50 |
| Monthly analysis periods | 24 |
| Eligible buildings in 2025 Q4 | 50 |
| SQL–Python reconciliation | 20/20 PASS |

### Buildings Identified for Further Investigation

The peer-relative intensity analysis identified five buildings for additional investigation:

| Rank | Building ID | Building Type | Relative Intensity |
|---:|---|---|---:|
| 1 | BLD041 | Library | 1.221153 |
| 2 | BLD007 | Academic | 1.220846 |
| 3 | BLD019 | Academic | 1.186233 |
| 4 | BLD033 | Administration | 1.157536 |
| 5 | BLD050 | Recreation | 1.012018 |

These buildings are a screening shortlist, not confirmed cases of energy wastage. Further investigation is required before recommending specific conservation measures.

---

## 8. Design Principles

The architecture follows these principles:

1. **Modularity:** Each processing phase has a separate responsibility.
2. **Data Quality:** Data validation is performed before analytical interpretation.
3. **Consistency:** Python and SQL results are independently compared.
4. **Traceability:** Intermediate results and validation reports are maintained.
5. **Visualization Quality:** Charts are selected based on the type of data and analytical objective.
6. **Reproducibility:** Scripts, dependencies and execution instructions are documented.
7. **Data Protection:** Raw and processed datasets are excluded from public version control.

---

## 9. Limitations and Considerations

- Energy intensity is used for relative comparison and does not independently establish energy inefficiency.
- Comparisons are made against the median of the same building type.
- The 2025 Q4 analysis requires at least 90% reading coverage.
- Missing or invalid readings may influence consumption estimates and interpretation.
- The analysis does not independently establish the causes of high consumption.
- Financial savings and carbon reduction are not quantified because verified tariff and emission-factor information is outside the current analytical scope.

---

## 10. Conclusion

The Campus Energy Use and Conservation Planning project establishes a structured analytical pipeline for examining campus electricity consumption.

By combining Python-based processing, MySQL-based analysis, energy intensity calculations, data visualization and cross-platform validation, the solution provides a reliable foundation for understanding campus energy usage.

The modular architecture also supports future enhancements, including additional analytical models, improved monitoring, expanded visualization and further energy-conservation investigations.

---

**Document:** Project Architecture & Technical Overview  
**Project:** Campus Energy Use and Conservation Planning  
**Status:** Five-phase analytical pipeline completed  
**Validation:** 20/20 Python–SQL reconciliation checks passed