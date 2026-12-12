"""
Phase 1 - Data understanding and duplicate handling (Member 1)

What it does
  1. Records the source file's size, SHA-256 checksum and header (file is never modified).
  2. Reads the CSV in chunks as raw text (no type conversion, nothing auto-turned into NaN).
  3. Profiles every column: empty cells, null markers ("NA", "null", "-"...), extra whitespace,
     category spellings.
  4. Finds repeated meter_reading_id values ACROSS THE FULL FILE (not per chunk) and puts
     every received row into exactly one category:

       unique_single           id appears once                          -> accepted
       (record_id / source_batch are delivery metadata and are ignored in these comparisons)
       exact_repeat_kept       first copy of an identical repeat group  -> accepted
       exact_repeat_dropped    later identical copies                   -> not counted again
       format_variant_kept     first copy; copies differ only in spaces/letter case -> accepted
       format_variant_dropped  later copies of such a group             -> not counted again
       conflict_unresolved     copies disagree on real values           -> kept visible, NOT accepted
       missing_id              meter_reading_id empty / null marker     -> not accepted

  5. Writes the Phase 2 inputs (data/processed/) and the reports (outputs/phase1/).

Run:  python -m src.phase1_ingestion.ingest_and_reconcile [--csv path/to/file.csv]
"""
import argparse
import hashlib
import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from src.common import config as C

CAT_COLS_MAX_DISTINCT = 60   # a column with <= this many distinct values is profiled as a category


# ---------------------------------------------------------------- helpers
def file_fingerprint(path: Path) -> dict:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    stat = path.stat()
    return {
        "file_name": path.name,
        "file_size_bytes": stat.st_size,
        "sha256": h.hexdigest(),
        "file_modified_utc": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
    }


def read_chunks(path: Path):
    """CSV-aware reader that keeps every value exactly as text."""
    return pd.read_csv(path, dtype=str, keep_default_na=False, na_filter=False,
                       chunksize=C.CHUNK_SIZE, encoding="utf-8-sig")


def is_null_marker(s: pd.Series) -> pd.Series:
    return s.str.strip().str.lower().isin(C.NULL_MARKERS)


def find_time_col(columns):
    for key in ("timestamp", "datetime", "reading_time", "time", "date"):
        for c in columns:
            if key in c.lower():
                return c
    return None


# ---------------------------------------------------------------- pass 1
def pass1(path: Path):
    keys, profile, cat_counts = [], {}, {}
    header, first_record, last_record = None, None, None
    cat_candidates, time_col = None, None
    offset = 0

    for chunk in read_chunks(path):
        if header is None:
            header = list(chunk.columns)
            if C.ID_COL not in header:
                sys.exit(f"ERROR: '{C.ID_COL}' column not found. Header = {header}")
            first_record = chunk.iloc[0].to_dict()
            cat_candidates = [c for c in header
                              if chunk[c].str.strip().nunique() <= CAT_COLS_MAX_DISTINCT and c != C.ID_COL]
            for c in (C.BUILDING_TYPE_COL, C.STATUS_COL):
                if c in header and c not in cat_candidates:
                    cat_candidates.append(c)
            time_col = find_time_col(header)
            profile = {c: dict(empty=0, null_marker=0, untrimmed=0) for c in header}

        n = len(chunk)
        last_record = chunk.iloc[-1].to_dict()

        for c in header:
            s = chunk[c]
            empty = s.eq("")
            profile[c]["empty"] += int(empty.sum())
            profile[c]["null_marker"] += int((is_null_marker(s) & ~empty).sum())
            profile[c]["untrimmed"] += int((s != s.str.strip()).sum())
        for c in cat_candidates:
            vc = chunk[c].value_counts()
            acc = cat_counts.setdefault(c, {})
            for v, k in vc.items():
                acc[v] = acc.get(v, 0) + int(k)

        content = chunk.drop(columns=[c for c in C.DELIVERY_META_COLS if c in chunk.columns])
        norm = content.apply(lambda col: col.str.strip().str.lower())
        k = pd.DataFrame({
            "source_row_number": range(offset + 1, offset + n + 1),   # 1 = first data row
            "raw_id": chunk[C.ID_COL].values,
            "row_hash": pd.util.hash_pandas_object(content, index=False).values,
            "norm_hash": pd.util.hash_pandas_object(norm, index=False).values,
        })
        if C.BUILDING_COL in header and time_col:
            k["building_hour"] = (chunk[C.BUILDING_COL].str.strip() + "|" + chunk[time_col].str.strip()).values
        keys.append(k)
        offset += n

    keys = pd.concat(keys, ignore_index=True)
    return keys, header, profile, cat_counts, first_record, last_record, time_col


