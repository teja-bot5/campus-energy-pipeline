"""Shared settings for every phase. Change paths/column names here, not in each script."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

RAW_CSV = ROOT / "data" / "raw" / "UC01_Campus_Energy_Unclean_888k.csv"
PROCESSED_DIR = ROOT / "data" / "processed"      # big files, gitignored
PHASE1_OUT = ROOT / "outputs" / "phase1"          # small reports, committed

EXPECTED_ROWS = 888_000
CHUNK_SIZE = 100_000

# Key columns (from the Step-by-Step Guide)
ID_COL = "meter_reading_id"
BUILDING_COL = "building_id"
BUILDING_TYPE_COL = "building_type"
FLOOR_AREA_COL = "floor_area_sqm"
STATUS_COL = "meter_status"

# Delivery metadata: describes HOW a row was delivered, not the reading itself.
# Ignored when deciding whether two rows with the same meter_reading_id agree.
DELIVERY_META_COLS = ["record_id", "source_batch"]

# Text values that mean "missing" even though the cell is not empty
NULL_MARKERS = {"", "na", "n/a", "nan", "null", "none", "-", "--", "?", "missing", "unknown"}

# ---- Phase 1 -> Phase 2 contract (do not rename without telling the team) ----
UNIQUE_READINGS_CSV = PROCESSED_DIR / "phase1_unique_readings.csv"
CONFLICT_ROWS_CSV = PROCESSED_DIR / "phase1_conflict_rows.csv"
ROW_RECON_CSV = PROCESSED_DIR / "phase1_row_reconciliation.csv"
