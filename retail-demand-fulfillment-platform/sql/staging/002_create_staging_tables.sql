-- Staging Tables
DROP TABLE IF EXISTS staging.stg_orders;
CREATE TABLE staging.stg_orders (
    row_id INT,
    order_id VARCHAR(50),
    order_date DATE,
    ship_date DATE,
    ship_mode VARCHAR(50),
    customer_id VARCHAR(50),
    customer_name VARCHAR(255),
    segment VARCHAR(50),
    country VARCHAR(100),
    city VARCHAR(100),
    state VARCHAR(100),
    postal_code VARCHAR(20),
    region VARCHAR(50),
    product_id VARCHAR(50),
    category VARCHAR(100),
    sub_category VARCHAR(100),
    product_name TEXT,
    sales DECIMAL(18, 2),
    quantity INT,
    discount DECIMAL(5, 2),
    profit DECIMAL(18, 2),
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

DROP TABLE IF EXISTS staging.stg_inventory; -- byoly el order arb ykhls wala la
CREATE TABLE staging.stg_inventory (
    inventory_id VARCHAR(50),
    product_id VARCHAR(50),
    warehouse_id VARCHAR(50),
    stock_quantity INT,
    reorder_point INT,
    safety_stock INT,
    last_updated TIMESTAMP
);

DROP TABLE IF EXISTS staging.stg_warehouses; -- elmakhzan
CREATE TABLE staging.stg_warehouses (
    warehouse_id VARCHAR(50),
    warehouse_name VARCHAR(255),
    region VARCHAR(50),
    city VARCHAR(100),
    capacity INT,
    created_at TIMESTAMP
);

DROP TABLE IF EXISTS staging.stg_warehouse_events;
CREATE TABLE staging.stg_warehouse_events (
    event_id VARCHAR(50),
    product_id VARCHAR(50),
    warehouse_id VARCHAR(50),
    event_type VARCHAR(50),
    quantity INT,
    event_timestamp TIMESTAMP,
    source_order_id VARCHAR(50),
    notes TEXT
);

DROP TABLE IF EXISTS staging.stg_pricing_history;
CREATE TABLE staging.stg_pricing_history (
    pricing_id VARCHAR(50),
    product_id VARCHAR(50),
    price DECIMAL(18, 2),
    discount DECIMAL(5, 2),
    effective_from TIMESTAMP,
    effective_to TIMESTAMP,
    is_current BOOLEAN
);