# ---------------------------------------------------------------- classification
def classify(keys: pd.DataFrame) -> pd.DataFrame:
    keys["id"] = keys["raw_id"].str.strip()
    missing = keys["raw_id"].str.strip().str.lower().isin(C.NULL_MARKERS)

    g = keys[~missing].groupby("id")
    keys.loc[~missing, "group_size"] = g["row_hash"].transform("size")
    keys.loc[~missing, "distinct_raw"] = g["row_hash"].transform("nunique")
    keys.loc[~missing, "distinct_norm"] = g["norm_hash"].transform("nunique")
    keys.loc[~missing, "first_row"] = g["source_row_number"].transform("min")
    is_first = keys["source_row_number"] == keys["first_row"]

    cat = pd.Series("missing_id", index=keys.index)
    ok = ~missing
    single = ok & (keys["group_size"] == 1)
    exact = ok & (keys["group_size"] > 1) & (keys["distinct_raw"] == 1)
    fmt = ok & (keys["group_size"] > 1) & (keys["distinct_raw"] > 1) & (keys["distinct_norm"] == 1)
    conflict = ok & (keys["distinct_norm"] > 1)

    cat[single] = "unique_single"
    cat[exact & is_first] = "exact_repeat_kept"
    cat[exact & ~is_first] = "exact_repeat_dropped"
    cat[fmt & is_first] = "format_variant_kept"
    cat[fmt & ~is_first] = "format_variant_dropped"
    cat[conflict] = "conflict_unresolved"
    keys["category"] = cat
    keys["accepted"] = cat.isin(["unique_single", "exact_repeat_kept", "format_variant_kept"])
    return keys


# ---------------------------------------------------------------- pass 2
def pass2(path: Path, keys: pd.DataFrame, middle_row: int):
    C.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for p in (C.UNIQUE_READINGS_CSV, C.CONFLICT_ROWS_CSV):
        p.unlink(missing_ok=True)
    conflict_frames, middle_record, offset = [], None, 0
    cat = keys["category"].values

    for chunk in read_chunks(path):
        n = len(chunk)
        chunk.insert(0, "source_row_number", range(offset + 1, offset + n + 1))
        chunk["phase1_category"] = cat[offset:offset + n]
        if offset < middle_row <= offset + n:
            middle_record = chunk.iloc[middle_row - offset - 1].drop(
                ["source_row_number", "phase1_category"]).to_dict()

        acc = chunk[chunk["phase1_category"].isin(
            ["unique_single", "exact_repeat_kept", "format_variant_kept"])]
        acc.to_csv(C.UNIQUE_READINGS_CSV, mode="a", index=False,
                   header=not C.UNIQUE_READINGS_CSV.exists())
        conf = chunk[chunk["phase1_category"] == "conflict_unresolved"]
        if len(conf):
            conflict_frames.append(conf)
        offset += n

    conflicts = pd.concat(conflict_frames) if conflict_frames else pd.DataFrame()
    conflicts.to_csv(C.CONFLICT_ROWS_CSV, index=False)
    return middle_record, conflicts


