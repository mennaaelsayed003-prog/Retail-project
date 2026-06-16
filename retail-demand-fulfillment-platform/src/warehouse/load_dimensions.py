import os
from src.utils.db import get_db_connection
from src.utils.logger import setup_logger
import pandas as pd
from psycopg2.extras import execute_values

logger = setup_logger("load_dimensions")

def insert_dataframe_on_conflict(df, table_name, schema, unique_columns):
    if df.empty:
        logger.info("No rows to load for %s.%s", schema, table_name)
        return

    df = df.drop_duplicates(subset=unique_columns)
    columns = df.columns.tolist()
    values = [tuple(row) for row in df[columns].itertuples(index=False, name=None)]
    conflict_cols = ", ".join(unique_columns)
    insert_sql = f"INSERT INTO {schema}.{table_name} ({', '.join(columns)}) VALUES %s ON CONFLICT ({conflict_cols}) DO NOTHING"

    conn = get_db_connection()
    cursor = conn.cursor()
    execute_values(cursor, insert_sql, values)
    conn.commit()
    cursor.close()
    conn.close()
    logger.info("Loaded %s rows into %s.%s (duplicates ignored)", len(values), schema, table_name)


def ensure_warehouse_schema_and_tables():
    conn = get_db_connection()
    cursor = conn.cursor()
    logger.info("Ensuring warehouse schema and dimension tables exist...")
    cursor.execute("CREATE SCHEMA IF NOT EXISTS warehouse")

    ddl_paths = [
        os.path.join(os.path.abspath(os.getcwd()), "sql", "warehouse", "002_create_dimensions.sql"),
        os.path.join(os.path.abspath(os.getcwd()), "sql", "warehouse", "003_create_facts.sql")
    ]

    for ddl_path in ddl_paths:
        if os.path.exists(ddl_path):
            with open(ddl_path, "r", encoding="utf-8") as ddl_file:
                statements = ddl_file.read().split(";")
                for statement in statements:
                    statement = statement.strip()
                    if statement:
                        cursor.execute(statement)
        elif os.path.basename(ddl_path) == "002_create_dimensions.sql":
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS warehouse.dim_date (
                    date_key INT PRIMARY KEY,
                    full_date DATE UNIQUE,
                    day INT,
                    month INT,
                    year INT,
                    quarter INT,
                    day_of_week INT,
                    is_weekend BOOLEAN
                )
            """)
        # If 003_create_facts.sql is missing, facts will be created later by a separate SQL file or migration.

    conn.commit()
    cursor.close()
    conn.close()


def load_dim_date():
    ensure_warehouse_schema_and_tables()
    conn = get_db_connection()
    cursor = conn.cursor()
    logger.info("Generating dim_date...")
    
    # Generate dates to cover the source data range
    sql = """
    WITH order_bounds AS (
      SELECT
        MIN(order_date) AS min_order_date,
        MAX(order_date) AS max_order_date,
        MIN(ship_date) AS min_ship_date,
        MAX(ship_date) AS max_ship_date
      FROM staging.stg_orders
    ), inventory_bounds AS (
      SELECT
        MIN(last_updated::date) AS min_inventory_date,
        MAX(last_updated::date) AS max_inventory_date
      FROM staging.stg_inventory
    ), date_bounds AS (
      SELECT
        LEAST(
          COALESCE(min_order_date, '2100-01-01'::date),
          COALESCE(min_ship_date, '2100-01-01'::date),
          COALESCE(min_inventory_date, '2100-01-01'::date)
        ) AS min_date,
        GREATEST(
          COALESCE(max_order_date, '1900-01-01'::date),
          COALESCE(max_ship_date, '1900-01-01'::date),
          COALESCE(max_inventory_date, '1900-01-01'::date)
        ) AS max_date
      FROM order_bounds, inventory_bounds
    )
    INSERT INTO warehouse.dim_date (date_key, full_date, day, month, year, quarter, day_of_week, is_weekend)
    SELECT 
        to_char(d, 'YYYYMMDD')::INT as date_key,
        d::date as full_date,
        extract(day from d) as day,
        extract(month from d) as month,
        extract(year from d) as year,
        extract(quarter from d) as quarter,
        extract(dow from d) as day_of_week,
        CASE WHEN extract(dow from d) IN (0, 6) THEN TRUE ELSE FALSE END as is_weekend
    FROM generate_series(
      (SELECT COALESCE(min_date, '2025-01-01'::date) FROM date_bounds),
      (SELECT COALESCE(max_date, '2026-12-31'::date) FROM date_bounds),
      '1 day'::interval
    ) d
    ON CONFLICT (date_key) DO NOTHING;
    """
    cursor.execute(sql)
    conn.commit()
    cursor.close()
    conn.close()

def load_dimensions():
    ensure_warehouse_schema_and_tables()
    load_dim_date()
    conn = get_db_connection()
    
    # dim_customer
    logger.info("Loading dim_customer...")
    df_cust = pd.read_sql("SELECT DISTINCT customer_id, customer_name, segment FROM staging.stg_orders", conn)
    insert_dataframe_on_conflict(df_cust, 'dim_customer', 'warehouse', ['customer_id'])

    # dim_product
    logger.info("Loading dim_product...")
    df_prod = pd.read_sql("SELECT DISTINCT product_id, product_name, category, sub_category FROM staging.stg_orders", conn)
    insert_dataframe_on_conflict(df_prod, 'dim_product', 'warehouse', ['product_id'])

    # dim_location
    logger.info("Loading dim_location...")
    df_loc = pd.read_sql("SELECT DISTINCT country, region, state, city, postal_code::text AS postal_code FROM staging.stg_orders", conn)
    insert_dataframe_on_conflict(df_loc, 'dim_location', 'warehouse', ['country', 'region', 'state', 'city', 'postal_code'])

    # dim_warehouse
    logger.info("Loading dim_warehouse...")
    df_wh = pd.read_sql("SELECT DISTINCT warehouse_id, warehouse_name, region, city, capacity FROM staging.stg_warehouses", conn)
    insert_dataframe_on_conflict(df_wh, 'dim_warehouse', 'warehouse', ['warehouse_id'])

    # dim_ship_mode
    logger.info("Loading dim_ship_mode...")
    df_sm = pd.read_sql("SELECT DISTINCT ship_mode as ship_mode_name FROM staging.stg_orders", conn)
    insert_dataframe_on_conflict(df_sm, 'dim_ship_mode', 'warehouse', ['ship_mode_name'])

    conn.close()

if __name__ == "__main__":
    load_dim_date()
    # Using try-except or ON CONFLICT logic in real app, here we assume clean load for demo
    try:
        load_dimensions()
    except Exception as e:
        logger.warning(f"Dimension load warning (might be duplicates): {e}")
