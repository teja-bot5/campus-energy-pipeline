"""
Phase 2 - Data quality assessment and cleaning (Member 2)

Reads the accepted unique readings produced by Phase 1, profiles every column
before cleaning, standardizes text and data types, validates identifiers,
timestamps, measurements, and meter statuses, detects building-hour outliers,
calculates valid-reading coverage, and writes the cleaned staging dataset,
row-level audit log, rule register, and Phase 2 reports.

Run:  python -m src.phase2_cleaning.data_cleaning
"""
import argparse
import json
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

from src.common import config as C

logger = logging.getLogger(__name__)

# Phase 2 default output locations following the repository layout.
PHASE2_OUT = C.ROOT / "outputs" / "phase2"
CLEANED_READINGS_CSV = C.PROCESSED_DIR / "phase2_cleaned_readings.csv"
AUDIT_LOG_CSV = C.PROCESSED_DIR / "phase2_audit_log.csv"

CORE_COLUMNS = [
    "record_id",
    "meter_reading_id",
    "building_id",
    "building_type",
    "reading_time",
    "floor_area_sqm",
    "occupancy_count",
    "outdoor_temp_c",
    "energy_kwh",
    "meter_status",
    "source_batch",
]

# Expected campus time window from the Campus Energy use case document.
EXPECTED_START = pd.Timestamp("2024-01-02 00:00:00")
EXPECTED_END = pd.Timestamp("2025-12-31 23:00:00")

# Confirmed canonical values for categorical fields.
CANONICAL_BUILDING_TYPES = {
    "academic": "Academic",
    "residence": "Residence",
    "administration": "Administration",
    "library": "Library",
    "recreation": "Recreation",
}

CANONICAL_METER_STATUSES = {
    "ok": "OK",
    "estimated": "ESTIMATED",
    "missing": "MISSING",
}

# In meter_status, "MISSING" is a real status code describing an absent reading,
# and "unknown" should be flagged as an unknown status rather than nulled silently.
STATUS_NULL_MARKERS = C.NULL_MARKERS - {"missing", "unknown"}
GENERAL_NULL_MARKERS = C.NULL_MARKERS

# Expected identifier patterns observed in the campus energy dataset.
ID_PATTERNS = {
    "record_id": r"^ROW\d+$",
    "meter_reading_id": r"^MR\d+$",
    "building_id": r"^BLD\d+$",
}

# Reasonable physical bounds for campus outdoor temperatures and hourly building occupancy.
TEMP_MIN_C = -50.0
TEMP_MAX_C = 60.0
MAX_REALISTIC_OCCUPANCY = 10_000

# Context-aware outlier screening settings: per building and hour of day.
OUTLIER_PERCENTILE = 0.99
OUTLIER_MIN_GROUP_SIZE = 30

# Master rule definitions used to build the Phase 2 rule register.
RULE_DEFINITIONS = [
    {
        "rule_id": "P2-01",
        "phase": 2,
        "column_name": "record_id, meter_reading_id, building_id, source_batch",
        "condition": "Identifier is blank, whitespace-only, or a null marker",
        "severity": "Error",
        "action": "Set missing_identifier=True and exclude from valid readings",
        "reason": "A reading cannot be traced to a row, meter event, building, or batch without its identifiers",
    },
    {
        "rule_id": "P2-01b",
        "phase": 2,
        "column_name": "record_id, meter_reading_id, building_id, source_batch",
        "condition": "Identifier has leading or trailing whitespace",
        "severity": "Info",
        "action": "Trim outer whitespace while keeping string format and leading zeros",
        "reason": "Extra spaces break exact joins and grouping without changing the true identifier",
    },
    {
        "rule_id": "P2-02",
        "phase": 2,
        "column_name": "record_id, meter_reading_id, building_id",
        "condition": "Non-missing identifier does not match expected prefix and digit pattern",
        "severity": "Error",
        "action": "Set invalid_identifier=True and exclude from valid readings",
        "reason": "Malformed identifiers indicate corrupted delivery keys that need verification",
    },
    {
        "rule_id": "P2-03",
        "phase": 2,
        "column_name": "building_type",
        "condition": "Text has extra whitespace or non-standard capitalization matching a known category",
        "severity": "Info",
        "action": "Trim whitespace and map to canonical Title Case category",
        "reason": "Peer-group comparisons in Phase 4 require consistent category spellings",
    },
    {
        "rule_id": "P2-04",
        "phase": 2,
        "column_name": "building_type",
        "condition": "Building type is missing or not in the confirmed campus categories",
        "severity": "Review",
        "action": "Set unknown_building_type=True while preserving unknown text for review",
        "reason": "Unrecognized categories cannot be guessed safely, though the energy reading itself remains valid",
    },
    {
        "rule_id": "P2-05",
        "phase": 2,
        "column_name": "meter_reading_id, record_id",
        "condition": "Duplicate meter_reading_id or record_id found in Phase 2 input",
        "severity": "Error",
        "action": "Set duplicate_reading=True on all participating rows and exclude from valid readings",
        "reason": "Acts as a safety net after Phase 1 so repeated deliveries are never double-counted",
    },
    {
        "rule_id": "P2-05b",
        "phase": 2,
        "column_name": "building_id, reading_time",
        "condition": "More than one reading shares the same building_id and valid reading_time",
        "severity": "Error",
        "action": "Set repeated_building_timestamp=True on all participating rows and exclude from valid readings",
        "reason": "Multiple distinct reading IDs for the same building-hour indicate a potential double-count collision",
    },
    {
        "rule_id": "P2-06",
        "phase": 2,
        "column_name": "reading_time",
        "condition": "Timestamp is missing, unparseable, or uses an ambiguous date format",
        "severity": "Error",
        "action": "Convert to NaT, set invalid_timestamp=True, and exclude from valid readings",
        "reason": "Hourly time-series analysis cannot guess ambiguous day/month formats or broken dates",
    },
    {
        "rule_id": "P2-06b",
        "phase": 2,
        "column_name": "reading_time",
        "condition": "Parsed timestamp is not aligned to an exact hour (minute or second != 0)",
        "severity": "Review",
        "action": "Set non_hourly_timestamp=True and exclude from strict hourly valid readings",
        "reason": "Campus energy metrics are defined on an hourly grid",
    },
    {
        "rule_id": "P2-06c",
        "phase": 2,
        "column_name": "reading_time",
        "condition": "Parsed timestamp falls outside 2024-01-02 00:00:00 to 2025-12-31 23:00:00",
        "severity": "Review",
        "action": "Set timestamp_out_of_range=True and exclude from valid readings",
        "reason": "Readings outside the documented 730-day study period distort period totals and coverage",
    },
    {
        "rule_id": "P2-07",
        "phase": 2,
        "column_name": "energy_kwh",
        "condition": "Energy reading is empty while meter_status is MISSING",
        "severity": "Error",
        "action": "Convert to NaN, set missing_energy=True and invalid_energy=True, keep row visible",
        "reason": "Missing readings must not be replaced with zero because that would understate consumption",
    },
    {
        "rule_id": "P2-08",
        "phase": 2,
        "column_name": "energy_kwh",
        "condition": "Energy reading is empty or a null marker (e.g. UNKNOWN) when meter_status is not MISSING",
        "severity": "Error",
        "action": "Convert to NaN, set missing_energy=True and invalid_energy=True",
        "reason": "Placeholder text like UNKNOWN represents missing measurement data and cannot be used numerically",
    },
    {
        "rule_id": "P2-08b",
        "phase": 2,
        "column_name": "energy_kwh",
        "condition": "Energy reading is non-numeric text or non-finite (inf / -inf)",
        "severity": "Error",
        "action": "Convert to NaN and set invalid_energy=True",
        "reason": "Non-numeric or infinite values cannot enter kWh aggregations",
    },
    {
        "rule_id": "P2-09",
        "phase": 2,
        "column_name": "energy_kwh",
        "condition": "Energy reading is strictly less than 0 kWh",
        "severity": "Error",
        "action": "Preserve negative number for audit, set negative_energy=True and invalid_energy=True",
        "reason": "Negative electricity consumption is physically invalid here and must not be flipped or zeroed",
    },
    {
        "rule_id": "P2-10",
        "phase": 2,
        "column_name": "floor_area_sqm",
        "condition": "Floor area is missing, non-numeric, <= 0, or inconsistent within the same building_id",
        "severity": "Error",
        "action": "Set invalid_floor_area=True and exclude from intensity eligibility",
        "reason": "Energy intensity (kWh per hour per sqm) is invalid when floor area is zero, missing, or conflicting",
    },
    {
        "rule_id": "P2-11",
        "phase": 2,
        "column_name": "occupancy_count",
        "condition": "Occupancy count is blank or a null marker",
        "severity": "Review",
        "action": "Convert to null, set missing_occupancy=True, keep energy reading validity intact",
        "reason": "Missing supporting occupancy data should not discard a valid electricity meter reading",
    },
    {
        "rule_id": "P2-11b",
        "phase": 2,
        "column_name": "occupancy_count",
        "condition": "Occupancy is negative, fractional, non-numeric, non-finite, or > 10000",
        "severity": "Review",
        "action": "Set invalid_occupancy=True without rounding fractional values or dropping the row",
        "reason": "Fractional or negative headcounts indicate sensor/logging errors that need review separately from kWh",
    },
    {
        "rule_id": "P2-12",
        "phase": 2,
        "column_name": "outdoor_temp_c",
        "condition": "Outdoor temperature is blank or a null marker (e.g. N/A)",
        "severity": "Review",
        "action": "Convert to NaN, set missing_temperature=True, keep energy reading validity intact",
        "reason": "Missing weather context should not invalidate a reliable meter reading",
    },
    {
        "rule_id": "P2-12b",
        "phase": 2,
        "column_name": "outdoor_temp_c",
        "condition": "Outdoor temperature is non-numeric, non-finite, or outside [-50, 60] C",
        "severity": "Review",
        "action": "Set invalid_temperature=True (negative temperatures inside [-50, 0) remain valid)",
        "reason": "Sub-zero temperatures are valid weather values, while extreme numbers point to sensor faults",
    },
    {
        "rule_id": "P2-13",
        "phase": 2,
        "column_name": "meter_status",
        "condition": "Meter status is ESTIMATED",
        "severity": "Review",
        "action": "Set is_estimated_reading=True; exclude from strict is_valid_reading but allow is_usable_with_estimated",
        "reason": "Estimated readings are synthetic fill-ins rather than direct meter measurements",
    },
    {
        "rule_id": "P2-13a",
        "phase": 2,
        "column_name": "meter_status",
        "condition": "Meter status matches a known code after trimming or case normalization",
        "severity": "Info",
        "action": "Standardize to uppercase canonical code (OK, ESTIMATED, MISSING)",
        "reason": "Consistent status codes prevent split categories during validation and reporting",
    },
    {
        "rule_id": "P2-13b",
        "phase": 2,
        "column_name": "meter_status",
        "condition": "Meter status is blank or a generic null marker",
        "severity": "Error",
        "action": "Convert to null, set missing_meter_status=True, exclude from valid readings",
        "reason": "Without meter status confirmation we cannot trust the measurement reliability",
    },
    {
        "rule_id": "P2-13c",
        "phase": 2,
        "column_name": "meter_status",
        "condition": "Meter status is not one of OK, ESTIMATED, or MISSING",
        "severity": "Error",
        "action": "Preserve trimmed value, set unknown_meter_status=True, exclude from valid readings",
        "reason": "Unrecognized status flags may indicate meter faults or unmapped vendor codes",
    },
    {
        "rule_id": "P2-14",
        "phase": 2,
        "column_name": "meter_status, energy_kwh",
        "condition": "Status contradicts energy value (OK/ESTIMATED with invalid energy, or MISSING with numeric energy)",
        "severity": "Error",
        "action": "Set meter_status_mismatch=True and exclude from valid readings",
        "reason": "A row marked OK with negative or UNKNOWN kWh cannot be treated as a valid measurement",
    },
    {
        "rule_id": "P2-15",
        "phase": 2,
        "column_name": "energy_kwh",
        "condition": "Valid OK reading exceeds the 99th percentile for its (building_id, hour) with >= 30 observations",
        "severity": "Review",
        "action": "Set high_energy_review=True while preserving the value and keeping is_valid_reading=True",
        "reason": "High readings may represent genuine peak campus loads or equipment issues and must be investigated, not deleted",
    },
]

