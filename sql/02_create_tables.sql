USE campus_energy_db;

-- 1. Building Reference Table
CREATE TABLE IF NOT EXISTS building_reference (
    building_id VARCHAR(30) PRIMARY KEY,
    building_type VARCHAR(50),
    floor_area_sqm DECIMAL(12,2)
);

-- 2. Meter Readings Table
CREATE TABLE IF NOT EXISTS meter_readings (
    source_row_number INT,
    record_id VARCHAR(100),
    meter_reading_id VARCHAR(100) PRIMARY KEY,
    building_id VARCHAR(30),
    reading_time DATETIME,
    reading_date DATE,
    reading_hour TINYINT,
    reading_quarter VARCHAR(10),

    energy_kwh DECIMAL(14,4),
    occupancy_count INT,
    outdoor_temp_c DECIMAL(8,2),
    meter_status VARCHAR(50),

    phase1_category VARCHAR(50),

    is_valid_reading BOOLEAN,
    is_valid_for_intensity BOOLEAN,
    is_usable_with_estimated BOOLEAN,
    high_energy_review BOOLEAN,
    needs_review BOOLEAN,

    missing_energy BOOLEAN,
    negative_energy BOOLEAN,
    invalid_energy BOOLEAN,
    meter_status_mismatch BOOLEAN,
    invalid_floor_area BOOLEAN,
    missing_occupancy BOOLEAN,
    invalid_occupancy BOOLEAN,
    missing_temperature BOOLEAN,
    invalid_temperature BOOLEAN,

    invalid_timestamp BOOLEAN,
    non_hourly_timestamp BOOLEAN,
    timestamp_out_of_range BOOLEAN,
    repeated_building_timestamp BOOLEAN,

    INDEX idx_building_id (building_id),
    INDEX idx_reading_time (reading_time),
    INDEX idx_valid_reading (is_valid_reading),

    CONSTRAINT fk_meter_building
        FOREIGN KEY (building_id)
        REFERENCES building_reference(building_id)
);