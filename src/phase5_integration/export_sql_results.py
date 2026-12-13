import pandas as pd
import mysql.connector
from getpass import getpass
from pathlib import Path
import sys

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]
OUTPUT_DIR = BASE_DIR / "outputs" / "phase5"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 65)
print("CAMPUS ENERGY ANALYSIS - SQL RESULTS EXPORT")
print("=" * 65)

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

    print("\nMySQL connection successful!")

except mysql.connector.Error as error:
    print(f"\nDatabase connection failed: {error}")
    sys.exit(1)


# --------------------------------------------------
# EXPORT FUNCTION
# --------------------------------------------------

def export_query(cursor, query, filename):

    cursor.execute(query)

    columns = [column[0] for column in cursor.description]
    rows = cursor.fetchall()

    df = pd.DataFrame(rows, columns=columns)

    output_path = OUTPUT_DIR / filename
    df.to_csv(output_path, index=False)

    print(f"PASS: {filename} ({len(df):,} rows)")

    return df


# --------------------------------------------------
# SQL QUERIES
# --------------------------------------------------

queries = {

    "sql_data_quality_summary.csv": """
        SELECT
            COUNT(*) AS total_readings,
            COUNT(DISTINCT meter_reading_id) AS unique_readings,
            COUNT(DISTINCT building_id) AS total_buildings,

            SUM(is_valid_reading = 1) AS valid_readings,
            SUM(is_valid_reading = 0) AS invalid_readings,

            ROUND(
                SUM(is_valid_reading = 1) * 100.0 / COUNT(*), 2
            ) AS valid_percentage,

            SUM(missing_energy = 1) AS missing_energy,
            SUM(negative_energy = 1) AS negative_energy,
            SUM(invalid_energy = 1) AS invalid_energy,
            SUM(meter_status_mismatch = 1) AS meter_status_mismatches,

            SUM(needs_review = 1) AS records_needing_review,
            SUM(high_energy_review = 1) AS high_energy_review_records

        FROM meter_readings
    """,

    "sql_monthly_consumption.csv": """
        SELECT
            DATE_FORMAT(reading_date, '%Y-%m') AS month,

            SUM(is_valid_reading = 1) AS valid_readings,

            ROUND(SUM(
                CASE WHEN is_valid_reading = 1
                THEN energy_kwh ELSE 0 END
            ), 2) AS total_energy_kwh,

            ROUND(AVG(
                CASE WHEN is_valid_reading = 1
                THEN energy_kwh END
            ), 2) AS average_energy_kwh

        FROM meter_readings
        GROUP BY DATE_FORMAT(reading_date, '%Y-%m')
        ORDER BY month
    """,

    "sql_building_consumption.csv": """
        SELECT
            m.building_id,
            b.building_type,

            ROUND(SUM(m.energy_kwh), 2) AS total_energy_kwh,

            COUNT(*) AS valid_readings,

            ROUND(AVG(m.energy_kwh), 2) AS average_energy_kwh

        FROM meter_readings m
        JOIN building_reference b
            ON m.building_id = b.building_id

        WHERE m.is_valid_reading = 1

        GROUP BY m.building_id, b.building_type
        ORDER BY total_energy_kwh DESC
    """,

    "sql_building_type_consumption.csv": """
        SELECT
            b.building_type,

            COUNT(DISTINCT m.building_id) AS building_count,

            COUNT(*) AS valid_readings,

            ROUND(SUM(m.energy_kwh), 2) AS total_energy_kwh,

            ROUND(AVG(m.energy_kwh), 2)
                AS average_energy_per_reading

        FROM meter_readings m
        JOIN building_reference b
            ON m.building_id = b.building_id

        WHERE m.is_valid_reading = 1

        GROUP BY b.building_type
        ORDER BY total_energy_kwh DESC
    """,

    "sql_hourly_consumption.csv": """
        SELECT
            reading_hour,

            COUNT(*) AS valid_readings,

            ROUND(SUM(energy_kwh), 2) AS total_energy_kwh,

            ROUND(AVG(energy_kwh), 2) AS average_energy_kwh

        FROM meter_readings

        WHERE is_valid_reading = 1

        GROUP BY reading_hour
        ORDER BY reading_hour
    """,

    "sql_weekday_weekend.csv": """
        SELECT
            CASE
                WHEN DAYOFWEEK(reading_date) IN (1, 7)
                THEN 'Weekend'
                ELSE 'Weekday'
            END AS day_category,

            COUNT(*) AS valid_readings,

            ROUND(SUM(energy_kwh), 2) AS total_energy_kwh,

            ROUND(AVG(energy_kwh), 2) AS average_energy_kwh

        FROM meter_readings

        WHERE is_valid_reading = 1

        GROUP BY day_category
        ORDER BY day_category
    """,

    "sql_peer_relative_intensity.csv": """
        WITH building_metrics AS (
            SELECT
                b.building_id,
                b.building_type,
                b.floor_area_sqm,

                COUNT(*) AS valid_reading_hours,

                ROUND(COUNT(*) * 100.0 / 2208, 2)
                    AS coverage_percentage,

                SUM(m.energy_kwh) AS total_energy_kwh,

                SUM(m.energy_kwh) /
                    NULLIF(COUNT(*) * b.floor_area_sqm, 0)
                    AS energy_intensity

            FROM meter_readings m

            JOIN building_reference b
                ON m.building_id = b.building_id

            WHERE m.reading_quarter = '2025Q4'
              AND m.is_valid_for_intensity = 1

            GROUP BY
                b.building_id,
                b.building_type,
                b.floor_area_sqm
        ),

        ranked_intensity AS (
            SELECT
                building_type,
                energy_intensity,

                ROW_NUMBER() OVER (
                    PARTITION BY building_type
                    ORDER BY energy_intensity
                ) AS row_num,

                COUNT(*) OVER (
                    PARTITION BY building_type
                ) AS group_count

            FROM building_metrics
        ),

        peer_medians AS (
            SELECT
                building_type,

                AVG(
                    CASE
                        WHEN row_num IN (
                            FLOOR((group_count + 1) / 2),
                            FLOOR((group_count + 2) / 2)
                        )
                        THEN energy_intensity
                    END
                ) AS median_intensity

            FROM ranked_intensity
            GROUP BY building_type
        ),

        relative_analysis AS (
            SELECT
                bm.*,
                pm.median_intensity,

                bm.energy_intensity /
                    NULLIF(pm.median_intensity, 0)
                    AS relative_intensity

            FROM building_metrics bm

            JOIN peer_medians pm
                ON bm.building_type = pm.building_type

            WHERE bm.coverage_percentage >= 90
        )

        SELECT
            building_id,
            building_type,
            valid_reading_hours,
            coverage_percentage,

            ROUND(energy_intensity, 8) AS energy_intensity,

            ROUND(median_intensity, 8)
                AS peer_median_intensity,

            ROUND(relative_intensity, 6)
                AS relative_intensity

        FROM relative_analysis

        ORDER BY relative_intensity DESC
        LIMIT 5
    """
}


