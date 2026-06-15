-- Facts
CREATE TABLE IF NOT EXISTS warehouse.fact_sales (
    sales_key SERIAL PRIMARY KEY,
    order_id VARCHAR(50), -- DJ
    date_key INT REFERENCES warehouse.dim_date(date_key),
    customer_key INT REFERENCES warehouse.dim_customer(customer_key),
    product_key INT REFERENCES warehouse.dim_product(product_key),
    location_key INT REFERENCES warehouse.dim_location(location_key),
    ship_mode_key INT REFERENCES warehouse.dim_ship_mode(ship_mode_key),
    sales DECIMAL(18, 2),
    quantity INT,
    discount DECIMAL(5, 2),
    profit DECIMAL(18, 2)
);

CREATE TABLE IF NOT EXISTS warehouse.fact_inventory_snapshot (
    snapshot_key SERIAL PRIMARY KEY,
    date_key INT REFERENCES warehouse.dim_date(date_key),
    product_key INT REFERENCES warehouse.dim_product(product_key),
    warehouse_key INT REFERENCES warehouse.dim_warehouse(warehouse_key),
    stock_quantity INT,
    reorder_point INT,
    safety_stock INT
);

CREATE TABLE IF NOT EXISTS warehouse.fact_warehouse_events (
    event_key SERIAL PRIMARY KEY,
    date_key INT REFERENCES warehouse.dim_date(date_key),
    product_key INT REFERENCES warehouse.dim_product(product_key),
    warehouse_key INT REFERENCES warehouse.dim_warehouse(warehouse_key),
    event_type VARCHAR(50),
    quantity INT,
    source_order_id VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS warehouse.fact_fulfillment (
    fulfillment_key SERIAL PRIMARY KEY,
    order_id VARCHAR(50),
    order_date_key INT REFERENCES warehouse.dim_date(date_key),
    ship_date_key INT REFERENCES warehouse.dim_date(date_key),
    delivery_days INT,
    ship_mode_key INT REFERENCES warehouse.dim_ship_mode(ship_mode_key),
    location_key INT REFERENCES warehouse.dim_location(location_key),
    fulfillment_status VARCHAR(50)
);