FLAG_DESCRIPTIONS = {
    "missing_identifier": "True when any required identifier (record_id, meter_reading_id, building_id, source_batch) is missing.",
    "invalid_identifier": "True when a non-missing identifier fails its expected format pattern.",
    "duplicate_reading": "True when a meter_reading_id or record_id appears more than once in Phase 2 input.",
    "repeated_building_timestamp": "True when more than one row shares the same building_id and valid reading_time.",
    "invalid_timestamp": "True when reading_time is missing, malformed, or uses an ambiguous date format.",
    "non_hourly_timestamp": "True when reading_time is valid but not on an exact hour boundary.",
    "timestamp_out_of_range": "True when reading_time falls outside 2024-01-02 00:00:00 to 2025-12-31 23:00:00.",
    "unknown_building_type": "True when building_type is missing or not in the confirmed campus building categories.",
    "missing_energy": "True when energy_kwh is empty or a null marker such as UNKNOWN.",
    "negative_energy": "True when energy_kwh is strictly below 0 kWh.",
    "invalid_energy": "True when energy_kwh is missing, non-numeric, non-finite, or negative.",
    "invalid_floor_area": "True when floor_area_sqm is missing, non-numeric, <= 0, or inconsistent for a building.",
    "missing_occupancy": "True when occupancy_count is empty or a null marker.",
    "invalid_occupancy": "True when occupancy_count is negative, fractional, non-numeric, non-finite, or > 10000.",
    "missing_temperature": "True when outdoor_temp_c is empty or a null marker such as N/A.",
    "invalid_temperature": "True when outdoor_temp_c is non-numeric, non-finite, or outside [-50, 60] C.",
    "missing_meter_status": "True when meter_status is empty or a generic null marker.",
    "unknown_meter_status": "True when meter_status is non-missing but not in {OK, ESTIMATED, MISSING}.",
    "is_estimated_reading": "True when meter_status is ESTIMATED.",
    "meter_status_mismatch": "True when meter_status contradicts the recorded energy_kwh value.",
    "high_energy_review": "True when a valid reading exceeds its building-hour 99th percentile (group n >= 30).",
    "needs_review": (
        "True when a reading is excluded from valid readings (is_valid_reading=False), "
        "flagged as a high-energy outlier (high_energy_review), or has invalid_floor_area, "
        "invalid_occupancy, invalid_temperature, or unknown_building_type. "
        "Missing occupancy or missing temperature alone does not trigger needs_review "
        "when the electricity reading is otherwise valid."
    ),
    "is_valid_reading": "True when identifiers, timestamp, energy_kwh (>= 0), and meter_status (OK) all pass validation.",
    "is_valid_for_intensity": "True when is_valid_reading is True and floor_area_sqm is valid for kWh/sqm calculations.",
    "is_usable_with_estimated": "True when is_valid_reading is True or an otherwise valid ESTIMATED reading is included.",
}


def setup_logging() -> None:
    """Configure console logging with clear timestamps."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def _display_path(path: Path) -> str:
    """Keep report paths relative to the project root so reports stay portable."""
    try:
        return path.resolve().relative_to(C.ROOT.resolve()).as_posix()
    except ValueError:
        return path.name


def load_phase1_data(input_path: Path) -> pd.DataFrame:
    """
    Read the Phase 1 accepted unique readings CSV strictly as raw text so we
    catch every null marker, leading zero, and whitespace variation explicitly.
    """
    if not input_path.exists():
        raise FileNotFoundError(
            f"Phase 1 output not found at {input_path}. "
            "Run 'python -m src.phase1_ingestion.ingest_and_reconcile' first."
        )

    logger.info("Loading Phase 1 input from %s", input_path)
    df = pd.read_csv(
        input_path,
        dtype=str,
        keep_default_na=False,
        na_filter=False,
        encoding="utf-8-sig",
    )

    # Keep the original row number so we can trace any issue back to the raw file.
    if "source_row_number" not in df.columns:
        df.insert(0, "source_row_number", [str(i) for i in range(1, len(df) + 1)])
    if "phase1_category" not in df.columns:
        df["phase1_category"] = "unknown"

    return df


def validate_schema(df: pd.DataFrame) -> None:
    """Ensure all expected campus energy columns exist before cleaning begins."""
    missing_cols = [c for c in CORE_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns in input dataset: {missing_cols}")


def make_audit_entries(
    df: pd.DataFrame,
    mask: pd.Series,
    column_name: str,
    original_values: pd.Series,
    cleaned_values: pd.Series,
    issue_type: str,
    rule_id: str,
    severity: str,
    action_taken: str,
    reason: str,
) -> Optional[pd.DataFrame]:
    """
    Build vectorized audit rows only for the records matching `mask`.
    Returning None when zero rows match keeps memory usage low.
    """
    if not mask.any():
        return None

    idx = df.index[mask]
    return pd.DataFrame(
        {
            "source_row_number": df.loc[idx, "source_row_number"].astype(str).values,
            "record_id": df.loc[idx, "record_id"].astype(str).values,
            "meter_reading_id": df.loc[idx, "meter_reading_id"].astype(str).values,
            "building_id": df.loc[idx, "building_id"].astype(str).values,
            "column_name": column_name,
            "original_value": original_values.loc[idx].astype(str).values,
            "cleaned_value": cleaned_values.loc[idx].astype(str).values,
            "issue_type": issue_type,
            "rule_id": rule_id,
            "severity": severity,
            "action_taken": action_taken,
            "reason": reason,
        }
    )


def _is_missing_series(series: pd.Series, null_markers: set[str]) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Return masks for (empty_exact, whitespace_only, non_empty_null_marker)."""
    empty = series.eq("")
    stripped = series.str.strip()
    ws_only = (~empty) & stripped.eq("")
    null_marker = (~empty) & (~ws_only) & stripped.str.lower().isin(null_markers)
    return empty, ws_only, null_marker


