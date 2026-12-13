import pandas as pd
import mysql.connector
from getpass import getpass
from pathlib import Path
import math
import sys

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]

CSV_PATH = BASE_DIR / "data" / "processed" / "phase2_cleaned_readings.csv"

BATCH_SIZE = 5000

print("=" * 60)
print("CAMPUS ENERGY ANALYSIS - MYSQL DATA LOADING")
print("=" * 60)


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

password = getpass("Enter MySQL root password: ")

try:
    connection = mysql.connector.connect(
        host="127.0.0.1",
        user="root",
        password=password,
        database="campus_energy_db",
        port=3306
    )

    cursor = connection.cursor()

    print("\nMySQL connection successful!")

except mysql.connector.Error as error:
    print(f"\nDatabase connection failed: {error}")
    sys.exit(1)


# --------------------------------------------------
# LOAD CSV
# --------------------------------------------------

print("\nReading cleaned CSV...")

df = pd.read_csv(CSV_PATH)

print(f"Total records found: {len(df):,}")

if len(df) != 876000:
    raise ValueError("Unexpected CSV row count. Expected 876,000.")

if df["meter_reading_id"].isna().any():
    raise ValueError("Missing meter_reading_id detected.")

if df["meter_reading_id"].duplicated().any():
    raise ValueError("Duplicate meter_reading_id detected.")


# --------------------------------------------------
# BUILDING REFERENCE DATA
# --------------------------------------------------

print("\nPreparing building reference data...")

building_columns = [
    "building_id",
    "building_type",
    "floor_area_sqm"
]

buildings = df[building_columns].drop_duplicates()

if buildings["building_id"].isna().any():
    raise ValueError("Missing building IDs detected.")

if buildings["building_id"].duplicated().any():
    raise ValueError("Inconsistent building reference data detected.")

if len(buildings) != 50:
    raise ValueError(f"Expected 50 buildings, found {len(buildings)}.")

building_insert = """
INSERT INTO building_reference
(building_id, building_type, floor_area_sqm)
VALUES (%s, %s, %s)
"""

building_records = [
    (
        row.building_id,
        row.building_type,
        None if pd.isna(row.floor_area_sqm) else float(row.floor_area_sqm)
    )
    for row in buildings.itertuples(index=False)
]

try:
    cursor.executemany(building_insert, building_records)
    connection.commit()

    print(f"Inserted {len(building_records)} buildings successfully.")

except mysql.connector.Error as error:
    connection.rollback()
    print(f"Building insertion failed: {error}")
    cursor.close()
    connection.close()
    sys.exit(1)


# --------------------------------------------------
# METER READING COLUMNS
# --------------------------------------------------

columns = [
    "source_row_number",
    "record_id",
    "meter_reading_id",
    "building_id",
    "reading_time",
    "reading_date",
    "reading_hour",
    "reading_quarter",
    "energy_kwh",
    "occupancy_count",
    "outdoor_temp_c",
    "meter_status",
    "phase1_category",
    "is_valid_reading",
    "is_valid_for_intensity",
    "is_usable_with_estimated",
    "high_energy_review",
    "needs_review",
    "missing_energy",
    "negative_energy",
    "invalid_energy",
    "meter_status_mismatch",
    "invalid_floor_area",
    "missing_occupancy",
    "invalid_occupancy",
    "missing_temperature",
    "invalid_temperature",
    "invalid_timestamp",
    "non_hourly_timestamp",
    "timestamp_out_of_range",
    "repeated_building_timestamp"
]

insert_sql = """
INSERT INTO meter_readings (
    source_row_number, record_id, meter_reading_id, building_id,
    reading_time, reading_date, reading_hour, reading_quarter,
    energy_kwh, occupancy_count, outdoor_temp_c, meter_status,
    phase1_category, is_valid_reading, is_valid_for_intensity,
    is_usable_with_estimated, high_energy_review, needs_review,
    missing_energy, negative_energy, invalid_energy,
    meter_status_mismatch, invalid_floor_area, missing_occupancy,
    invalid_occupancy, missing_temperature, invalid_temperature,
    invalid_timestamp, non_hourly_timestamp, timestamp_out_of_range,
    repeated_building_timestamp
)
VALUES (
    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
)
"""


# --------------------------------------------------
# DATA CONVERSION
# --------------------------------------------------

def convert_value(value):

    if pd.isna(value):
        return None

    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()

    if hasattr(value, "item"):
        value = value.item()

    if isinstance(value, float) and not math.isfinite(value):
        return None

    return value


# --------------------------------------------------
# BATCH INSERTION
# --------------------------------------------------

print("\nStarting meter reading insertion...")

df = df[columns]

total_records = len(df)
total_batches = math.ceil(total_records / BATCH_SIZE)

inserted_records = 0

try:

    for batch_number, start in enumerate(
        range(0, total_records, BATCH_SIZE), start=1
    ):

        batch = df.iloc[start:start + BATCH_SIZE]

        records = [
            tuple(convert_value(value) for value in row)
            for row in batch.itertuples(index=False, name=None)
        ]

        cursor.executemany(insert_sql, records)

        connection.commit()

        inserted_records += len(records)

        print(
            f"Batch {batch_number}/{total_batches} completed | "
            f"{inserted_records:,}/{total_records:,} records inserted"
        )

    print("\nAll meter readings inserted successfully!")

except Exception as error:

    connection.rollback()

    print(f"\nInsertion failed: {error}")
    print("Previously committed batches may already exist.")
    print("Do not rerun the script until the database is checked.")

    cursor.close()
    connection.close()

    sys.exit(1)


# --------------------------------------------------
# DATABASE VERIFICATION
# --------------------------------------------------

print("\nPerforming database verification...")

cursor.execute("SELECT COUNT(*) FROM building_reference")
building_count = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM meter_readings")
reading_count = cursor.fetchone()[0]

cursor.execute("""
    SELECT COUNT(*)
    FROM meter_readings
    WHERE is_valid_reading = 1
""")

valid_count = cursor.fetchone()[0]

cursor.execute("""
    SELECT ROUND(SUM(energy_kwh), 2)
    FROM meter_readings
    WHERE is_valid_reading = 1
""")

total_energy = cursor.fetchone()[0]

print("\n" + "=" * 60)
print("MYSQL LOADING SUMMARY")
print("=" * 60)

print(f"Buildings loaded:       {building_count:,}")
print(f"Meter readings loaded: {reading_count:,}")
print(f"Valid readings:         {valid_count:,}")
print(f"Valid energy (kWh):     {total_energy}")

print("\nEXPECTED RESULTS")
print("Buildings:              50")
print("Meter readings:         876,000")
print("Valid readings:         861,108")
print("Valid energy:           34,533,570.90 kWh")

if (
    building_count == 50
    and reading_count == 876000
    and valid_count == 861108
    and total_energy is not None
    and abs(float(total_energy) - 34533570.90) <= 0.01
):
    print("\nFINAL STATUS: PASS")
else:
    print("\nFINAL STATUS: CHECK REQUIRED")

cursor.close()
connection.close()

print("\nMySQL connection closed.")