def differing_columns(conflicts: pd.DataFrame, header) -> dict:
    out = {}
    if conflicts.empty:
        return out
    tmp = conflicts.copy()
    tmp["_id"] = tmp[C.ID_COL].str.strip()
    for rid, grp in tmp.groupby("_id"):
        out[rid] = ";".join(c for c in header if c != C.ID_COL and c not in C.DELIVERY_META_COLS
                            and grp[c].str.strip().str.lower().nunique() > 1)
    return out


# ---------------------------------------------------------------- reports
def write_reports(fp, header, profile, cat_counts, records, keys, conflicts, time_col, received, started):
    out = C.PHASE1_OUT
    out.mkdir(parents=True, exist_ok=True)
    cats = keys["category"].value_counts()
    order = ["unique_single", "exact_repeat_kept", "exact_repeat_dropped", "format_variant_kept",
             "format_variant_dropped", "conflict_unresolved", "missing_id"]
    counts = {c: int(cats.get(c, 0)) for c in order}

    # 1. row-count summary (mutually exclusive, must add up to received)
    rc = pd.DataFrame({"category": order, "rows": [counts[c] for c in order]})
    rc["accepted_as_reading"] = rc["category"].isin(
        ["unique_single", "exact_repeat_kept", "format_variant_kept"])
    rc.loc[len(rc)] = ["TOTAL_RECEIVED", int(rc["rows"].sum()), None]
    rc.to_csv(out / "row_count_summary.csv", index=False)

    # 2. duplicate groups
    dk = keys[keys["group_size"] > 1]
    diff = differing_columns(conflicts, header)
    groups = (dk.groupby("id")
                .agg(rows=("source_row_number", "size"),
                     distinct_versions=("norm_hash", "nunique"),
                     kept_source_row=("first_row", "first"),
                     group_type=("category", lambda s: "conflict" if (s == "conflict_unresolved").any()
                                 else ("format_variant" if s.str.startswith("format").any() else "exact")))
                .reset_index().rename(columns={"id": C.ID_COL}))
    groups.loc[groups["group_type"] == "conflict", "kept_source_row"] = None
    groups["kept_source_row"] = groups["kept_source_row"].astype("Int64")
    groups["differing_columns"] = groups[C.ID_COL].map(diff).fillna("")
    groups.to_csv(out / "duplicate_groups.csv", index=False)

    # 3. row-level reconciliation (big -> data/processed)
    keys[["source_row_number", "raw_id", "category", "accepted", "group_size"]].to_csv(
        C.ROW_RECON_CSV, index=False)

    # 4. column profile + category spellings
    prof = pd.DataFrame([{"column": c, **v, "received": received} for c, v in profile.items()])
    prof["missing_total"] = prof["empty"] + prof["null_marker"]
    prof["missing_pct"] = (100 * prof["missing_total"] / received).round(3)
    prof.to_csv(out / "column_profile.csv", index=False)
    rows = [{"column": c, "raw_value": v, "rows": k}
            for c, d in cat_counts.items() for v, k in sorted(d.items(), key=lambda x: -x[1])]
    pd.DataFrame(rows).to_csv(out / "category_values_raw.csv", index=False)

    # 5. building-hour check on accepted readings
    bh_dupes = 0
    if "building_hour" in keys:
        acc = keys[keys["accepted"]]
        bh = acc.groupby("building_hour")["id"].nunique()
        bh = bh[bh > 1]
        bh_dupes = int(len(bh))
        bh.rename("distinct_reading_ids").reset_index().to_csv(out / "building_hour_collisions.csv", index=False)

    accepted = counts["unique_single"] + counts["exact_repeat_kept"] + counts["format_variant_kept"]
    checks = {
        "received_equals_expected": received == C.EXPECTED_ROWS,
        "categories_add_up_to_received": sum(counts.values()) == received,
        "accepted_ids_are_unique": bool(keys.loc[keys["accepted"], "id"].is_unique),
    }
    summary = {
        "run_id": started.strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6],
        "run_started_utc": started.isoformat(),
        "run_finished_utc": datetime.now(timezone.utc).isoformat(),
        "source": fp,
        "header": header,
        "timestamp_column_detected": time_col,
        "delivery_metadata_ignored_in_comparison": C.DELIVERY_META_COLS,
        "received_rows": received,
        "expected_rows": C.EXPECTED_ROWS,
        "distinct_meter_reading_ids": int(keys.loc[keys["category"] != "missing_id", "id"].nunique()),
        "row_categories": counts,
        "accepted_unique_readings": accepted,
        "conflict_ids_unresolved": int(groups["group_type"].eq("conflict").sum()),
        "building_hour_collisions_among_accepted": bh_dupes,
        "checks": checks,
        "final_status": "PASS" if all(checks.values()) else "CHECK_FAILED",
    }
    (out / "run_summary.json").write_text(json.dumps(summary, indent=2, default=str))

    # 6. human-readable overview
    def rec(r):
        return "\n".join(f"| {k} | `{v}` |" for k, v in (r or {}).items())
    md = [
        "# Phase 1 - Dataset overview", "",
        f"- File: `{fp['file_name']}`  ({fp['file_size_bytes']:,} bytes)",
        f"- SHA-256: `{fp['sha256']}`",
        f"- Run: `{summary['run_id']}`  status **{summary['final_status']}**",
        f"- Received data rows: **{received:,}** (expected {C.EXPECTED_ROWS:,})",
        f"- Distinct meter_reading_id: {summary['distinct_meter_reading_ids']:,}",
        f"- Accepted unique readings passed to Phase 2: **{accepted:,}**", "",
        "## Row accounting (each received row counted once)", "",
        "| Category | Rows |", "|---|---|",
        *[f"| {c} | {counts[c]:,} |" for c in order],
        f"| **Total** | **{sum(counts.values()):,}** |", "",
        "## Columns", "", "| Column | Empty | Null markers | Untrimmed |", "|---|---|---|---|",
        *[f"| {c} | {v['empty']:,} | {v['null_marker']:,} | {v['untrimmed']:,} |" for c, v in profile.items()],
        "", "## First record", "| Field | Raw value |", "|---|---|", rec(records[0]),
        "", "## Middle record", "| Field | Raw value |", "|---|---|", rec(records[1]),
        "", "## Last record", "| Field | Raw value |", "|---|---|", rec(records[2]), "",
    ]
    (out / "dataset_overview.md").write_text("\n".join(md))
    return summary


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", type=Path, default=C.RAW_CSV)
    path = ap.parse_args().csv
    if not path.exists():
        sys.exit(f"ERROR: {path} not found. Put the raw CSV in data/raw/ (see README).")

    started = datetime.now(timezone.utc)
    print("1/4 fingerprinting source ...")
    fp = file_fingerprint(path)
    print("2/4 pass 1: profiling + keys ...")
    keys, header, profile, cat_counts, first, last, time_col = pass1(path)
    received = len(keys)
    print(f"    received rows = {received:,}")
    print("3/4 classifying repeated deliveries across full file ...")
    keys = classify(keys)
    print("4/4 pass 2: writing outputs ...")
    middle, conflicts = pass2(path, keys, (received + 1) // 2)
    s = write_reports(fp, header, profile, cat_counts, (first, middle, last),
                      keys, conflicts, time_col, received, started)

    print(json.dumps({k: s[k] for k in ("received_rows", "row_categories",
                                         "accepted_unique_readings", "checks", "final_status")}, indent=2))
    # read-back check: the published file must have the header + accepted row count
    back = pd.read_csv(C.UNIQUE_READINGS_CSV, dtype=str, usecols=["source_row_number"])
    assert len(back) == s["accepted_unique_readings"], "read-back row count mismatch"
    print(f"read-back OK: {len(back):,} rows in {C.UNIQUE_READINGS_CSV.name}")


if __name__ == "__main__":
    main()
