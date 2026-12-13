# ⚡ Campus Energy Use and Conservation Planning
 
### Data-Driven Energy Consumption Analysis and Conservation Planning
 
<p align="center">
  <strong>Team01</strong><br>
  Dhanekula Institute of Engineering & Technology<br>
  Academic Year: 2026–2027
</p>
 
---
 
## 👥 Team Details
 
| Role        | Name              |
| ----------- | ----------------- |
| Team Leader | V. Devi Sai Priya |
| Team Member | L. Tejavardhan    |
| Team Member | M. Sharmila       |
| Team Member | C. Divya          |
| Team Member | G. Dhanesh        |
 
**Project Team:** Team01<br>
**Institution:** Dhanekula Institute of Engineering & Technology<br>
**Academic Year:** 2026–2027
 
---
 
## 📌 Project Overview
 
Campus Energy Use and Conservation Planning is a data analytics project focused on understanding electricity consumption patterns across campus buildings.
 
The project processes raw energy meter readings, performs data quality assessment, analyzes consumption trends, calculates building-level energy intensity, and identifies buildings that may require further investigation.
 
It follows a structured five-phase data analytics pipeline using Python and MySQL.
 
The solution combines data cleaning, statistical analysis, visualization, database integration, and cross-platform validation to produce reliable analytical insights.
 
### 🎯 Project Objectives
 
- Inspect and reconcile raw campus energy meter readings.
- Identify and handle missing, invalid, and inconsistent records.
- Analyze energy consumption across buildings and building categories.
- Examine monthly, hourly, weekday, and weekend consumption patterns.
- Calculate energy intensity based on floor area and valid reading hours.
- Identify buildings with relatively high energy intensity compared with their building-type peers.
- Integrate Python analytics with MySQL-based analysis.
- Validate analytical consistency and generate a final analytical report.
 
---
 
## ❗ Problem Statement
 
Campus buildings consume electricity for different activities, including academic operations, residential facilities, administration, libraries, and recreation.
 
Without systematic analysis, understanding consumption patterns and identifying buildings that may need further investigation can be difficult.
 
Raw energy meter datasets may also contain duplicate, missing, invalid, or inconsistent readings that affect analytical reliability.
 
This project addresses these challenges by developing a structured data analytics pipeline that transforms raw energy readings into validated analytical results and actionable investigation priorities.
 
---
 
## 🏗️ Project Architecture
 
The project follows a modular five-phase architecture.
 
```mermaid
flowchart TD
    A["Raw Energy Dataset<br/>888,000 Records"]
    B["Phase 1<br/>Data Ingestion & Reconciliation"]
    C["Phase 2<br/>Data Cleaning & Quality Validation"]
    D["Phase 3<br/>Energy Consumption Analysis"]
    E["Phase 4<br/>Energy Intensity & Building Ranking"]
    F["Phase 5<br/>Integration & Validation"]
    G["MySQL Database"]
    H["SQL Analysis"]
    I["Python vs SQL Reconciliation"]
    J["Final Outputs<br/>CSV, JSON & Visualizations"]
    K["Final Analytical Report"]
 
    A --> B --> C
    C --> D --> E --> F
    C --> G --> H --> F
    F --> I --> J --> K
```
 
### Five Processing Phases
 
| Phase   | Description                                                           | Main Technology       |
| ------- | --------------------------------------------------------------------- | --------------------- |
| Phase 1 | Data ingestion, profiling, duplicate detection and reconciliation     | Python, Pandas        |
| Phase 2 | Data cleaning, quality checks and validation                          | Python, Pandas, NumPy |
| Phase 3 | Monthly, building-wise, hourly and category-wise consumption analysis | Python, Matplotlib    |
| Phase 4 | Energy intensity calculation and peer-relative building ranking       | Python, Pandas        |
| Phase 5 | Python–MySQL integration, SQL analysis and reconciliation             | Python, MySQL, SQL    |
 
---
 
## 📊 Dataset Information
 
The project uses a campus energy consumption dataset containing electricity meter readings across multiple buildings.
 
