USE campus_energy_db;

-- =====================================================
-- 1. OVERALL DATASET SUMMARY
-- =====================================================

SELECT
    COUNT(*) AS total_readings,
    COUNT(DISTINCT meter_reading_id) AS unique_readings,
    COUNT(DISTINCT building_id) AS total_buildings,
    SUM(is_valid_reading = 1) AS valid_readings,
    SUM(is_valid_reading = 0) AS invalid_readings
FROM meter_readings;


-- =====================================================
-- 2. VALID VS INVALID READINGS
-- =====================================================

SELECT
    CASE
        WHEN is_valid_reading = 1 THEN 'Valid'
        ELSE 'Invalid'
    END AS reading_category,
    COUNT(*) AS reading_count,
    ROUND(
        COUNT(*) * 100.0 / (SELECT COUNT(*) FROM meter_readings),
        2
    ) AS percentage
FROM meter_readings
GROUP BY is_valid_reading;


-- =====================================================
-- 3. MISSING ENERGY READINGS
-- =====================================================

SELECT
    COUNT(*) AS missing_energy_records
FROM meter_readings
WHERE missing_energy = 1;


-- =====================================================
-- 4. NEGATIVE ENERGY READINGS
-- =====================================================

SELECT
    COUNT(*) AS negative_energy_records
FROM meter_readings
WHERE negative_energy = 1;


-- =====================================================
-- 5. INVALID ENERGY READINGS
-- =====================================================

SELECT
    COUNT(*) AS invalid_energy_records
FROM meter_readings
WHERE invalid_energy = 1;


-- =====================================================
-- 6. METER STATUS MISMATCHES
-- =====================================================

SELECT
    COUNT(*) AS meter_status_mismatch_records
FROM meter_readings
WHERE meter_status_mismatch = 1;


-- =====================================================
-- 7. ESTIMATED READINGS
-- =====================================================

SELECT
    COUNT(*) AS estimated_readings
FROM meter_readings
WHERE is_usable_with_estimated = 1
  AND is_valid_reading = 0;


-- =====================================================
-- 8. RECORDS REQUIRING REVIEW
-- =====================================================

SELECT
    COUNT(*) AS records_needing_review
FROM meter_readings
WHERE needs_review = 1;


-- =====================================================
-- 9. HIGH ENERGY REVIEW RECORDS
-- =====================================================

SELECT
    COUNT(*) AS high_energy_review_records
FROM meter_readings
WHERE high_energy_review = 1;


-- =====================================================
-- 10. BUILDING-WISE DATA QUALITY
-- =====================================================

SELECT
    b.building_id,
    b.building_type,
    COUNT(m.meter_reading_id) AS total_readings,
    SUM(m.is_valid_reading = 1) AS valid_readings,
    SUM(m.is_valid_reading = 0) AS invalid_readings,
    ROUND(
        SUM(m.is_valid_reading = 1) * 100.0 /
        NULLIF(COUNT(m.meter_reading_id), 0),
        2
    ) AS valid_reading_percentage
FROM building_reference b
LEFT JOIN meter_readings m
    ON b.building_id = m.building_id
GROUP BY
    b.building_id,
    b.building_type
ORDER BY
    valid_reading_percentage DESC;


-- =====================================================
-- 11. BUILDING-WISE REVIEW SUMMARY
-- =====================================================

SELECT
    building_id,
    COUNT(*) AS total_readings,
    SUM(needs_review = 1) AS records_needing_review,
    SUM(high_energy_review = 1) AS high_energy_records
FROM meter_readings
GROUP BY building_id
ORDER BY records_needing_review DESC;
