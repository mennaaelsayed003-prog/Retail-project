-- Dimensions
CREATE TABLE IF NOT EXISTS warehouse.dim_customer (
    customer_key SERIAL PRIMARY KEY,
    customer_id VARCHAR(50) UNIQUE,
    customer_name VARCHAR(255),
    segment VARCHAR(50),
    phone_number VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS warehouse.dim_product (
    product_key SERIAL PRIMARY KEY,
    product_id VARCHAR(50) UNIQUE,
    product_name TEXT,
    category VARCHAR(100),
    sub_category VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS warehouse.dim_location (
    location_key SERIAL PRIMARY KEY,
    country VARCHAR(100),
    region VARCHAR(50),
    state VARCHAR(100),
    city VARCHAR(100),
    postal_code VARCHAR(20),
    UNIQUE(country, region, state, city, postal_code)
);

CREATE TABLE IF NOT EXISTS warehouse.dim_warehouse (
    warehouse_key SERIAL PRIMARY KEY,
    warehouse_id VARCHAR(50) UNIQUE,
    warehouse_name VARCHAR(255),
    region VARCHAR(50),
    city VARCHAR(100),
    capacity INT
);

CREATE TABLE IF NOT EXISTS warehouse.dim_ship_mode (
    ship_mode_key SERIAL PRIMARY KEY,
    ship_mode_name VARCHAR(50) UNIQUE
);

CREATE TABLE IF NOT EXISTS warehouse.dim_date (
    date_key INT PRIMARY KEY, -- YYYYMMDD
    full_date DATE UNIQUE,
    day INT,
    month INT,
    year INT,
    quarter INT,
    day_of_week INT,
    is_weekend BOOLEAN
);