| Attribute                      | Details                      |
| ------------------------------ | ---------------------------- |
| Original Records               | 888,000                      |
| Accepted Records After Phase 1 | 876,000                      |
| Cleaned Records                | 876,000                      |
| Valid Readings                 | 861,108                      |
| Invalid Readings               | 14,892                       |
| Buildings                      | 50                           |
| Analysis Period                | January 2024 – December 2025 |
| Monthly Analysis Periods       | 24                           |
| Latest Complete Quarter        | 2025 Q4                      |
 
**Data source file:**
 
`data/raw/UC01_Campus_Energy_Unclean_888k.csv`
 
> **Data Protection:** Raw and processed datasets are excluded from GitHub through `.gitignore`. The repository contains the source code, SQL scripts, documentation, and analytical outputs rather than the full datasets.
 
---
 
## 🔍 Phase-Wise Implementation
 
### Phase 1 – Data Ingestion and Reconciliation
 
**Module:** `src/phase1_ingestion/ingest_and_reconcile.py`
 
Activities:
 
- Raw dataset inspection and profiling.
- Column and data type examination.
- Exact duplicate identification.
- Conflicting record identification.
- Record reconciliation.
- Ingestion validation.
 
**Output:** Accepted and reconciled readings.
 
### Phase 2 – Data Cleaning and Quality Validation
 
**Module:** `src/phase2_cleaning/data_cleaning.py`
 
Activities:
 
- Missing value identification.
- Invalid energy reading detection.
- Negative energy value identification.
- Meter status consistency checks.
- Quality flag generation.
- Audit log generation.
- Cleaning validation.
 
**Results:**
 
| Metric                   |   Value |
| ------------------------ | ------: |
| Input Records            | 876,000 |
| Valid Readings           | 861,108 |
| Invalid Readings         |  14,892 |
| Valid Reading Rate       |  98.30% |
| Records Requiring Review |  24,274 |
 
**Output:** `data/processed/phase2_cleaned_readings.csv`
 
### Phase 3 – Energy Consumption Analysis
 
**Module:** `src/phase3_consumption/consumption_analysis.py`
 
Analysis includes:
 
1. Monthly energy consumption.
2. Building-wise consumption.
3. Building-type comparison.
4. Hourly consumption patterns.
5. Weekday versus weekend analysis.
 
Visualizations are selected according to the type of data and analytical objective.
 
**Output directory:** `outputs/phase3/`
 
### Phase 4 – Energy Intensity Analysis
 
**Module:** `src/phase4_intensity/energy_intensity.py`
 
This phase evaluates building-level energy intensity and identifies buildings that are relatively higher than their building-type peers.
 
#### Energy Intensity
 
$$
\text{Energy Intensity} = \frac{\text{Valid Energy Consumption (kWh)}}{\text{Valid Reading Hours} \times \text{Floor Area (m}^2\text{)}}
$$
 
Unit: kWh/m²/hour.
 
#### Peer-Relative Intensity
 
$$
\text{Relative Intensity} = \frac{\text{Building Energy Intensity}}{\text{Same Building Type Median Intensity}}
$$
 
#### Coverage Criteria
 
| Parameter                   |   Value |
| --------------------------- | ------: |
| Analysis Period             | 2025 Q4 |
| Expected Hours per Building |   2,208 |
| Minimum Coverage            |     90% |
| Eligible Buildings          |      50 |
| Total Buildings             |      50 |
 
The peer-relative ranking is used as an initial screening mechanism. It does not independently establish energy wastage or the cause of higher consumption.
 
**Output directory:** `outputs/phase4/`
 
### Phase 5 – Integration and Validation
 
**Module directory:** `src/phase5_integration/`
 
This phase integrates Python-based analytical results with MySQL and validates the consistency of the results.
 
Main components:
 
| Python Module             | Responsibility                                               |
| ------------------------- | ------------------------------------------------------------ |
| `load_mysql_data.py`      | Load cleaned readings and building reference data into MySQL |
| `integration_analysis.py` | Integrate and validate analytical outputs                    |
| `export_sql_results.py`   | Export SQL analytical results into CSV files                 |
| `reconcile_sql_python.py` | Compare Python and SQL analytical results                    |
 