def assess_data_quality_before(df: pd.DataFrame) -> pd.DataFrame:
    """
    Profile every column as received from Phase 1 before any cleaning or type
    conversion is applied.
    """
    expected_types = {
        "source_row_number": "int64",
        "record_id": "string",
        "meter_reading_id": "string",
        "building_id": "string",
        "building_type": "string (category)",
        "reading_time": "datetime64[ns]",
        "floor_area_sqm": "float64",
        "occupancy_count": "Int64",
        "outdoor_temp_c": "float64",
        "energy_kwh": "float64",
        "meter_status": "string (category)",
        "source_batch": "string",
        "phase1_category": "string",
    }

    total_rows = len(df)
    rows = []

    for col in df.columns:
        s = df[col]
        markers = STATUS_NULL_MARKERS if col == C.STATUS_COL else GENERAL_NULL_MARKERS
        empty, ws_only, null_marker = _is_missing_series(s, markers)
        missing_mask = empty | ws_only | null_marker
        missing_total = int(missing_mask.sum())
        untrimmed = int((s != s.str.strip()).sum())

        invalid_count = 0
        neg_count = 0
        zero_count = 0

        if col in ("floor_area_sqm", "occupancy_count", "outdoor_temp_c", "energy_kwh"):
            stripped = s.str.strip()
            candidate = stripped.where(~missing_mask)
            parsed = pd.to_numeric(candidate, errors="coerce")
            non_finite = parsed.notna() & (~np.isfinite(parsed))
            bad_parse = (~missing_mask) & (parsed.isna() | non_finite)
            valid_num = parsed.where(parsed.notna() & np.isfinite(parsed))
            neg_count = int((valid_num < 0).sum())
            zero_count = int((valid_num == 0).sum())
            if col == "energy_kwh":
                invalid_count = int((bad_parse | (valid_num.notna() & (valid_num < 0))).sum())
                treatment = "Convert valid numbers to float64; preserve 0; null markers -> NaN; flag negative values"
            elif col == "floor_area_sqm":
                invalid_count = int((bad_parse | (valid_num.notna() & (valid_num <= 0))).sum())
                treatment = "Convert to float64; verify > 0 and constant per building"
            elif col == "occupancy_count":
                # Ignore missing occupancy values before checking whether
                # the remaining counts are negative, fractional, or unrealistic,
                # and count each invalid row once.
                invalid_occ_num = (
                    valid_num.notna()
                    & ((valid_num < 0) | ((valid_num % 1) != 0) | (valid_num > MAX_REALISTIC_OCCUPANCY))
                )
                invalid_count = int((bad_parse | invalid_occ_num).sum())
                treatment = "Convert blanks to null; preserve 0; flag negative or fractional without rounding"
            else:
                out_bounds = valid_num.notna() & ((valid_num < TEMP_MIN_C) | (valid_num > TEMP_MAX_C))
                invalid_count = int((bad_parse | out_bounds).sum())
                treatment = "Convert null markers (e.g. N/A) to NaN; allow valid negative C; flag out-of-bounds"
        elif col == "reading_time":
            stripped = s.str.strip()
            dt = pd.to_datetime(stripped.where(~missing_mask), format="%Y-%m-%dT%H:%M:%S", errors="coerce")
            fallback = (~missing_mask) & dt.isna()
            if fallback.any():
                dt2 = pd.to_datetime(stripped[fallback], format="%Y-%m-%d %H:%M:%S", errors="coerce")
                dt.loc[fallback] = dt2
            invalid_count = int(((~missing_mask) & dt.isna()).sum())
            treatment = "Parse unambiguous ISO timestamps; flag unparseable, non-hourly, or out-of-range dates"
        elif col == C.BUILDING_TYPE_COL:
            norm = s.str.strip().str.replace(r"\s+", " ", regex=True).str.lower()
            invalid_count = int(((~missing_mask) & (~norm.isin(CANONICAL_BUILDING_TYPES))).sum())
            treatment = "Trim spaces and standardize capitalization to canonical building categories"
        elif col == C.STATUS_COL:
            norm = s.str.strip().str.lower()
            invalid_count = int(((~missing_mask) & (~norm.isin(CANONICAL_METER_STATUSES))).sum())
            treatment = "Preserve OK/ESTIMATED/MISSING codes; flag unknown statuses and cross-check vs energy_kwh"
        elif col in ID_PATTERNS:
            invalid_count = int(((~missing_mask) & (~s.str.strip().str.match(ID_PATTERNS[col]))).sum())
            treatment = "Preserve as string with leading zeros; trim outer spaces if any; validate format"
        else:
            treatment = "Preserve string metadata and verify non-empty"

        rows.append(
            {
                "column": col,
                "existing_dtype": str(s.dtype),
                "expected_dtype": expected_types.get(col, "string"),
                "total_rows": total_rows,
                "non_empty_count": total_rows - missing_total,
                "empty_count": int(empty.sum()),
                "whitespace_only_count": int(ws_only.sum()),
                "null_marker_count": int(null_marker.sum()),
                "missing_total": missing_total,
                "missing_pct": round(100.0 * missing_total / total_rows, 4) if total_rows else 0.0,
                "untrimmed_count": untrimmed,
                "unique_count": int(s.nunique()),
                "invalid_format_or_value_count": invalid_count,
                "negative_count": neg_count,
                "zero_count": zero_count,
                "recommended_treatment": treatment,
            }
        )

    return pd.DataFrame(rows)


def standardize_identifiers(df: pd.DataFrame, audit_frames: list) -> dict:
    """
    Validate and preserve identifier columns as strings so leading zeros are
    never lost, and verify no unexpected duplicate IDs remain after Phase 1.
    """
    id_cols = ["record_id", "meter_reading_id", "building_id", "source_batch"]
    missing_any = pd.Series(False, index=df.index)
    invalid_any = pd.Series(False, index=df.index)

    for col in id_cols:
        raw = df[col].astype(str)
        stripped = raw.str.strip()
        trimmed_mask = raw != stripped

        empty, ws_only, null_marker = _is_missing_series(raw, GENERAL_NULL_MARKERS)
        miss_mask = empty | ws_only | null_marker
        missing_any = missing_any | miss_mask

        # Clean whitespace only on non-missing identifiers while preserving leading zeros.
        cleaned = stripped.where(~miss_mask, "")
        df[col] = cleaned

        entry = make_audit_entries(
            df,
            trimmed_mask & (~miss_mask),
            col,
            raw,
            cleaned,
            "untrimmed_whitespace",
            "P2-01b",
            "Info",
            "trimmed_whitespace",
            "Removed outer spaces from identifier while keeping leading zeros intact",
        )
        if entry is not None:
            audit_frames.append(entry)

        entry = make_audit_entries(
            df,
            miss_mask,
            col,
            raw,
            pd.Series("", index=df.index),
            "missing_identifier",
            "P2-01",
            "Error",
            "flagged_missing_identifier",
            "Required identifier is missing or contains a null marker",
        )
        if entry is not None:
            audit_frames.append(entry)

        if col in ID_PATTERNS:
            bad_fmt = (~miss_mask) & (~cleaned.str.match(ID_PATTERNS[col]))
            invalid_any = invalid_any | bad_fmt
            entry = make_audit_entries(
                df,
                bad_fmt,
                col,
                raw,
                cleaned,
                "invalid_identifier_format",
                "P2-02",
                "Error",
                "flagged_invalid_identifier",
                f"Identifier does not match expected pattern {ID_PATTERNS[col]}",
            )
            if entry is not None:
                audit_frames.append(entry)

    # Phase 1 already removed exact duplicate deliveries, but we verify uniqueness here.
    dup_mr = (~df["meter_reading_id"].eq("")) & df["meter_reading_id"].duplicated(keep=False)
    dup_rec = (~df["record_id"].eq("")) & df["record_id"].duplicated(keep=False)
    dup_any = dup_mr | dup_rec

    entry = make_audit_entries(
        df,
        dup_any,
        "meter_reading_id",
        df["meter_reading_id"],
        df["meter_reading_id"],
        "duplicate_identifier",
        "P2-05",
        "Error",
        "flagged_duplicate_reading",
        "Duplicate meter_reading_id or record_id detected in Phase 2 input",
    )
    if entry is not None:
        audit_frames.append(entry)

    df["missing_identifier"] = missing_any
    df["invalid_identifier"] = invalid_any
    df["duplicate_reading"] = dup_any

    return {
        "missing_identifier": int(missing_any.sum()),
        "invalid_identifier": int(invalid_any.sum()),
        "duplicate_reading": int(dup_any.sum()),
    }


