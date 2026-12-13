USE campus_energy_db;

-- =====================================================
-- 1. MONTHLY ENERGY CONSUMPTION
-- =====================================================

SELECT
    DATE_FORMAT(reading_date, '%Y-%m') AS month,
    COUNT(*) AS valid_readings,
    ROUND(SUM(energy_kwh), 2) AS total_energy_kwh,
    ROUND(AVG(energy_kwh), 2) AS average_energy_kwh
FROM meter_readings
WHERE is_valid_reading = 1
GROUP BY DATE_FORMAT(reading_date, '%Y-%m')
ORDER BY month;


-- =====================================================
-- 2. BUILDING-WISE ENERGY CONSUMPTION
-- =====================================================

SELECT
    b.building_id,
    b.building_type,
    ROUND(SUM(m.energy_kwh), 2) AS total_energy_kwh,
    COUNT(*) AS valid_readings,
    ROUND(AVG(m.energy_kwh), 2) AS average_energy_kwh
FROM meter_readings m
JOIN building_reference b
    ON m.building_id = b.building_id
WHERE m.is_valid_reading = 1
GROUP BY
    b.building_id,
    b.building_type
ORDER BY total_energy_kwh DESC;


-- =====================================================
-- 3. BUILDING-TYPE ENERGY COMPARISON
-- =====================================================

SELECT
    b.building_type,
    COUNT(DISTINCT b.building_id) AS building_count,
    COUNT(m.meter_reading_id) AS valid_readings,
    ROUND(SUM(m.energy_kwh), 2) AS total_energy_kwh,
    ROUND(AVG(m.energy_kwh), 2) AS average_energy_per_reading
FROM building_reference b
JOIN meter_readings m
    ON b.building_id = m.building_id
WHERE m.is_valid_reading = 1
GROUP BY b.building_type
ORDER BY total_energy_kwh DESC;


-- =====================================================
-- 4. HOURLY ENERGY CONSUMPTION PATTERN
-- =====================================================

SELECT
    reading_hour,
    COUNT(*) AS valid_readings,
    ROUND(SUM(energy_kwh), 2) AS total_energy_kwh,
    ROUND(AVG(energy_kwh), 2) AS average_energy_kwh
FROM meter_readings
WHERE is_valid_reading = 1
GROUP BY reading_hour
ORDER BY reading_hour;


-- =====================================================
-- 5. WEEKDAY VS WEEKEND CONSUMPTION
-- =====================================================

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
ORDER BY day_category;


-- =====================================================
-- 6. Q4 2025 BUILDING ENERGY INTENSITY
-- =====================================================

SELECT
    b.building_id,
    b.building_type,
    b.floor_area_sqm,
    COUNT(*) AS valid_intensity_readings,
    ROUND(SUM(m.energy_kwh), 2) AS total_energy_kwh,
    ROUND(
        SUM(m.energy_kwh) /
        NULLIF(COUNT(*) * b.floor_area_sqm, 0),
        8
    ) AS energy_intensity
FROM meter_readings m
JOIN building_reference b
    ON m.building_id = b.building_id
WHERE m.reading_quarter = '2025Q4'
  AND m.is_valid_for_intensity = 1
GROUP BY
    b.building_id,
    b.building_type,
    b.floor_area_sqm
ORDER BY energy_intensity DESC;

-- =====================================================
-- 7. Q4 2025 PEER-RELATIVE ENERGY INTENSITY
-- =====================================================

WITH building_metrics AS (
    SELECT
        b.building_id,
        b.building_type,
        b.floor_area_sqm,

        COUNT(*) AS valid_reading_hours,

        ROUND(
            COUNT(*) * 100.0 / 2208,
            2
        ) AS coverage_percentage,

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

    ROUND(energy_intensity, 8)
        AS energy_intensity,

    ROUND(median_intensity, 8)
        AS peer_median_intensity,

    ROUND(relative_intensity, 6)
        AS relative_intensity

FROM relative_analysis

ORDER BY relative_intensity DESC

LIMIT 5;