**MySQL Database:** `campus_energy_db`
 
Main database tables:
 
- `building_reference`
- `meter_readings`
 
#### Python–SQL Reconciliation Results
 
| Validation Metric | Result |
| ----------------- | -----: |
| Total Checks      |     20 |
| Passed            |     20 |
| Failed            |      0 |
| Overall Status    |   PASS |
 
**Output directory:** `outputs/phase5/`
 
---
 
## 📈 Key Analytical Findings
 
### Overall Energy Consumption
 
| Metric                         |            Result |
| ------------------------------ | ----------------: |
| Total Valid Energy Consumption | 34,533,570.90 kWh |
| Valid Readings                 |           861,108 |
| Total Buildings                |                50 |
| Analysis Periods               |         24 Months |
 
### Building-Type Consumption
 
| Building Type  | Total Consumption (kWh) |
| -------------- | ----------------------: |
| Residence      |           11,279,587.16 |
| Academic       |           10,580,398.64 |
| Recreation     |            5,051,371.00 |
| Administration |            4,160,971.93 |
| Library        |            3,461,242.17 |
 
Residence and Academic buildings together account for approximately 63.3% of total valid energy consumption.
 
### Monthly Consumption
 
- Highest monthly consumption: July 2025 – 1,604,841.58 kWh.
- Lowest monthly consumption: February 2025 – 1,247,656.10 kWh.
 
### Hourly Consumption
 
The highest average energy per valid reading was observed at 17:00, approximately 50.02 kWh.
 
This represents an aggregate hourly pattern and does not necessarily indicate the peak demand of every individual building.
 
### Buildings Identified for Further Investigation
 
The 2025 Q4 peer-relative intensity analysis identified the following five buildings:
 
| Rank | Building ID | Building Type  | Relative Intensity |
| ---: | ----------- | -------------- | -----------------: |
|    1 | BLD041      | Library        |           1.221153 |
|    2 | BLD007      | Academic       |           1.220846 |
|    3 | BLD019      | Academic       |           1.186233 |
|    4 | BLD033      | Administration |           1.157536 |
|    5 | BLD050      | Recreation     |           1.012018 |
 
These buildings are shortlisted for further investigation based on their relative intensity compared with their respective building-type medians.
 
---
 
## 🛠️ Technology Stack
 
| Technology             | Purpose                               |
| ---------------------- | ------------------------------------- |
| Python 3.12            | Data processing and analytics         |
| Pandas                 | Data manipulation                     |
| NumPy                  | Numerical operations                  |
| Matplotlib             | Data visualization                    |
| MySQL 9.4              | Relational database                   |
| MySQL Connector/Python | Python–MySQL connectivity             |
| SQL                    | Database analysis and validation      |
| JSON                   | Structured analytical summaries       |
| CSV                    | Data exchange and analytical outputs  |
| Git                    | Version control                       |
| GitHub                 | Source code hosting and collaboration |
 
---
 
## 📁 Project Directory Structure
 
