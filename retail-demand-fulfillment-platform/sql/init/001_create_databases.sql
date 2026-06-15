-- Create Schemas
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS warehouse;

-- Data Quality Results Table
CREATE TABLE IF NOT EXISTS staging.data_quality_results (
    check_id SERIAL PRIMARY KEY,
    table_name VARCHAR(100),
    check_name VARCHAR(100),
    status VARCHAR(20),
    failed_count INTEGER,
    checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    details TEXT
);
