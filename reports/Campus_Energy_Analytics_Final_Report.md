# Campus Energy Use and Conservation Planning
## Final Data Analytics and Visualization Report

**Reporting period:** January 2024 – December 2025  
**Latest complete analysis quarter:** 2025 Q4  
**Project role focus:** Data Analytics and Visualization  
**Technology:** Python, Pandas, MySQL, SQL, Matplotlib

---

## 1. Executive Summary

This project analyzes campus electricity meter readings across 50 buildings over a 24-month period. The original dataset contained 888,000 records. After the Phase 1 duplicate and identity checks, 876,000 unique readings were accepted for the analytical pipeline. Phase 2 identified 861,108 valid readings (98.30%) and 14,892 invalid readings (1.70%).

The valid readings represent **34,533,570.90 kWh** of recorded energy. Analysis covered monthly, building, building-type, hourly, and weekday/weekend patterns. A separate Q4 2025 energy-intensity assessment compared buildings with the median intensity of their own building type.

All 50 buildings met the 90% coverage threshold for the Q4 2025 peer comparison. Five buildings were shortlisted for further investigation: BLD041, BLD007, BLD019, BLD033, and BLD050. This shortlist identifies relative-intensity outliers for investigation; it does not prove that a building is wasting energy.

The integration validation passed all 10 checks. SQL–Python reconciliation passed all 20 checks with zero failures.

## 2. Problem Statement and Objectives

Campus energy information is useful only when readings are sufficiently reliable, comparable, and presented in a way that supports operational decisions. This project establishes a repeatable pipeline to assess data quality, describe consumption patterns, compare buildings fairly, and identify locations that may merit an energy-efficiency review.

### Objectives

- Validate and prepare the supplied meter-reading data.
- Quantify data quality and retain an auditable view of excluded readings.
- Analyze energy consumption by month, building, building type, hour, and day category.
- Compare Q4 2025 building energy intensity against same-type peers.
- Cross-check Python outputs against independent SQL calculations.
- Present evidence-based findings and practical next steps.

## 3. Dataset Overview

| Attribute | Value |
|---|---:|
| Original input records | 888,000 |
| Accepted unique readings after Phase 1 | 876,000 |
| Buildings | 50 |
| Analysis months | 24 |
| Data period | Jan 2024 – Dec 2025 |
| Valid readings | 861,108 |
| Invalid readings | 14,892 |
| Valid reading rate | 98.30% |
| Valid recorded energy | 34,533,570.90 kWh |

January 2024 is a partial month: the supplied data begins on 2 January 2024. Monthly comparisons should therefore account for the shorter first month. The reporting period contains 24 month labels, but the first month is not a full calendar month.

## 4. Data Quality and Preparation

Phase 1 handled duplicate and reading-identity checks. It accepted 876,000 unique readings from the original 888,000 records. The accepted count reflects 864,000 unique single records plus 12,000 exact-repeat records retained according to the project’s duplicate-handling rules; 12,000 additional exact-repeat copies were dropped.

Phase 2 classified 861,108 readings as valid and 14,892 as invalid or excluded from valid-energy calculations. The valid rate was 98.30%.

### SQL quality indicators

| Indicator | Records |
|---|---:|
| Total readings | 876,000 |
| Unique readings | 876,000 |
| Valid readings | 861,108 |
| Invalid readings | 14,892 |
| Missing energy | 5,256 |
| Negative energy | 876 |
| Invalid energy | 6,132 |
| Meter-status mismatches | 1,752 |
| Records needing review | 24,274 |
| High-energy review records | 9,382 |

These issue counts are quality indicators and may overlap; they should not be added together as if each represented a distinct reading. The valid/invalid classification is the definitive count used in the summary.

## 5. Analytical Methodology

### 5.1 Consumption analysis

Python/Pandas and SQL were used to aggregate valid readings by:
- Month (24 periods)
- Building (50 buildings)
- Building type (five categories)
- Hour of day (24 hourly groups)
- Weekday versus weekend

Total energy is expressed in kilowatt-hours (kWh). Average kWh per valid reading is a record-level average and should not be interpreted automatically as whole-building demand or instantaneous campus load.

### 5.2 Q4 2025 energy-intensity comparison

The latest complete quarter used for ranking was 2025 Q4 (1 October through 31 December 2025).

- Expected hours per building: 2,208
- Minimum coverage threshold: 90%
- Eligible buildings: 50 of 50

Building energy intensity was calculated as:

**Energy intensity = valid energy (kWh) / (valid reading hours × floor area (m²))**

Peer-relative intensity was calculated as:

**Relative intensity = building energy intensity / median intensity for the same building type**

A relative intensity above 1.0 means the building’s calculated intensity is above its building-type median. It is a screening signal, not a diagnosis or proof of inefficiency.

## 6. Key Findings

### 6.1 Monthly consumption

The highest monthly total was **July 2025: 1,604,841.58 kWh**. July 2024 was also high at 1,602,263.13 kWh. The lowest month in the supplied series was February 2025 at 1,247,656.10 kWh; February has fewer calendar days, so raw monthly totals should be interpreted with month length in mind.

The monthly profile shows recurring mid-year increases and lower totals toward the end of each year. Further investigation should compare weather, occupancy, academic calendars, and operating schedules before attributing the pattern to a specific cause.

### 6.2 Consumption by building type