```text
campus-energy-pipeline/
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
├── outputs/
│   ├── phase1/
│   ├── phase2/
│   ├── phase3/
│   ├── phase4/
│   └── phase5/
│
├── reports/
│   ├── Campus_Energy_Analytics_Final_Report.pdf
│   └── final_report/
│
├── sql/
│   ├── 01_create_database.sql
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
 
---
 
## ⚙️ Installation and Execution
 
### 1. Clone the Repository
 
```bash
git clone https://github.com/teja-bot5/campus-energy-pipeline.git
```
 
### 2. Navigate to the Project
 
```bash
cd campus-energy-pipeline
```
 
### 3. Create a Virtual Environment
 
```bash
python -m venv .venv
```
 
Activate it on Windows PowerShell:
 
```powershell
.venv\Scripts\Activate.ps1
```
 
### 4. Install Dependencies
 
```bash
pip install -r requirements.txt
```
 
### 5. Prepare the Dataset
 
Place the original dataset in:
 
```text
data/raw/UC01_Campus_Energy_Unclean_888k.csv
```
 
Do not rename the file. It is not included in the repository because of its size.
 
### 6. Execute the Processing Phases
 
Run the Python modules from the project root in the following order:
 
```bash
python -m src.phase1_ingestion.ingest_and_reconcile
```
 
```bash
python -m src.phase2_cleaning.data_cleaning
```
 
```bash
python -m src.phase3_consumption.consumption_analysis
```
 
```bash
python -m src.phase4_intensity.energy_intensity
```
 
```bash
python -m src.phase5_integration.integration_analysis
```
 
### 7. MySQL Setup
 
Ensure MySQL Server is installed and running.
 
Create the database and tables using:
 
```powershell
Get-Content sql\01_create_database.sql | & "C:\Program Files\MySQL\MySQL Server 9.4\bin\mysql.exe" -u root -p
Get-Content sql\02_create_tables.sql | & "C:\Program Files\MySQL\MySQL Server 9.4\bin\mysql.exe" -u root -p
```
 
Load the cleaned data:
 
```bash
python -m src.phase5_integration.load_mysql_data
```
 
Execute SQL data quality analysis:
 
```powershell
Get-Content sql\03_data_quality_analysis.sql | & "C:\Program Files\MySQL\MySQL Server 9.4\bin\mysql.exe" -u root -p
```
 
Execute SQL energy analysis:
 
```powershell
Get-Content sql\04_energy_analysis.sql | & "C:\Program Files\MySQL\MySQL Server 9.4\bin\mysql.exe" -u root -p
```
 
Export SQL results:
 
```bash
python -m src.phase5_integration.export_sql_results
```
 
Run Python–SQL reconciliation:
 
```bash
python -m src.phase5_integration.reconcile_sql_python
```
 
> **Note:** Database credentials should be provided securely and should never be committed to GitHub. The SQL commands above assume the default MySQL installation path used during project development. Adjust the path if your installation differs.
 
---
 
## 📚 Documentation
 
Additional technical documentation is available in the `docs/` directory.
 
| Document                  | Description                                        |
| ------------------------- | -------------------------------------------------- |
| `project_architecture.md` | Overall system architecture and technical workflow |
| `data_contract.md`        | Dataset expectations and data requirements         |
| `data_dictionary.md`      | Dataset columns and descriptions                   |
| `rule_register.md`        | Data cleaning and validation rules                 |
| `branching.md`            | Git branching and collaboration guidelines         |
 
Phase-specific implementation notes are also available inside the corresponding `src/` directories.
 
---
 
## ⚠️ Limitations
 
- Energy intensity is a relative comparison metric and does not independently establish inefficiency.
- Buildings are compared against the median of their respective building types.
- The 2025 Q4 ranking uses a minimum reading coverage threshold of 90%.
- Missing and invalid readings may affect analytical interpretation.
- Higher consumption does not necessarily indicate energy wastage.
- Financial savings and carbon reduction are not quantified because verified tariff and emission-factor information is outside the current project scope.
 
---
 
## 🚀 Future Enhancements
 
Potential future improvements include:
 
- Interactive energy analytics dashboards.
- Automated energy consumption monitoring.
- Building-level anomaly detection.
- Predictive energy consumption models.
- Automated alerts for unusual consumption patterns.
- Integration with live smart meter data.
- Further investigation of building-level energy efficiency.
 
---
 
## 📄 Project Report
 
The final analytical report and supporting documentation are maintained in the `reports/` directory.
 
The report covers:
 
- Dataset overview and data quality.
- Data processing methodology.
- Consumption analysis and visualizations.
- Energy intensity methodology.
- Building investigation shortlist.
- Python–MySQL integration.
- Validation results.
- Recommendations and limitations.
 
---
 
## 🔗 Repository
 
**GitHub Repository:**<br>
[https://github.com/teja-bot5/campus-energy-pipeline](https://github.com/teja-bot5/campus-energy-pipeline)
 
---
 
## 👨‍💻 Team01
 
**Campus Energy Use and Conservation Planning**<br>
BATCH03<br>
Dhanekula Institute of Engineering & Technology<br>
Academic Year: 2026–2027
 
---
 
<p align="center"><strong>Turning Campus Energy Data into Meaningful Analytical Insights.</strong></p>
 