def standardize_building_type(df: pd.DataFrame, audit_frames: list) -> dict:
    """
    Some building types contain extra spaces or inconsistent capitalization,
    so we standardize confirmed categories while keeping unknown values visible.
    """
    raw = df[C.BUILDING_TYPE_COL].astype(str)
    empty, ws_only, null_marker = _is_missing_series(raw, GENERAL_NULL_MARKERS)
    miss_mask = empty | ws_only | null_marker

    normalized_key = raw.str.strip().str.replace(r"\s+", " ", regex=True).str.lower()
    mapped = normalized_key.map(CANONICAL_BUILDING_TYPES)
    known_mask = (~miss_mask) & mapped.notna()
    unknown_mask = miss_mask | ((~miss_mask) & mapped.isna())

    cleaned = raw.str.strip().str.replace(r"\s+", " ", regex=True)
    cleaned = cleaned.where(~known_mask, mapped)
    cleaned = cleaned.where(~miss_mask, pd.NA)

    changed_known = known_mask & (raw != cleaned)
    entry = make_audit_entries(
        df,
        changed_known,
        C.BUILDING_TYPE_COL,
        raw,
        cleaned,
        "text_formatting_variation",
        "P2-03",
        "Info",
        "standardized_text",
        "Trimmed spaces and normalized capitalization to canonical building_type",
    )
    if entry is not None:
        audit_frames.append(entry)

    entry = make_audit_entries(
        df,
        unknown_mask,
        C.BUILDING_TYPE_COL,
        raw,
        cleaned.fillna("NULL"),
        "unknown_or_missing_building_type",
        "P2-04",
        "Review",
        "flagged_unknown_building_type",
        "Building type is missing or not in the confirmed campus categories",
    )
    if entry is not None:
        audit_frames.append(entry)

    df[C.BUILDING_TYPE_COL] = cleaned
    df["unknown_building_type"] = unknown_mask

    # Check if any building switches building_type across records.
    valid_bt = df.loc[~unknown_mask & ~df["missing_identifier"], [C.BUILDING_COL, C.BUILDING_TYPE_COL]]
    inconsistent_buildings = int((valid_bt.groupby(C.BUILDING_COL)[C.BUILDING_TYPE_COL].nunique() > 1).sum())

    return {
        "standardized_building_type_rows": int(changed_known.sum()),
        "unknown_building_type": int(unknown_mask.sum()),
        "buildings_with_inconsistent_type": inconsistent_buildings,
    }


def clean_timestamps(df: pd.DataFrame, audit_frames: list) -> dict:
    """
    Parse unambiguous local campus timestamps, check hourly alignment and the
    730-day study window, and verify no building-hour collisions exist.
    """
    raw = df["reading_time"].astype(str)
    empty, ws_only, null_marker = _is_missing_series(raw, GENERAL_NULL_MARKERS)
    miss_mask = empty | ws_only | null_marker
    stripped = raw.str.strip()

    # Parse ISO-8601 first, then unambiguous YYYY-MM-DD HH:MM:SS.
    # Ambiguous DD/MM/YYYY or MM/DD/YYYY strings are intentionally not guessed.
    dt = pd.to_datetime(stripped.where(~miss_mask), format="%Y-%m-%dT%H:%M:%S", errors="coerce")
    fallback_mask = (~miss_mask) & dt.isna()
    if fallback_mask.any():
        dt_alt = pd.to_datetime(stripped[fallback_mask], format="%Y-%m-%d %H:%M:%S", errors="coerce")
        dt.loc[fallback_mask] = dt_alt

    invalid_ts = miss_mask | dt.isna()
    non_hourly = (~invalid_ts) & ((dt.dt.minute != 0) | (dt.dt.second != 0))
    out_of_range = (~invalid_ts) & ((dt < EXPECTED_START) | (dt > EXPECTED_END))

    # Flag any building-hour combination appearing more than once among valid timestamps.
    valid_key_mask = (~invalid_ts) & (~df["missing_identifier"]) & (~df[C.BUILDING_COL].eq(""))
    repeated_bh = pd.Series(False, index=df.index)
    if valid_key_mask.any():
        dup_bh = df.loc[valid_key_mask].assign(_dt=dt.loc[valid_key_mask]).duplicated(
            subset=[C.BUILDING_COL, "_dt"], keep=False
        )
        repeated_bh.loc[dup_bh.index] = dup_bh.values

    dt_str = dt.dt.strftime("%Y-%m-%dT%H:%M:%S").fillna("NaT")
    for mask, issue, rule_id, sev, action, reason in [
        (
            invalid_ts,
            "invalid_or_missing_timestamp",
            "P2-06",
            "Error",
            "converted_to_nat_and_flagged",
            "Timestamp is missing, invalid, or uses an ambiguous date format",
        ),
        (
            non_hourly,
            "non_hourly_timestamp",
            "P2-06b",
            "Review",
            "flagged_non_hourly_timestamp",
            "Timestamp is not aligned to the start of an hour",
        ),
        (
            out_of_range,
            "timestamp_out_of_range",
            "P2-06c",
            "Review",
            "flagged_out_of_range_timestamp",
            "Timestamp falls outside the documented 2024-01-02 to 2025-12-31 study period",
        ),
        (
            repeated_bh,
            "repeated_building_timestamp",
            "P2-05b",
            "Error",
            "flagged_building_hour_collision",
            "Multiple rows share the same building_id and reading_time",
        ),
    ]:
        entry = make_audit_entries(df, mask, "reading_time", raw, dt_str, issue, rule_id, sev, action, reason)
        if entry is not None:
            audit_frames.append(entry)

    df["reading_time"] = dt
    df["reading_date"] = dt.dt.strftime("%Y-%m-%d")
    df["reading_hour"] = dt.dt.hour.astype("Int64")
    df["reading_quarter"] = dt.dt.to_period("Q").astype(str).where(dt.notna(), pd.NA)
    df["day_of_week"] = dt.dt.day_name()
    df["is_weekend"] = dt.dt.dayofweek >= 5

    df["invalid_timestamp"] = invalid_ts
    df["non_hourly_timestamp"] = non_hourly
    df["timestamp_out_of_range"] = out_of_range
    df["repeated_building_timestamp"] = repeated_bh

    return {
        "invalid_timestamp": int(invalid_ts.sum()),
        "non_hourly_timestamp": int(non_hourly.sum()),
        "timestamp_out_of_range": int(out_of_range.sum()),
        "repeated_building_timestamp": int(repeated_bh.sum()),
        "min_timestamp": str(dt.min()) if dt.notna().any() else None,
        "max_timestamp": str(dt.max()) if dt.notna().any() else None,
    }


def clean_meter_status(df: pd.DataFrame, audit_frames: list) -> dict:
    """
    Standardize confirmed meter_status codes (OK, ESTIMATED, MISSING) while
    preserving unrecognized codes so they remain visible for review.
    """
    raw = df[C.STATUS_COL].astype(str)
    empty, ws_only, null_marker = _is_missing_series(raw, STATUS_NULL_MARKERS)
    miss_mask = empty | ws_only | null_marker

    trimmed = raw.str.strip()
    mapped = trimmed.str.lower().map(CANONICAL_METER_STATUSES)
    known_mask = (~miss_mask) & mapped.notna()
    unknown_mask = (~miss_mask) & mapped.isna()

    cleaned = trimmed.where(~known_mask, mapped)
    cleaned = cleaned.where(~miss_mask, pd.NA)

    changed_known = known_mask & (raw != cleaned)
    estimated_mask = known_mask & (cleaned == "ESTIMATED")

    for mask, issue, rule_id, sev, action, reason in [
        (
            changed_known,
            "meter_status_formatting",
            "P2-13a",
            "Info",
            "standardized_text",
            "Standardized meter_status capitalization or whitespace",
        ),
        (
            miss_mask,
            "missing_meter_status",
            "P2-13b",
            "Error",
            "converted_to_null_and_flagged",
            "Meter status is empty or a generic null marker",
        ),
        (
            unknown_mask,
            "unknown_meter_status",
            "P2-13c",
            "Error",
            "flagged_unknown_meter_status",
            "Meter status is not one of the confirmed codes (OK, ESTIMATED, MISSING)",
        ),
        (
            estimated_mask,
            "estimated_meter_status",
            "P2-13",
            "Review",
            "flagged_estimated_reading",
            "Meter status is ESTIMATED rather than a direct meter reading",
        ),
    ]:
        entry = make_audit_entries(
            df, mask, C.STATUS_COL, raw, cleaned.fillna("NULL"), issue, rule_id, sev, action, reason
        )
        if entry is not None:
            audit_frames.append(entry)

    df[C.STATUS_COL] = cleaned
    df["missing_meter_status"] = miss_mask
    df["unknown_meter_status"] = unknown_mask
    df["is_estimated_reading"] = estimated_mask

    return {
        "standardized_meter_status": int(changed_known.sum()),
        "missing_meter_status": int(miss_mask.sum()),
        "unknown_meter_status": int(unknown_mask.sum()),
        "estimated_readings": int(estimated_mask.sum()),
    }