# --------------------------------------------------
# EXECUTE AND EXPORT
# --------------------------------------------------

try:

    cursor = connection.cursor()

    print("\nStarting SQL exports...\n")

    exported_data = {}

    for filename, query in queries.items():

        df = export_query(cursor, query, filename)
        exported_data[filename] = df

    # --------------------------------------------------
    # FINAL VALIDATION
    # --------------------------------------------------

    print("\n" + "=" * 65)
    print("EXPORT VALIDATION")
    print("=" * 65)

    quality = exported_data["sql_data_quality_summary.csv"]

    monthly = exported_data["sql_monthly_consumption.csv"]

    peer = exported_data["sql_peer_relative_intensity.csv"]

    total_energy = monthly["total_energy_kwh"].sum()
    valid_readings = quality.loc[0, "valid_readings"]

    print(f"Monthly records: {len(monthly)}")
    print(f"Peer-relative shortlist: {len(peer)}")
    print(f"Valid readings: {valid_readings:,}")
    print(f"Total energy: {total_energy:,.2f} kWh")

    if int(valid_readings) != 861108:
        raise ValueError("Valid reading count does not match expected value.")

    if abs(float(total_energy) - 34533570.90) > 0.01:
        raise ValueError("Total energy does not match expected value.")

    if len(monthly) != 24:
        raise ValueError("Expected 24 monthly records.")

    if len(peer) != 5:
        raise ValueError("Expected five shortlist buildings.")

    expected_top_five = [
        "BLD041",
        "BLD007",
        "BLD019",
        "BLD033",
        "BLD050"
    ]

    actual_top_five = peer["building_id"].tolist()

    if actual_top_five != expected_top_five:
        raise ValueError("Peer-relative shortlist does not match Phase 4.")

    print("\nALL EXPORT VALIDATION CHECKS PASSED!")
    print(f"\nOutput directory: {OUTPUT_DIR}")

except Exception as error:

    print(f"\nEXPORT FAILED: {error}")
    raise

finally:

    if "cursor" in locals():
        cursor.close()

    if "connection" in locals() and connection.is_connected():
        connection.close()

    print("\nMySQL connection closed.")