| Building type | Buildings | Total energy (kWh) | Share of total (approx.) |
|---|---:|---:|---:|
| Residence | 12 | 11,279,587.16 | 32.7% |
| Academic | 20 | 10,580,398.64 | 30.6% |
| Recreation | 5 | 5,051,371.00 | 14.6% |
| Administration | 8 | 4,160,971.93 | 12.1% |
| Library | 5 | 3,461,242.17 | 10.0% |

Residence buildings recorded the largest aggregate energy total, followed by Academic buildings. These totals are affected by the number and size of buildings in each category. They should not be used alone to compare efficiency across types.

The highest average energy per valid reading among the building types was Recreation (58.64 kWh), followed by Residence (54.48 kWh). This is a per-record average, not a normalized building-efficiency measure.

### 6.3 Weekday and weekend pattern

| Day category | Valid readings | Energy (kWh) | Average kWh per valid reading |
|---|---:|---:|---:|
| Weekday | 615,752 | 25,248,899.01 | 41.00 |
| Weekend | 245,356 | 9,284,671.89 | 37.84 |

Weekday readings account for the larger total, while the average per valid reading is also higher on weekdays. This is descriptive evidence; differences in operating hours, occupancy, and building schedules may contribute.

### 6.4 Hourly pattern

The highest average energy per valid reading occurred at **17:00 (5:00 PM), approximately 50.02 kWh**. This is an aggregate hourly pattern across the dataset. It does not establish that every building peaks at 17:00 or that the campus-wide instantaneous demand peak occurs then.

### 6.5 Q4 2025 peer-relative intensity shortlist

| Rank | Building | Type | Coverage | Relative intensity |
|---:|---|---|---:|---:|
| 1 | BLD041 | Library | 100.00% | 1.221153 |
| 2 | BLD007 | Academic | 95.83% | 1.220846 |
| 3 | BLD019 | Academic | 100.00% | 1.186233 |
| 4 | BLD033 | Administration | 100.00% | 1.157536 |
| 5 | BLD050 | Recreation | 95.83% | 1.012018 |

BLD041 had the highest peer-relative intensity in the eligible set, at approximately 1.221 times its building-type median. BLD007 was close at approximately 1.221 times its type median. BLD050 was only slightly above its type median.

The shortlist is intended to prioritize follow-up checks. A fair investigation should consider occupancy, operating schedules, equipment loads, HVAC settings, floor-area accuracy, meter calibration, and any unusual activities during the quarter.

## 7. Recommendations

1. **Investigate the five shortlisted buildings.** Review operating schedules, occupancy, HVAC controls, major equipment, and meter condition before proposing corrective actions.
2. **Prioritize high-consumption building categories operationally.** Residence and Academic buildings together account for approximately 63.3% of recorded energy. Assess opportunities at category scale while normalizing for floor area and use.
3. **Review the late-afternoon pattern.** Examine equipment start/stop schedules and HVAC operation around 17:00; validate the pattern at individual-building level before changing schedules.
4. **Improve data-quality workflows.** Review missing, negative, invalid, status-mismatch, and high-energy records with clear exception handling and audit trails.
5. **Track normalized performance over time.** Monitor kWh per valid reading hour per square metre and compare buildings only with appropriate peers.
6. **Measure interventions before claiming savings.** Establish a baseline, document the intervention, and compare against a suitable post-intervention period while accounting for weather, occupancy, and calendar effects.

No quantified savings are claimed because this analysis did not evaluate a measured intervention or establish a causal baseline.

## 8. Validation and Reconciliation

The Phase 5 integration validation reported:
- 50 total buildings and 50 eligible buildings
- 861,108 valid readings
- 34,533,570.90 kWh total valid energy
- 10 checks passed and zero failed

SQL–Python reconciliation reported:
- 20 total checks
- 20 passed
- Zero failed
- Overall status: PASS

The reconciliation covered monthly, building, building-type, hourly, weekday/weekend, and peer-relative intensity outputs. Small differences in average values (up to approximately 0.005 kWh) and peer-relative intensity (maximum difference 0.00000120) are consistent with SQL output rounding. Counts and energy totals reconciled exactly in the reported checks.

## 9. Limitations

- January 2024 is partial, so raw monthly totals are not directly comparable without considering month length.
- Validity checks do not guarantee that every valid reading is physically accurate.
- The dataset does not by itself explain the causes of consumption patterns.
- Aggregate hourly averages are not equivalent to interval demand or peak electrical load.
- Building-type totals are influenced by the number, area, and usage of buildings.
- Peer-relative intensity is a screening metric and depends on the accuracy of floor area, reading coverage, and building-type classification.
- The Q4 shortlist does not prove waste, identify a specific faulty system, or quantify potential savings.
- Recommendations require operational verification and, where possible, post-intervention measurement.

## 10. Conclusion

The project established a reproducible campus energy analytics workflow using Python and MySQL. It processed 876,000 accepted readings across 50 buildings, classified 861,108 as valid, analyzed 34.53 million kWh of valid recorded energy, and identified five buildings for further peer-relative investigation in Q4 2025.

The strongest outcome is the consistency of the analytical pipeline: all 10 integration checks and all 20 SQL–Python reconciliation checks passed. The resulting findings provide a data-supported starting point for campus energy reviews, while preserving the distinction between descriptive analysis and verified energy-saving outcomes.