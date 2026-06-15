from src.utils.db import get_db_connection, get_sqlalchemy_engine
from src.utils.logger import setup_logger
import pandas as pd

logger = setup_logger("load_facts")

def load_fact_sales():
    conn = get_db_connection()
    logger.info("Loading fact_sales...")
    sql = """
    INSERT INTO warehouse.fact_sales (order_id, date_key, customer_key, product_key, location_key, ship_mode_key, sales, quantity, discount, profit)
    SELECT 
        o.order_id,
        d.date_key,
        c.customer_key,
        p.product_key,
        l.location_key,
        s.ship_mode_key,
        o.sales,
        o.quantity,
        o.discount,
        o.profit
    FROM staging.stg_orders o
    JOIN warehouse.dim_date d ON o.order_date = d.full_date
    JOIN warehouse.dim_customer c ON o.customer_id = c.customer_id
    JOIN warehouse.dim_product p ON o.product_id = p.product_id
    JOIN warehouse.dim_location l ON o.country = l.country AND o.region = l.region AND o.state = l.state AND o.city = l.city AND o.postal_code::text = l.postal_code
    JOIN warehouse.dim_ship_mode s ON o.ship_mode = s.ship_mode_name;
    """
    cursor = conn.cursor()
    cursor.execute(sql)
    conn.commit()
    cursor.close()
    conn.close()

def load_fact_inventory():
    conn = get_db_connection()
    logger.info("Loading fact_inventory_snapshot...")
    sql = """
    INSERT INTO warehouse.fact_inventory_snapshot (date_key, product_key, warehouse_key, stock_quantity, reorder_point, safety_stock)
    SELECT 
        d.date_key,
        p.product_key,
        w.warehouse_key,
        i.stock_quantity,
        i.reorder_point,
        i.safety_stock
    FROM staging.stg_inventory i
    JOIN warehouse.dim_date d ON i.last_updated::date = d.full_date
    JOIN warehouse.dim_product p ON i.product_id = p.product_id
    JOIN warehouse.dim_warehouse w ON i.warehouse_id = w.warehouse_id;
    """
    cursor = conn.cursor()
    cursor.execute(sql)
    conn.commit()
    cursor.close()
    conn.close()

def load_fact_fulfillment():
    conn = get_db_connection()
    logger.info("Loading fact_fulfillment...")
    sql = """
    INSERT INTO warehouse.fact_fulfillment (order_id, order_date_key, ship_date_key, delivery_days, ship_mode_key, location_key, fulfillment_status)
    SELECT 
        o.order_id,
        d1.date_key as order_date_key,
        d2.date_key as ship_date_key,
        (o.ship_date - o.order_date) as delivery_days,
        s.ship_mode_key,
        l.location_key,
        CASE WHEN (o.ship_date - o.order_date) > 4 THEN 'LATE' ELSE 'ON-TIME' END as fulfillment_status
    FROM staging.stg_orders o
    JOIN warehouse.dim_date d1 ON o.order_date = d1.full_date
    JOIN warehouse.dim_date d2 ON o.ship_date = d2.full_date
    JOIN warehouse.dim_ship_mode s ON o.ship_mode = s.ship_mode_name
    JOIN warehouse.dim_location l ON o.country = l.country AND o.region = l.region AND o.state = l.state AND o.city = l.city AND o.postal_code::text = l.postal_code;
    """
    cursor = conn.cursor()
    cursor.execute(sql)
    conn.commit()
    cursor.close()
    conn.close()

if __name__ == "__main__":
    load_fact_sales()
    load_fact_inventory()
    load_fact_fulfillment()