def clean_energy_kwh(df: pd.DataFrame, audit_frames: list) -> dict:
    """
    Parse energy_kwh to float64, preserve legitimate zero readings, retain
    negative values in the numeric column while flagging them as invalid, and
    cross-check every energy reading against meter_status.
    """
    raw = df["energy_kwh"].astype(str)
    empty, ws_only, null_marker = _is_missing_series(raw, GENERAL_NULL_MARKERS)
    miss_mask = empty | ws_only | null_marker
    stripped = raw.str.strip()

    parsed = pd.to_numeric(stripped.where(~miss_mask), errors="coerce")
    non_finite = parsed.notna() & (~np.isfinite(parsed))
    non_numeric_or_inf = (~miss_mask) & (parsed.isna() | non_finite)

    # Keep valid parsed finite numbers (including negative values for audit traceability).
    cleaned = parsed.where(~(miss_mask | non_numeric_or_inf), np.nan).astype("float64")
    neg_mask = cleaned.notna() & (cleaned < 0)
    zero_mask = cleaned.notna() & (cleaned == 0)
    invalid_energy = miss_mask | non_numeric_or_inf | neg_mask

    status = df[C.STATUS_COL]
    miss_expected = miss_mask & (status == "MISSING")
    miss_unexpected = miss_mask & (status != "MISSING")

    # Detect contradictions between meter_status and energy_kwh.
    status_mismatch = (
        ((status == "OK") & invalid_energy)
        | ((status == "ESTIMATED") & invalid_energy)
        | ((status == "MISSING") & cleaned.notna())
    )

    cleaned_str = cleaned.map(lambda x: "NaN" if pd.isna(x) else f"{x:g}")

    for mask, col_name, issue, rule_id, sev, action, reason in [
        (
            miss_expected,
            "energy_kwh",
            "missing_energy_with_missing_status",
            "P2-07",
            "Error",
            "converted_to_nan_and_flagged",
            "Energy reading is blank alongside meter_status=MISSING; kept as NaN rather than zero",
        ),
        (
            miss_unexpected,
            "energy_kwh",
            "missing_energy_unexpected",
            "P2-08",
            "Error",
            "converted_to_nan_and_flagged",
            "Energy reading is blank or null marker (e.g. UNKNOWN) when meter_status is not MISSING",
        ),
        (
            non_numeric_or_inf,
            "energy_kwh",
            "non_numeric_or_infinite_energy",
            "P2-08b",
            "Error",
            "converted_to_nan_and_flagged",
            "Energy reading contains non-numeric text or non-finite values",
        ),
        (
            neg_mask,
            "energy_kwh",
            "negative_energy",
            "P2-09",
            "Error",
            "preserved_value_and_flagged_invalid",
            "Negative electricity consumption is invalid; numeric value kept for audit",
        ),
        (
            status_mismatch,
            "meter_status, energy_kwh",
            "meter_status_mismatch",
            "P2-14",
            "Error",
            "flagged_status_mismatch",
            "Meter status contradicts energy_kwh (e.g. OK with missing/negative kWh, or MISSING with numeric kWh)",
        ),
    ]:
        entry = make_audit_entries(df, mask, col_name, raw, cleaned_str, issue, rule_id, sev, action, reason)
        if entry is not None:
            audit_frames.append(entry)

    df["energy_kwh"] = cleaned
    df["missing_energy"] = miss_mask
    df["negative_energy"] = neg_mask
    df["invalid_energy"] = invalid_energy
    df["meter_status_mismatch"] = status_mismatch

    return {
        "missing_energy": int(miss_mask.sum()),
        "non_numeric_or_infinite_energy": int(non_numeric_or_inf.sum()),
        "negative_energy": int(neg_mask.sum()),
        "zero_energy": int(zero_mask.sum()),
        "invalid_energy": int(invalid_energy.sum()),
        "meter_status_mismatch": int(status_mismatch.sum()),
    }


def clean_floor_area(df: pd.DataFrame, audit_frames: list) -> dict:
    """
    Validate floor_area_sqm as positive numeric values and confirm every
    building reports a single consistent floor area across all rows.
    """
    raw = df[C.FLOOR_AREA_COL].astype(str)
    empty, ws_only, null_marker = _is_missing_series(raw, GENERAL_NULL_MARKERS)
    miss_mask = empty | ws_only | null_marker
    stripped = raw.str.strip()

    parsed = pd.to_numeric(stripped.where(~miss_mask), errors="coerce")
    non_finite = parsed.notna() & (~np.isfinite(parsed))
    bad_num = miss_mask | parsed.isna() | non_finite
    cleaned = parsed.where(~bad_num, np.nan).astype("float64")

    non_positive = (~bad_num) & (cleaned <= 0)

    # Check whether any building_id has conflicting floor areas across its rows.
    inconsistent_area = pd.Series(False, index=df.index)
    good_for_check = (~bad_num) & (~non_positive) & (~df[C.BUILDING_COL].eq(""))
    if good_for_check.any():
        per_bld_nunique = (
            pd.DataFrame({"b": df.loc[good_for_check, C.BUILDING_COL], "fa": cleaned.loc[good_for_check]})
            .groupby("b")["fa"]
            .transform("nunique")
        )
        inconsistent_area.loc[per_bld_nunique.index] = per_bld_nunique > 1

    invalid_fa = bad_num | non_positive | inconsistent_area
    cleaned_str = cleaned.map(lambda x: "NaN" if pd.isna(x) else f"{x:g}")

    entry = make_audit_entries(
        df,
        invalid_fa,
        C.FLOOR_AREA_COL,
        raw,
        cleaned_str,
        "invalid_floor_area",
        "P2-10",
        "Error",
        "flagged_invalid_floor_area",
        "Floor area is missing, non-numeric, <= 0, or inconsistent within the same building",
    )
    if entry is not None:
        audit_frames.append(entry)

    df[C.FLOOR_AREA_COL] = cleaned
    df["invalid_floor_area"] = invalid_fa

    return {
        "invalid_floor_area": int(invalid_fa.sum()),
        "inconsistent_building_floor_area_rows": int(inconsistent_area.sum()),
    }


def clean_occupancy(df: pd.DataFrame, audit_frames: list) -> dict:
    """
    Validate occupancy_count without altering legitimate zero values or rounding
    fractional values, and without invalidating valid electricity readings.
    """
    raw = df["occupancy_count"].astype(str)
    empty, ws_only, null_marker = _is_missing_series(raw, GENERAL_NULL_MARKERS)
    miss_mask = empty | ws_only | null_marker
    stripped = raw.str.strip()

    parsed = pd.to_numeric(stripped.where(~miss_mask), errors="coerce")
    non_finite = parsed.notna() & (~np.isfinite(parsed))
    non_numeric_or_inf = (~miss_mask) & (parsed.isna() | non_finite)
    cleaned = parsed.where(~(miss_mask | non_numeric_or_inf), np.nan).astype("float64")

    neg_mask = cleaned.notna() & (cleaned < 0)
    frac_mask = cleaned.notna() & ((cleaned % 1) != 0)
    too_high_mask = cleaned.notna() & (cleaned > MAX_REALISTIC_OCCUPANCY)
    invalid_occ = non_numeric_or_inf | neg_mask | frac_mask | too_high_mask

    cleaned_str = cleaned.map(lambda x: "NaN" if pd.isna(x) else f"{x:g}")

    entry = make_audit_entries(
        df,
        miss_mask,
        "occupancy_count",
        raw,
        cleaned_str,
        "missing_occupancy",
        "P2-11",
        "Review",
        "converted_to_null_preserved_reading",
        "Occupancy count is missing; converted to null without invalidating kWh reading",
    )
    if entry is not None:
        audit_frames.append(entry)

    entry = make_audit_entries(
        df,
        invalid_occ,
        "occupancy_count",
        raw,
        cleaned_str,
        "invalid_occupancy",
        "P2-11b",
        "Review",
        "flagged_invalid_occupancy",
        "Occupancy is negative, fractional, non-numeric, non-finite, or above realistic campus capacity",
    )
    if entry is not None:
        audit_frames.append(entry)

    # Use nullable integer dtype when no fractional values exist; otherwise keep float64
    # so invalid fractional counts are never silently rounded.
    if frac_mask.any():
        df["occupancy_count"] = cleaned
    else:
        df["occupancy_count"] = cleaned.astype("Int64")

    df["missing_occupancy"] = miss_mask
    df["invalid_occupancy"] = invalid_occ

    return {
        "missing_occupancy": int(miss_mask.sum()),
        "invalid_occupancy": int(invalid_occ.sum()),
        "fractional_occupancy": int(frac_mask.sum()),
        "negative_occupancy": int(neg_mask.sum()),
    }


def clean_temperature(df: pd.DataFrame, audit_frames: list) -> dict:
    """
    Convert outdoor_temp_c to numeric while handling null markers (like N/A).
    Negative winter temperatures inside [-50, 0) C are treated as valid.
    """
    raw = df["outdoor_temp_c"].astype(str)
    empty, ws_only, null_marker = _is_missing_series(raw, GENERAL_NULL_MARKERS)
    miss_mask = empty | ws_only | null_marker
    stripped = raw.str.strip()

    parsed = pd.to_numeric(stripped.where(~miss_mask), errors="coerce")
    non_finite = parsed.notna() & (~np.isfinite(parsed))
    non_numeric_or_inf = (~miss_mask) & (parsed.isna() | non_finite)
    cleaned = parsed.where(~(miss_mask | non_numeric_or_inf), np.nan).astype("float64")

    out_of_bounds = cleaned.notna() & ((cleaned < TEMP_MIN_C) | (cleaned > TEMP_MAX_C))
    invalid_temp = non_numeric_or_inf | out_of_bounds

    cleaned_str = cleaned.map(lambda x: "NaN" if pd.isna(x) else f"{x:g}")

    entry = make_audit_entries(
        df,
        miss_mask,
        "outdoor_temp_c",
        raw,
        cleaned_str,
        "missing_temperature",
        "P2-12",
        "Review",
        "converted_to_nan_preserved_reading",
        "Outdoor temperature contains a null marker or blank; converted to NaN without invalidating kWh reading",
    )
    if entry is not None:
        audit_frames.append(entry)

    entry = make_audit_entries(
        df,
        invalid_temp,
        "outdoor_temp_c",
        raw,
        cleaned_str,
        "invalid_temperature",
        "P2-12b",
        "Review",
        "flagged_invalid_temperature",
        f"Outdoor temperature is non-numeric, non-finite, or outside [{TEMP_MIN_C}, {TEMP_MAX_C}] C",
    )
    if entry is not None:
        audit_frames.append(entry)

    df["outdoor_temp_c"] = cleaned
    df["missing_temperature"] = miss_mask
    df["invalid_temperature"] = invalid_temp

    return {
        "missing_temperature": int(miss_mask.sum()),
        "invalid_temperature": int(invalid_temp.sum()),
    }


