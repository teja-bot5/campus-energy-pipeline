"""
Focused automated unit and edge-case tests for Phase 2 data cleaning.

Every test runs against small temporary fixtures inside a temporary directory
so the real 876k-row dataset outputs are never touched.

Run:  python -m unittest src.phase2_cleaning.test_data_cleaning -v
"""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.phase2_cleaning.data_cleaning import run_phase2_pipeline

COLUMNS = [
    "source_row_number",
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
    "phase1_category",
]


def _make_row(idx: int, **overrides) -> dict:
    """Create one clean baseline reading row that tests can selectively break."""
    base = {
        "source_row_number": str(idx),
        "record_id": f"ROW{idx:09d}",
        "meter_reading_id": f"MR{idx:09d}",
        "building_id": "BLD001",
        "building_type": "Academic",
        "reading_time": f"2024-01-02T{idx % 24:02d}:00:00",
        "floor_area_sqm": "3319",
        "occupancy_count": "12",
        "outdoor_temp_c": "23.5",
        "energy_kwh": "42.50",
        "meter_status": "OK",
        "source_batch": "CAMPUS_2024",
        "phase1_category": "unique_single",
    }
    base.update(overrides)
    return base


class TestPhase2DataCleaning(unittest.TestCase):
    """Verify cleaning rules, quality flags, audit reconciliation, and repeatability."""

    def _run_fixture(self, rows: list[dict], period_start=None, period_end=None):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inp = root / "phase1_unique_readings.csv"
            proc = root / "processed"
            out = root / "outputs"
            pd.DataFrame(rows, columns=COLUMNS).to_csv(inp, index=False, encoding="utf-8")

            summary = run_phase2_pipeline(
                input_path=inp,
                processed_dir=proc,
                output_dir=out,
                period_start=period_start,
                period_end=period_end,
            )
            cleaned = pd.read_csv(
                proc / "phase2_cleaned_readings.csv",
                dtype={"record_id": str, "meter_reading_id": str, "building_id": str, "source_batch": str},
                keep_default_na=True,
            )
            audit = pd.read_csv(proc / "phase2_audit_log.csv")
            rule_reg = pd.read_csv(out / "rule_register.csv")
            coverage = pd.read_csv(out / "coverage_summary.csv")
            return summary, cleaned, audit, rule_reg, coverage

    def test_identifiers_and_leading_zeros_preserved(self):
        rows = [
            _make_row(1, record_id="ROW000000001", meter_reading_id="MR000000001", building_id="BLD001"),
            _make_row(2, record_id="", reading_time="2024-01-02T01:00:00"),
            _make_row(3, meter_reading_id="   ", reading_time="2024-01-02T02:00:00"),
        ]
        summary, cleaned, _, _, _ = self._run_fixture(rows)
        self.assertEqual(summary["output_rows"], 3)
        self.assertEqual(cleaned.loc[0, "record_id"], "ROW000000001")
        self.assertEqual(cleaned.loc[0, "meter_reading_id"], "MR000000001")
        self.assertEqual(cleaned.loc[0, "building_id"], "BLD001")
        self.assertTrue(bool(cleaned.loc[0, "is_valid_reading"]))
        self.assertTrue(bool(cleaned.loc[1, "missing_identifier"]))
        self.assertFalse(bool(cleaned.loc[1, "is_valid_reading"]))
        self.assertTrue(bool(cleaned.loc[2, "missing_identifier"]))
        self.assertFalse(bool(cleaned.loc[2, "is_valid_reading"]))

    def test_text_standardization_and_unknown_category(self):
        rows = [
            _make_row(1, building_type="academic ", reading_time="2024-01-02T00:00:00"),
            _make_row(2, building_type=" administration", reading_time="2024-01-02T01:00:00"),
            _make_row(3, building_type="RECREATION", reading_time="2024-01-02T02:00:00"),
            _make_row(4, building_type="Workshop", reading_time="2024-01-02T03:00:00"),
        ]
        _, cleaned, _, _, _ = self._run_fixture(rows)
        self.assertEqual(cleaned.loc[0, "building_type"], "Academic")
        self.assertEqual(cleaned.loc[1, "building_type"], "Administration")
        self.assertEqual(cleaned.loc[2, "building_type"], "Recreation")
        self.assertEqual(cleaned.loc[3, "building_type"], "Workshop")
        self.assertTrue(bool(cleaned.loc[3, "unknown_building_type"]))
        # Unknown building_type does not automatically discard an otherwise valid kWh reading.
        self.assertTrue(bool(cleaned.loc[3, "is_valid_reading"]))

    def test_timestamp_validation_rules(self):
        rows = [
            _make_row(1, reading_time="2024-01-02T00:00:00"),
            _make_row(2, reading_time="2024-99-99T00:00:00"),
            _make_row(3, reading_time="03/04/2024 10:00:00"),  # ambiguous DD/MM vs MM/DD
            _make_row(4, reading_time="2024-01-02T10:30:00"),  # non-hourly
            _make_row(5, reading_time="2023-12-31T23:00:00"),  # out of range
        ]
        _, cleaned, _, _, _ = self._run_fixture(rows)
        self.assertTrue(bool(cleaned.loc[0, "is_valid_reading"]))
        self.assertTrue(bool(cleaned.loc[1, "invalid_timestamp"]))
        self.assertTrue(bool(cleaned.loc[2, "invalid_timestamp"]))
        self.assertTrue(bool(cleaned.loc[3, "non_hourly_timestamp"]))
        self.assertTrue(bool(cleaned.loc[4, "timestamp_out_of_range"]))
        for idx in (1, 2, 3, 4):
            self.assertFalse(bool(cleaned.loc[idx, "is_valid_reading"]))

    def test_energy_and_meter_status_rules(self):
        rows = [
            _make_row(1, reading_time="2024-01-02T00:00:00", energy_kwh="0", meter_status="OK"),
            _make_row(2, reading_time="2024-01-02T01:00:00", energy_kwh="-5.25", meter_status="OK"),
            _make_row(3, reading_time="2024-01-02T02:00:00", energy_kwh="UNKNOWN", meter_status="OK"),
            _make_row(4, reading_time="2024-01-02T03:00:00", energy_kwh="", meter_status="MISSING"),
            _make_row(5, reading_time="2024-01-02T04:00:00", energy_kwh="abc", meter_status="OK"),
            _make_row(6, reading_time="2024-01-02T05:00:00", energy_kwh="inf", meter_status="OK"),
            _make_row(7, reading_time="2024-01-02T06:00:00", energy_kwh="30.0", meter_status="ESTIMATED"),
            _make_row(8, reading_time="2024-01-02T07:00:00", energy_kwh="30.0", meter_status="FAULTY"),
            _make_row(9, reading_time="2024-01-02T08:00:00", energy_kwh="15.0", meter_status="MISSING"),
            _make_row(10, reading_time="2024-01-02T09:00:00", energy_kwh="15.0", meter_status=""),
        ]
        _, cleaned, _, _, _ = self._run_fixture(rows)

        # Row 1: zero kWh with OK status is a valid reading.
        self.assertEqual(cleaned.loc[0, "energy_kwh"], 0.0)
        self.assertTrue(bool(cleaned.loc[0, "is_valid_reading"]))

        # Row 2: negative energy value preserved in column, flagged invalid and mismatch.
        self.assertAlmostEqual(float(cleaned.loc[1, "energy_kwh"]), -5.25)
        self.assertTrue(bool(cleaned.loc[1, "negative_energy"]))
        self.assertTrue(bool(cleaned.loc[1, "invalid_energy"]))
        self.assertTrue(bool(cleaned.loc[1, "meter_status_mismatch"]))
        self.assertFalse(bool(cleaned.loc[1, "is_valid_reading"]))

        # Row 3: UNKNOWN energy with OK status -> NaN, missing_energy, status mismatch.
        self.assertTrue(pd.isna(cleaned.loc[2, "energy_kwh"]))
        self.assertTrue(bool(cleaned.loc[2, "missing_energy"]))
        self.assertTrue(bool(cleaned.loc[2, "meter_status_mismatch"]))
        self.assertFalse(bool(cleaned.loc[2, "is_valid_reading"]))

        # Row 4: blank energy with MISSING status -> NaN, missing_energy, NO status mismatch.
        self.assertTrue(pd.isna(cleaned.loc[3, "energy_kwh"]))
        self.assertTrue(bool(cleaned.loc[3, "missing_energy"]))
        self.assertFalse(bool(cleaned.loc[3, "meter_status_mismatch"]))
        self.assertFalse(bool(cleaned.loc[3, "is_valid_reading"]))

        # Rows 5 & 6: non-numeric and infinite energy -> NaN, invalid_energy.
        for idx in (4, 5):
            self.assertTrue(pd.isna(cleaned.loc[idx, "energy_kwh"]))
            self.assertTrue(bool(cleaned.loc[idx, "invalid_energy"]))
            self.assertFalse(bool(cleaned.loc[idx, "is_valid_reading"]))

        # Row 7: ESTIMATED -> excluded from strict is_valid_reading, included in is_usable_with_estimated.
        self.assertTrue(bool(cleaned.loc[6, "is_estimated_reading"]))
        self.assertFalse(bool(cleaned.loc[6, "is_valid_reading"]))
        self.assertTrue(bool(cleaned.loc[6, "is_usable_with_estimated"]))

        # Row 8: unknown status -> preserved and flagged.
        self.assertEqual(cleaned.loc[7, "meter_status"], "FAULTY")
        self.assertTrue(bool(cleaned.loc[7, "unknown_meter_status"]))
        self.assertFalse(bool(cleaned.loc[7, "is_valid_reading"]))

        # Row 9: MISSING status with numeric energy -> mismatch.
        self.assertTrue(bool(cleaned.loc[8, "meter_status_mismatch"]))
        self.assertFalse(bool(cleaned.loc[8, "is_valid_reading"]))

        # Row 10: empty meter_status -> missing_meter_status.
        self.assertTrue(bool(cleaned.loc[9, "missing_meter_status"]))
        self.assertFalse(bool(cleaned.loc[9, "is_valid_reading"]))

    def test_supporting_fields_and_floor_area(self):
        rows = [
            _make_row(1, reading_time="2024-01-02T00:00:00", occupancy_count="0", outdoor_temp_c="-4.5"),
            _make_row(2, reading_time="2024-01-02T01:00:00", occupancy_count="-2", outdoor_temp_c="N/A"),
            _make_row(3, reading_time="2024-01-02T02:00:00", occupancy_count="12.5", outdoor_temp_c="95.0"),
            _make_row(4, reading_time="2024-01-02T03:00:00", occupancy_count="", outdoor_temp_c="inf"),
            _make_row(5, building_id="BLD002", floor_area_sqm="0", reading_time="2024-01-02T00:00:00"),
            _make_row(6, building_id="BLD003", floor_area_sqm="4000", reading_time="2024-01-02T00:00:00"),
            _make_row(7, building_id="BLD003", floor_area_sqm="4500", reading_time="2024-01-02T01:00:00"),
        ]
        _, cleaned, _, _, _ = self._run_fixture(rows)

        # Row 1: zero occupancy and negative winter temperature (-4.5 C) are both valid.
        self.assertEqual(cleaned.loc[0, "occupancy_count"], 0)
        self.assertAlmostEqual(float(cleaned.loc[0, "outdoor_temp_c"]), -4.5)
        self.assertFalse(bool(cleaned.loc[0, "invalid_occupancy"]))
        self.assertFalse(bool(cleaned.loc[0, "invalid_temperature"]))
        self.assertTrue(bool(cleaned.loc[0, "is_valid_reading"]))

        # Row 2: negative occupancy and N/A temperature do NOT invalidate the kWh reading.
        self.assertTrue(bool(cleaned.loc[1, "invalid_occupancy"]))
        self.assertTrue(bool(cleaned.loc[1, "missing_temperature"]))
        self.assertTrue(bool(cleaned.loc[1, "is_valid_reading"]))

        # Row 3: fractional occupancy is preserved unrounded and flagged; 95 C flagged.
        self.assertAlmostEqual(float(cleaned.loc[2, "occupancy_count"]), 12.5)
        self.assertTrue(bool(cleaned.loc[2, "invalid_occupancy"]))
        self.assertTrue(bool(cleaned.loc[2, "invalid_temperature"]))
        self.assertTrue(bool(cleaned.loc[2, "is_valid_reading"]))

        # Row 4: infinite temperature converted to NaN and flagged.
        self.assertTrue(pd.isna(cleaned.loc[3, "outdoor_temp_c"]))
        self.assertTrue(bool(cleaned.loc[3, "invalid_temperature"]))

        # Rows 5-7: zero floor area and inconsistent floor area per building flagged invalid for intensity.
        self.assertTrue(bool(cleaned.loc[4, "invalid_floor_area"]))
        self.assertFalse(bool(cleaned.loc[4, "is_valid_for_intensity"]))
        self.assertTrue(bool(cleaned.loc[5, "invalid_floor_area"]))
        self.assertTrue(bool(cleaned.loc[6, "invalid_floor_area"]))
        self.assertFalse(bool(cleaned.loc[5, "is_valid_for_intensity"]))

    def test_duplicate_and_building_hour_collision_detection(self):
        rows = [
            _make_row(1, meter_reading_id="MR000000100", reading_time="2024-01-02T00:00:00"),
            _make_row(2, meter_reading_id="MR000000100", reading_time="2024-01-02T00:00:00"),
            _make_row(3, meter_reading_id="MR000000101", building_id="BLD002", reading_time="2024-01-02T01:00:00"),
            _make_row(4, meter_reading_id="MR000000102", building_id="BLD002", reading_time="2024-01-02T01:00:00"),
        ]
        summary, cleaned, _, _, _ = self._run_fixture(rows)
        self.assertEqual(summary["output_rows"], 4)  # no rows deleted
        self.assertTrue(bool(cleaned.loc[0, "duplicate_reading"]))
        self.assertTrue(bool(cleaned.loc[1, "duplicate_reading"]))
        self.assertTrue(bool(cleaned.loc[2, "repeated_building_timestamp"]))
        self.assertTrue(bool(cleaned.loc[3, "repeated_building_timestamp"]))
        self.assertFalse(bool(cleaned.loc[0, "is_valid_reading"]))
        self.assertFalse(bool(cleaned.loc[2, "is_valid_reading"]))

    def test_outlier_screening_and_group_threshold(self):
        rows = []
        # Building BLD001 at hour 10: 35 days (n >= 30) with one extreme peak.
        for day in range(1, 36):
            ts = pd.Timestamp("2024-01-02 10:00:00") + pd.Timedelta(days=day - 1)
            val = "999.0" if day == 35 else "20.0"
            rows.append(_make_row(day, building_id="BLD001", reading_time=ts.strftime("%Y-%m-%dT%H:%M:%S"), energy_kwh=val))
        # Building BLD002 at hour 10: only 10 days (n < 30), should NOT flag high_energy_review.
        for i in range(1, 11):
            ts = pd.Timestamp("2024-01-02 10:00:00") + pd.Timedelta(days=i - 1)
            val = "999.0" if i == 10 else "20.0"
            rows.append(
                _make_row(100 + i, building_id="BLD002", reading_time=ts.strftime("%Y-%m-%dT%H:%M:%S"), energy_kwh=val)
            )

        _, cleaned, audit, rule_reg, _ = self._run_fixture(rows)
        bld1_peak = cleaned[(cleaned["building_id"] == "BLD001") & (cleaned["energy_kwh"] == 999.0)].iloc[0]
        bld2_peak = cleaned[(cleaned["building_id"] == "BLD002") & (cleaned["energy_kwh"] == 999.0)].iloc[0]

        self.assertTrue(bool(bld1_peak["high_energy_review"]))
        self.assertTrue(bool(bld1_peak["is_valid_reading"]))  # outliers remain valid pending review
        self.assertFalse(bool(bld2_peak["high_energy_review"]))  # skipped because n < 30
        self.assertEqual(int(rule_reg["matched_records"].sum()), len(audit))

    def test_coverage_uses_expected_calendar_denominator(self):
        # 24-hour window (2024-01-02 00:00 to 23:00), but only 12 rows delivered (10 valid + 2 invalid).
        rows = []
        for hr in range(12):
            status = "MISSING" if hr >= 10 else "OK"
            kwh = "" if hr >= 10 else "25.0"
            rows.append(
                _make_row(
                    hr + 1,
                    reading_time=f"2024-01-02T{hr:02d}:00:00",
                    energy_kwh=kwh,
                    meter_status=status,
                )
            )
        _, _, _, _, coverage = self._run_fixture(
            rows,
            period_start=pd.Timestamp("2024-01-02 00:00:00"),
            period_end=pd.Timestamp("2024-01-02 23:00:00"),
        )
        bld = coverage[(coverage["period"] == "FULL_PERIOD") & (coverage["building_id"] == "BLD001")].iloc[0]
        self.assertEqual(int(bld["coverage_numerator"]), 10)
        self.assertEqual(int(bld["coverage_denominator"]), 24)
        self.assertEqual(int(bld["missing_slot_count"]), 12)
        self.assertAlmostEqual(float(bld["coverage_pct"]), round(100.0 * 10 / 24, 4))

    def test_pipeline_repeatability(self):
        rows = [
            _make_row(1, building_type="academic ", reading_time="2024-01-02T00:00:00"),
            _make_row(2, energy_kwh="-3.0", reading_time="2024-01-02T01:00:00"),
            _make_row(3, energy_kwh="", meter_status="MISSING", reading_time="2024-01-02T02:00:00"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inp = root / "phase1_unique_readings.csv"
            proc = root / "processed"
            out = root / "outputs"
            pd.DataFrame(rows, columns=COLUMNS).to_csv(inp, index=False, encoding="utf-8")

            run_phase2_pipeline(input_path=inp, processed_dir=proc, output_dir=out)
            h1_clean = hashlib.sha256((proc / "phase2_cleaned_readings.csv").read_bytes()).hexdigest()
            h1_audit = hashlib.sha256((proc / "phase2_audit_log.csv").read_bytes()).hexdigest()
            h1_rule = hashlib.sha256((out / "rule_register.csv").read_bytes()).hexdigest()

            run_phase2_pipeline(input_path=inp, processed_dir=proc, output_dir=out)
            h2_clean = hashlib.sha256((proc / "phase2_cleaned_readings.csv").read_bytes()).hexdigest()
            h2_audit = hashlib.sha256((proc / "phase2_audit_log.csv").read_bytes()).hexdigest()
            h2_rule = hashlib.sha256((out / "rule_register.csv").read_bytes()).hexdigest()

            self.assertEqual(h1_clean, h2_clean)
            self.assertEqual(h1_audit, h2_audit)
            self.assertEqual(h1_rule, h2_rule)

    def test_before_report_missing_occupancy_not_counted_as_invalid(self):
        rows = [
            _make_row(1, reading_time="2024-01-02T00:00:00", occupancy_count=""),
            _make_row(2, reading_time="2024-01-02T01:00:00", occupancy_count="0"),
            _make_row(3, reading_time="2024-01-02T02:00:00", occupancy_count="-2.5"),
            _make_row(4, reading_time="2024-01-02T03:00:00", occupancy_count="12.5"),
            _make_row(5, reading_time="2024-01-02T04:00:00", occupancy_count="-3"),
            _make_row(6, reading_time="2024-01-02T05:00:00", occupancy_count="abc"),
            _make_row(7, reading_time="2024-01-02T06:00:00", occupancy_count="inf"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inp = root / "phase1_unique_readings.csv"
            proc = root / "processed"
            out = root / "outputs"
            pd.DataFrame(rows, columns=COLUMNS).to_csv(inp, index=False, encoding="utf-8")

            run_phase2_pipeline(input_path=inp, processed_dir=proc, output_dir=out)
            before_df = pd.read_csv(out / "data_quality_before.csv")
            occ = before_df[before_df["column"] == "occupancy_count"].iloc[0]

            # Only row 1 is missing; rows 3-7 are invalid (each counted once, not double-counted).
            self.assertEqual(int(occ["missing_total"]), 1)
            self.assertEqual(int(occ["zero_count"]), 1)
            self.assertEqual(int(occ["invalid_format_or_value_count"]), 5)

    def test_after_report_supporting_fields_combined_issue_count(self):
        rows = [
            _make_row(1, reading_time="2024-01-02T00:00:00", occupancy_count="", outdoor_temp_c="22.0"),
            _make_row(2, reading_time="2024-01-02T01:00:00", occupancy_count="-2", outdoor_temp_c="N/A"),
            _make_row(3, reading_time="2024-01-02T02:00:00", occupancy_count="15", outdoor_temp_c="95.0"),
            _make_row(4, reading_time="2024-01-02T03:00:00", occupancy_count="20", outdoor_temp_c="24.0"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inp = root / "phase1_unique_readings.csv"
            proc = root / "processed"
            out = root / "outputs"
            pd.DataFrame(rows, columns=COLUMNS).to_csv(inp, index=False, encoding="utf-8")

            run_phase2_pipeline(input_path=inp, processed_dir=proc, output_dir=out)
            after_df = pd.read_csv(out / "data_quality_after.csv")
            cleaned = pd.read_csv(proc / "phase2_cleaned_readings.csv")

            occ = after_df[after_df["column"] == "occupancy_count"].iloc[0]
            temp = after_df[after_df["column"] == "outdoor_temp_c"].iloc[0]

            self.assertEqual(int(occ["null_count"]), 1)
            self.assertEqual(int(occ["invalid_value_count"]), 1)
            self.assertEqual(int(occ["flagged_issue_count"]), 2)

            self.assertEqual(int(temp["null_count"]), 1)
            self.assertEqual(int(temp["invalid_value_count"]), 1)
            self.assertEqual(int(temp["flagged_issue_count"]), 2)

            # Row 1 only misses occupancy, so its electricity reading stays valid.
            self.assertTrue(bool(cleaned.loc[0, "is_valid_reading"]))

    def test_needs_review_logic_and_description_consistency(self):
        rows = []
        # 30 normal baseline rows at hour 10 for BLD001 so outlier detection can run on row 31.
        for day in range(1, 31):
            ts = pd.Timestamp("2024-01-02 10:00:00") + pd.Timedelta(days=day - 1)
            rows.append(_make_row(day, reading_time=ts.strftime("%Y-%m-%dT%H:%M:%S"), energy_kwh="20.0"))

        rows.extend(
            [
                _make_row(31, reading_time="2024-02-01T10:00:00", energy_kwh="999.0"),  # high outlier
                _make_row(32, reading_time="2024-02-02T00:00:00", occupancy_count=""),  # missing occupancy only
                _make_row(33, reading_time="2024-02-02T01:00:00", outdoor_temp_c="N/A"),  # missing temperature only
                _make_row(34, reading_time="2024-02-02T02:00:00", energy_kwh="-4.0"),  # negative energy
                _make_row(35, reading_time="2024-02-02T03:00:00", energy_kwh="", meter_status="MISSING"),
                _make_row(36, reading_time="2024-02-02T04:00:00", energy_kwh="25.0", meter_status="ESTIMATED"),
            ]
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inp = root / "phase1_unique_readings.csv"
            proc = root / "processed"
            out = root / "outputs"
            pd.DataFrame(rows, columns=COLUMNS).to_csv(inp, index=False, encoding="utf-8")

            run_phase2_pipeline(input_path=inp, processed_dir=proc, output_dir=out)
            cleaned = pd.read_csv(proc / "phase2_cleaned_readings.csv")
            flag_df = pd.read_csv(out / "quality_flag_summary.csv")

            by_sr = cleaned.set_index("source_row_number")
            self.assertTrue(bool(by_sr.loc[31, "is_valid_reading"]))
            self.assertTrue(bool(by_sr.loc[31, "high_energy_review"]))
            self.assertTrue(bool(by_sr.loc[31, "needs_review"]))

            # Missing occupancy or temperature alone keeps reading valid and does not trigger needs_review.
            self.assertTrue(bool(by_sr.loc[32, "is_valid_reading"]))
            self.assertFalse(bool(by_sr.loc[32, "needs_review"]))
            self.assertTrue(bool(by_sr.loc[33, "is_valid_reading"]))
            self.assertFalse(bool(by_sr.loc[33, "needs_review"]))

            # Negative, missing, and estimated readings all trigger review and are excluded from valid readings.
            for sr in (34, 35, 36):
                self.assertFalse(bool(by_sr.loc[sr, "is_valid_reading"]))
                self.assertTrue(bool(by_sr.loc[sr, "needs_review"]))

            desc = flag_df.loc[flag_df["flag_name"] == "needs_review", "meaning"].iloc[0]
            self.assertIn("Missing occupancy or missing temperature alone does not trigger needs_review", desc)

    def test_report_paths_are_portable(self):
        rows = [_make_row(1, reading_time="2024-01-02T00:00:00")]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inp = root / "phase1_unique_readings.csv"
            proc = root / "processed"
            out = root / "outputs"
            pd.DataFrame(rows, columns=COLUMNS).to_csv(inp, index=False, encoding="utf-8")

            run_phase2_pipeline(input_path=inp, processed_dir=proc, output_dir=out)
            summary_text = (out / "cleaning_summary.json").read_text(encoding="utf-8")
            report_text = (out / "validation_report.md").read_text(encoding="utf-8")
            summary_json = json.loads(summary_text)

            for key in ("input_file", "cleaned_output_file", "audit_output_file"):
                self.assertNotIn(":\\", summary_json[key])
                self.assertFalse(Path(summary_json[key]).is_absolute())
            self.assertNotIn(":\\", report_text)


if __name__ == "__main__":
    unittest.main()