def compute_reading_validity_and_outliers(df: pd.DataFrame, audit_frames: list) -> dict:
    """
    Determine which readings are valid metered observations (`is_valid_reading`),
    then screen those valid readings for high-consumption outliers within each
    (building_id, reading_hour) peer group using the 99th percentile.
    """
    core_integrity_ok = (
        ~df["missing_identifier"]
        & ~df["invalid_identifier"]
        & ~df["duplicate_reading"]
        & ~df["invalid_timestamp"]
        & ~df["non_hourly_timestamp"]
        & ~df["timestamp_out_of_range"]
        & ~df["repeated_building_timestamp"]
        & ~df["invalid_energy"]
        & ~df["meter_status_mismatch"]
    )

    is_valid_reading = core_integrity_ok & (df[C.STATUS_COL] == "OK")
    is_valid_for_intensity = is_valid_reading & (~df["invalid_floor_area"])
    is_usable_with_estimated = core_integrity_ok & df[C.STATUS_COL].isin(["OK", "ESTIMATED"])

    df["is_valid_reading"] = is_valid_reading
    df["is_valid_for_intensity"] = is_valid_for_intensity
    df["is_usable_with_estimated"] = is_usable_with_estimated

    # Screen only valid OK readings within each building and hour of day.
    # Groups smaller than 30 readings are skipped so small samples are not misflagged.
    high_energy_review = pd.Series(False, index=df.index)
    valid_idx = df.index[is_valid_reading]
    if len(valid_idx) > 0:
        sub = df.loc[valid_idx, [C.BUILDING_COL, "reading_hour", "energy_kwh"]]
        grp = sub.groupby([C.BUILDING_COL, "reading_hour"])["energy_kwh"]
        counts = grp.transform("count")
        p99 = grp.transform("quantile", OUTLIER_PERCENTILE)
        flagged = (counts >= OUTLIER_MIN_GROUP_SIZE) & (sub["energy_kwh"] > p99)
        high_energy_review.loc[flagged.index] = flagged.values

    # Flag unusually high readings for review instead of removing or capping them,
    # as they may represent genuine peak campus usage.
    entry = make_audit_entries(
        df,
        high_energy_review,
        "energy_kwh",
        df["energy_kwh"].map(lambda x: "NaN" if pd.isna(x) else f"{x:g}"),
        df["energy_kwh"].map(lambda x: "NaN" if pd.isna(x) else f"{x:g}"),
        "high_energy_outlier_review",
        "P2-15",
        "Review",
        "flagged_for_review_kept_valid",
        "Exceeds 99th percentile for same building and hour of day (n >= 30); preserved as valid reading",
    )
    if entry is not None:
        audit_frames.append(entry)

    df["high_energy_review"] = high_energy_review
    df["needs_review"] = (
        (~df["is_valid_reading"])
        | df["high_energy_review"]
        | df["invalid_floor_area"]
        | df["invalid_occupancy"]
        | df["invalid_temperature"]
        | df["unknown_building_type"]
    )

    return {
        "valid_readings": int(is_valid_reading.sum()),
        "invalid_or_excluded_readings": int((~is_valid_reading).sum()),
        "valid_for_intensity": int(is_valid_for_intensity.sum()),
        "usable_with_estimated": int(is_usable_with_estimated.sum()),
        "high_energy_review": int(high_energy_review.sum()),
        "needs_review": int(df["needs_review"].sum()),
    }


def _coverage_for_window(
    df: pd.DataFrame,
    period_label: str,
    win_start: pd.Timestamp,
    win_end: pd.Timestamp,
) -> pd.DataFrame:
    """Compute per-building and campus-total valid-reading coverage for one time window."""
    expected_per_building = int(((win_end - win_start).total_seconds() // 3600) + 1)

    in_win = df["reading_time"].notna() & (df["reading_time"] >= win_start) & (df["reading_time"] <= win_end)
    sub = df.loc[in_win]

    # Include every valid building in the dataset even if a building missed all rows in this window.
    buildings = sorted(b for b in df[C.BUILDING_COL].unique() if b != "")
    btype_map = (
        df.loc[df[C.BUILDING_COL].ne("") & df[C.BUILDING_TYPE_COL].notna()]
        .groupby(C.BUILDING_COL)[C.BUILDING_TYPE_COL]
        .first()
        .to_dict()
    )

    agg = sub.groupby(C.BUILDING_COL).agg(
        delivered_unique_count=("meter_reading_id", "size"),
        valid_reading_count=("is_valid_reading", "sum"),
        estimated_reading_count=("is_estimated_reading", "sum"),
        usable_with_estimated_count=("is_usable_with_estimated", "sum"),
    )

    rows = []
    for b in buildings:
        if b in agg.index:
            delivered = int(agg.loc[b, "delivered_unique_count"])
            valid = int(agg.loc[b, "valid_reading_count"])
            est = int(agg.loc[b, "estimated_reading_count"])
            usable_est = int(agg.loc[b, "usable_with_estimated_count"])
        else:
            delivered = valid = est = usable_est = 0

        missing_slots = max(0, expected_per_building - delivered)
        invalid_cnt = max(0, delivered - valid)
        cov_pct = round(100.0 * valid / expected_per_building, 4) if expected_per_building else 0.0
        cov_est_pct = round(100.0 * usable_est / expected_per_building, 4) if expected_per_building else 0.0

        rows.append(
            {
                "period": period_label,
                "window_start": str(win_start),
                "window_end": str(win_end),
                "building_id": b,
                "building_type": btype_map.get(b, "UNKNOWN"),
                "expected_reading_count": expected_per_building,
                "delivered_unique_count": delivered,
                "missing_slot_count": missing_slots,
                "valid_reading_count": valid,
                "estimated_reading_count": est,
                "invalid_reading_count": invalid_cnt,
                "coverage_numerator": valid,
                "coverage_denominator": expected_per_building,
                "coverage_pct": cov_pct,
                "coverage_with_estimated_pct": cov_est_pct,
                "meets_90pct_threshold": cov_pct >= 90.0,
            }
        )

    out_df = pd.DataFrame(rows)
    if not out_df.empty:
        tot_exp = int(out_df["expected_reading_count"].sum())
        tot_del = int(out_df["delivered_unique_count"].sum())
        tot_miss = int(out_df["missing_slot_count"].sum())
        tot_val = int(out_df["valid_reading_count"].sum())
        tot_est = int(out_df["estimated_reading_count"].sum())
        tot_inv = int(out_df["invalid_reading_count"].sum())
        tot_usable_est = int(sub["is_usable_with_estimated"].sum())
        tot_cov = round(100.0 * tot_val / tot_exp, 4) if tot_exp else 0.0
        tot_cov_est = round(100.0 * tot_usable_est / tot_exp, 4) if tot_exp else 0.0

        campus_row = pd.DataFrame(
            [
                {
                    "period": period_label,
                    "window_start": str(win_start),
                    "window_end": str(win_end),
                    "building_id": "CAMPUS_TOTAL",
                    "building_type": "ALL",
                    "expected_reading_count": tot_exp,
                    "delivered_unique_count": tot_del,
                    "missing_slot_count": tot_miss,
                    "valid_reading_count": tot_val,
                    "estimated_reading_count": tot_est,
                    "invalid_reading_count": tot_inv,
                    "coverage_numerator": tot_val,
                    "coverage_denominator": tot_exp,
                    "coverage_pct": tot_cov,
                    "coverage_with_estimated_pct": tot_cov_est,
                    "meets_90pct_threshold": tot_cov >= 90.0,
                }
            ]
        )
        out_df = pd.concat([out_df, campus_row], ignore_index=True)

    return out_df


def calculate_coverage(
    df: pd.DataFrame,
    period_start: Optional[pd.Timestamp] = None,
    period_end: Optional[pd.Timestamp] = None,
) -> pd.DataFrame:
    """
    Calculate valid-reading coverage against calendar-expected hourly slots
    for the full study period and the latest complete calendar quarter.
    """
    valid_dts = df.loc[df["reading_time"].notna(), "reading_time"]
    if valid_dts.empty:
        return pd.DataFrame()

    start = period_start or EXPECTED_START
    end = period_end or EXPECTED_END
    # If testing on a custom synthetic range outside 2024-2025, fall back to data bounds.
    if period_start is None and (valid_dts.min() > EXPECTED_END or valid_dts.max() < EXPECTED_START):
        start = valid_dts.min().floor("h")
        end = valid_dts.max().floor("h")

    frames = [_coverage_for_window(df, "FULL_PERIOD", start, end)]

    # Identify complete calendar quarters inside [start, end] for Phase 4 shortlist eligibility.
    quarters = sorted(valid_dts.dt.to_period("Q").unique())
    complete_quarters = []
    for q in quarters:
        q_start = q.start_time.floor("h")
        q_end = q.end_time.floor("h")
        if start <= q_start and end >= q_end:
            complete_quarters.append((q, q_start, q_end))

    if complete_quarters:
        latest_q, q_start, q_end = complete_quarters[-1]
        frames.append(_coverage_for_window(df, f"LATEST_COMPLETE_QUARTER_{latest_q}", q_start, q_end))

    return pd.concat(frames, ignore_index=True)


def build_rule_register(audit_df: pd.DataFrame) -> pd.DataFrame:
    """Assemble the Phase 2 rule register and reconcile matched counts from the audit log."""
    counts = audit_df["rule_id"].value_counts().to_dict() if not audit_df.empty else {}
    rows = []
    for rule in RULE_DEFINITIONS:
        r = dict(rule)
        r["matched_records"] = int(counts.get(rule["rule_id"], 0))
        rows.append(r)
    return pd.DataFrame(rows)


def build_status_vs_energy(df: pd.DataFrame) -> pd.DataFrame:
    """Compare meter_status against parsed energy_kwh quality buckets."""
    status = df[C.STATUS_COL].fillna("NULL_STATUS")
    ek = df["energy_kwh"]
    bucket = np.where(
        df["missing_energy"],
        "missing_or_null_marker",
        np.where(
            ek.isna(),
            "non_numeric_or_infinite",
            np.where(ek < 0, "negative", np.where(ek == 0, "zero", "positive")),
        ),
    )
    tmp = pd.DataFrame(
        {
            "meter_status": status,
            "energy_quality_bucket": bucket,
            "is_valid_reading": df["is_valid_reading"],
        }
    )
    summary = (
        tmp.groupby(["meter_status", "energy_quality_bucket"], dropna=False)
        .agg(
            row_count=("is_valid_reading", "size"),
            valid_reading_count=("is_valid_reading", "sum"),
        )
        .reset_index()
    )
    summary["invalid_or_excluded_count"] = summary["row_count"] - summary["valid_reading_count"]
    return summary.sort_values(["meter_status", "energy_quality_bucket"]).reset_index(drop=True)


def assess_data_quality_after(df: pd.DataFrame) -> pd.DataFrame:
    """Profile all original columns after Phase 2 cleaning and type standardization."""
    total_rows = len(df)
    rows = []
    cols_to_profile = ["source_row_number"] + CORE_COLUMNS + ["phase1_category"]

    # Missing occupancy or temperature is still a column-level quality issue,
    # even when the electricity reading itself remains valid.
    flag_map = {
        "record_id": df["missing_identifier"] | df["invalid_identifier"],
        "meter_reading_id": df["missing_identifier"] | df["invalid_identifier"] | df["duplicate_reading"],
        "building_id": df["missing_identifier"] | df["invalid_identifier"],
        "building_type": df["unknown_building_type"],
        "reading_time": (
            df["invalid_timestamp"]
            | df["non_hourly_timestamp"]
            | df["timestamp_out_of_range"]
            | df["repeated_building_timestamp"]
        ),
        "floor_area_sqm": df["invalid_floor_area"],
        "occupancy_count": df["missing_occupancy"] | df["invalid_occupancy"],
        "outdoor_temp_c": df["missing_temperature"] | df["invalid_temperature"],
        "energy_kwh": df["invalid_energy"],
        "meter_status": df["missing_meter_status"] | df["unknown_meter_status"] | df["meter_status_mismatch"],
    }

    for col in cols_to_profile:
        s = df[col]
        if pd.api.types.is_string_dtype(s) or s.dtype == object:
            miss_mask = s.isna() | s.astype(str).str.strip().eq("")
            untrimmed = int((s.dropna().astype(str) != s.dropna().astype(str).str.strip()).sum())
        else:
            miss_mask = s.isna()
            untrimmed = 0

        missing_total = int(miss_mask.sum())
        neg_count = 0
        zero_count = 0
        if pd.api.types.is_numeric_dtype(s) and col != "source_row_number":
            valid_num = s.dropna()
            neg_count = int((valid_num < 0).sum())
            zero_count = int((valid_num == 0).sum())

        flagged = int(flag_map[col].sum()) if col in flag_map else 0
        invalid_non_null = int((flag_map[col] & ~miss_mask).sum()) if col in flag_map else 0
        rows.append(
            {
                "column": col,
                "cleaned_dtype": str(s.dtype),
                "total_rows": total_rows,
                "non_null_count": total_rows - missing_total,
                "null_count": missing_total,
                "null_pct": round(100.0 * missing_total / total_rows, 4) if total_rows else 0.0,
                "untrimmed_count": untrimmed,
                "unique_count": int(s.nunique(dropna=True)),
                "invalid_value_count": invalid_non_null,
                "flagged_issue_count": flagged,
                "negative_count": neg_count,
                "zero_count": zero_count,
            }
        )

    return pd.DataFrame(rows)


def build_flag_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize counts and percentages for every Phase 2 quality flag."""
    total_rows = len(df)
    rows = []
    for flag, meaning in FLAG_DESCRIPTIONS.items():
        true_cnt = int(df[flag].sum())
        false_cnt = total_rows - true_cnt
        rows.append(
            {
                "flag_name": flag,
                "true_count": true_cnt,
                "false_count": false_cnt,
                "true_pct": round(100.0 * true_cnt / total_rows, 4) if total_rows else 0.0,
                "meaning": meaning,
            }
        )
    return pd.DataFrame(rows)


def validate_outputs(
    input_row_count: int,
    clean_df: pd.DataFrame,
    audit_df: pd.DataFrame,
    rule_df: pd.DataFrame,
    coverage_df: pd.DataFrame,
) -> dict:
    """Run independent post-cleaning checks to prove data integrity and audit reconciliation."""
    audit_matches_rules = int(rule_df["matched_records"].sum()) == len(audit_df)
    audit_rows_traceable = (
        True
        if audit_df.empty
        else bool(audit_df["source_row_number"].astype(str).isin(clean_df["source_row_number"].astype(str)).all())
    )

    checks = {
        "row_count_preserved": len(clean_df) == input_row_count,
        "source_row_numbers_unique": bool(clean_df["source_row_number"].is_unique),
        "no_invalid_energy_marked_valid": int((clean_df["is_valid_reading"] & clean_df["invalid_energy"]).sum()) == 0,
        "no_non_ok_marked_valid": int((clean_df["is_valid_reading"] & (clean_df[C.STATUS_COL] != "OK")).sum()) == 0,
        "no_invalid_ts_marked_valid": int((clean_df["is_valid_reading"] & clean_df["invalid_timestamp"]).sum()) == 0,
        "audit_reconciles_with_rule_register": audit_matches_rules,
        "audit_rows_traceable_to_source": audit_rows_traceable,
        "coverage_rows_generated": len(coverage_df) > 0,
    }
    return checks


def write_validation_report(
    output_dir: Path,
    summary: dict,
    before_df: pd.DataFrame,
    after_df: pd.DataFrame,
    flag_df: pd.DataFrame,
    status_df: pd.DataFrame,
    coverage_df: pd.DataFrame,
) -> None:
    """Generate a concise human-readable Markdown validation report in outputs/phase2/."""
    campus_cov = coverage_df[coverage_df["building_id"] == "CAMPUS_TOTAL"] if not coverage_df.empty else pd.DataFrame()
    cov_lines = []
    for _, row in campus_cov.iterrows():
        cov_lines.append(
            f"| {row['period']} | {int(row['coverage_numerator']):,} | "
            f"{int(row['coverage_denominator']):,} | {row['coverage_pct']:.4f}% | "
            f"{row['coverage_with_estimated_pct']:.4f}% |"
        )

    md = [
        "# Phase 2 - Data Quality & Cleaning Validation Report",
        "",
        f"- Run ID: `{summary['run_id']}`",
        f"- Status: **{summary['final_status']}**",
        f"- Input file: `{summary['input_file']}`",
        f"- Input rows: **{summary['input_rows']:,}**",
        f"- Output rows: **{summary['output_rows']:,}**",
        f"- Valid metered readings (`is_valid_reading=True`): **{summary['validity_summary']['valid_readings']:,}**",
        f"- Excluded / invalid readings: **{summary['validity_summary']['invalid_or_excluded_readings']:,}**",
        f"- Total audit events: **{summary['audit_summary']['total_audit_events']:,}** "
        f"(across **{summary['audit_summary']['unique_affected_rows']:,}** unique rows)",
        "",
        "## Coverage Summary (Campus Total)",
        "",
        "| Period | Numerator (Valid) | Denominator (Expected) | Strict Coverage | With Estimated |",
        "|---|---|---|---|---|",
        *cov_lines,
        "",
        "## Meter Status vs Energy Quality",
        "",
        "| Meter Status | Energy Bucket | Rows | Valid Readings | Excluded |",
        "|---|---|---|---|---|",
        *[
            f"| {r['meter_status']} | {r['energy_quality_bucket']} | {int(r['row_count']):,} | "
            f"{int(r['valid_reading_count']):,} | {int(r['invalid_or_excluded_count']):,} |"
            for _, r in status_df.iterrows()
        ],
        "",
        "## Quality Flags",
        "",
        "| Flag | True Count | Pct |",
        "|---|---|---|",
        *[f"| `{r['flag_name']}` | {int(r['true_count']):,} | {r['true_pct']:.4f}% |" for _, r in flag_df.iterrows()],
        "",
        "## Automated Validation Checks",
        "",
        *[f"- `{k}`: **{v}**" for k, v in summary["checks"].items()],
        "",
    ]
    (output_dir / "validation_report.md").write_text("\n".join(md), encoding="utf-8")


def run_phase2_pipeline(
    input_path: Path = C.UNIQUE_READINGS_CSV,
    processed_dir: Path = C.PROCESSED_DIR,
    output_dir: Path = PHASE2_OUT,
    period_start: Optional[pd.Timestamp] = None,
    period_end: Optional[pd.Timestamp] = None,
) -> dict:
    """Execute the complete Phase 2 data assessment, cleaning, audit, and export pipeline."""
    started = datetime.now(timezone.utc)
    processed_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    raw_df = load_phase1_data(input_path)
    validate_schema(raw_df)
    input_row_count = len(raw_df)
    logger.info("Loaded %s rows and %s columns", f"{input_row_count:,}", len(raw_df.columns))

    # Assess quality strictly on the untouched Phase 1 raw text before cleaning.
    before_df = assess_data_quality_before(raw_df)

    clean_df = raw_df.copy()
    clean_df["source_row_number"] = pd.to_numeric(clean_df["source_row_number"], errors="raise").astype("int64")
    audit_frames: list[pd.DataFrame] = []

    logger.info("Standardizing identifiers, building types, timestamps, and meter statuses...")
    id_stats = standardize_identifiers(clean_df, audit_frames)
    bt_stats = standardize_building_type(clean_df, audit_frames)
    ts_stats = clean_timestamps(clean_df, audit_frames)
    status_stats = clean_meter_status(clean_df, audit_frames)

    logger.info("Validating numeric measurements (energy_kwh, floor_area_sqm, occupancy_count, outdoor_temp_c)...")
    energy_stats = clean_energy_kwh(clean_df, audit_frames)
    fa_stats = clean_floor_area(clean_df, audit_frames)
    occ_stats = clean_occupancy(clean_df, audit_frames)
    temp_stats = clean_temperature(clean_df, audit_frames)

    logger.info("Evaluating is_valid_reading and running building-hour 99th-percentile outlier screening...")
    validity_stats = compute_reading_validity_and_outliers(clean_df, audit_frames)

    logger.info("Calculating valid-reading coverage and building audit/report tables...")
    coverage_df = calculate_coverage(clean_df, period_start=period_start, period_end=period_end)

    audit_cols = [
        "source_row_number",
        "record_id",
        "meter_reading_id",
        "building_id",
        "column_name",
        "original_value",
        "cleaned_value",
        "issue_type",
        "rule_id",
        "severity",
        "action_taken",
        "reason",
    ]
    audit_df = (
        pd.concat(audit_frames, ignore_index=True)
        if audit_frames
        else pd.DataFrame(columns=audit_cols)
    )
    if not audit_df.empty:
        audit_df["_sr"] = pd.to_numeric(audit_df["source_row_number"], errors="coerce")
        audit_df = audit_df.sort_values(["_sr", "rule_id", "column_name"]).drop(columns=["_sr"]).reset_index(drop=True)

    rule_df = build_rule_register(audit_df)
    status_vs_energy_df = build_status_vs_energy(clean_df)
    after_df = assess_data_quality_after(clean_df)
    flag_df = build_flag_summary(clean_df)

    checks = validate_outputs(input_row_count, clean_df, audit_df, rule_df, coverage_df)

    # Read Phase 1 run summary if present so Phase 2 records its upstream link.
    phase1_run_id = None
    phase1_summary_path = C.PHASE1_OUT / "run_summary.json"
    if phase1_summary_path.exists():
        try:
            phase1_run_id = json.loads(phase1_summary_path.read_text(encoding="utf-8")).get("run_id")
        except (OSError, json.JSONDecodeError):
            phase1_run_id = None

    cleaned_out = processed_dir / CLEANED_READINGS_CSV.name
    audit_out = processed_dir / AUDIT_LOG_CSV.name

    # Format reading_time explicitly so downstream CSV consumers always see consistent ISO-8601 strings.
    export_df = clean_df.copy()
    export_df["reading_time"] = export_df["reading_time"].dt.strftime("%Y-%m-%dT%H:%M:%S")

    logger.info("Writing cleaned dataset and Phase 2 reports...")
    export_df.to_csv(cleaned_out, index=False, encoding="utf-8")
    audit_df.to_csv(audit_out, index=False, encoding="utf-8")

    before_df.to_csv(output_dir / "data_quality_before.csv", index=False, encoding="utf-8")
    after_df.to_csv(output_dir / "data_quality_after.csv", index=False, encoding="utf-8")
    flag_df.to_csv(output_dir / "quality_flag_summary.csv", index=False, encoding="utf-8")
    rule_df.to_csv(output_dir / "rule_register.csv", index=False, encoding="utf-8")
    status_vs_energy_df.to_csv(output_dir / "status_vs_energy.csv", index=False, encoding="utf-8")
    coverage_df.to_csv(output_dir / "coverage_summary.csv", index=False, encoding="utf-8")

    unique_affected = int(audit_df["source_row_number"].nunique()) if not audit_df.empty else 0
    campus_cov = (
        coverage_df[coverage_df["building_id"] == "CAMPUS_TOTAL"].to_dict(orient="records")
        if not coverage_df.empty
        else []
    )

    summary = {
        "run_id": started.strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6],
        "run_started_utc": started.isoformat(),
        "run_finished_utc": datetime.now(timezone.utc).isoformat(),
        "phase1_run_id": phase1_run_id,
        "input_file": _display_path(input_path),
        "cleaned_output_file": _display_path(cleaned_out),
        "audit_output_file": _display_path(audit_out),
        "input_rows": input_row_count,
        "output_rows": len(clean_df),
        "unique_buildings": int(clean_df[C.BUILDING_COL].replace("", pd.NA).dropna().nunique()),
        "unique_meter_reading_ids": int(clean_df[C.ID_COL].replace("", pd.NA).dropna().nunique()),
        "identifier_summary": id_stats,
        "building_type_summary": bt_stats,
        "timestamp_summary": ts_stats,
        "meter_status_summary": status_stats,
        "energy_summary": energy_stats,
        "floor_area_summary": fa_stats,
        "occupancy_summary": occ_stats,
        "temperature_summary": temp_stats,
        "validity_summary": validity_stats,
        "audit_summary": {
            "total_audit_events": len(audit_df),
            "unique_affected_rows": unique_affected,
            "severity_counts": audit_df["severity"].value_counts().to_dict() if not audit_df.empty else {},
        },
        "coverage_campus_summary": campus_cov,
        "checks": checks,
        "final_status": "PASS" if all(checks.values()) else "CHECK_FAILED",
    }

    (output_dir / "cleaning_summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    write_validation_report(output_dir, summary, before_df, after_df, flag_df, status_vs_energy_df, coverage_df)

    logger.info(
        "Phase 2 finished (%s): %s rows -> %s valid readings (%.3f%%), %s audit events",
        summary["final_status"],
        f"{summary['output_rows']:,}",
        f"{validity_stats['valid_readings']:,}",
        100.0 * validity_stats["valid_readings"] / summary["output_rows"] if summary["output_rows"] else 0.0,
        f"{len(audit_df):,}",
    )
    return summary


def main() -> None:
    setup_logging()
    ap = argparse.ArgumentParser(description="Phase 2 - Campus Energy Data Quality Assessment & Cleaning")
    ap.add_argument("--input", type=Path, default=C.UNIQUE_READINGS_CSV, help="Path to Phase 1 unique readings CSV")
    ap.add_argument("--processed-dir", type=Path, default=C.PROCESSED_DIR, help="Directory for large cleaned CSVs")
    ap.add_argument("--output-dir", type=Path, default=PHASE2_OUT, help="Directory for Phase 2 quality reports")
    args = ap.parse_args()

    summary = run_phase2_pipeline(
        input_path=args.input,
        processed_dir=args.processed_dir,
        output_dir=args.output_dir,
    )
    print(
        json.dumps(
            {
                "input_rows": summary["input_rows"],
                "output_rows": summary["output_rows"],
                "validity_summary": summary["validity_summary"],
                "audit_summary": summary["audit_summary"],
                "checks": summary["checks"],
                "final_status": summary["final_status"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
