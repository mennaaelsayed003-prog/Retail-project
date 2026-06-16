"""
Direct loader: reads superstore.csv (original 2014-2017 dates), loads into PostgreSQL,
bypasses PySpark entirely. Then triggers warehouse dim/fact loading.
"""
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pandas as pd
from src.utils.db import get_db_connection, get_sqlalchemy_engine
from src.utils.logger import setup_logger
from dotenv import load_dotenv

load_dotenv()
logger = setup_logger("load_superstore_direct")

CSV_PATH = "data/raw/superstore/superstore.csv"

def drop_and_recreate_staging():
    conn = get_db_connection()
    cur = conn.cursor()
    logger.info("Dropping and recreating staging tables...")
    with open("sql/staging/002_create_staging_tables.sql") as f:
        sql = f.read()
    cur.execute(sql)
    conn.commit()
    cur.close()
    conn.close()
    logger.info("Staging tables recreated.")

def load_csv_to_stg_orders():
    logger.info(f"Reading CSV from {CSV_PATH}...")
    df = pd.read_csv(CSV_PATH, dtype={"Postal Code": str}, encoding="latin1")
    df.columns = [c.lower().replace(" ", "_").replace("-", "_") for c in df.columns]
    df["order_date"] = pd.to_datetime(df["order_date"], format="%m/%d/%Y")
    df["ship_date"] = pd.to_datetime(df["ship_date"], format="%m/%d/%Y")
    df["quantity"] = df["quantity"].astype(int)
    df["sales"] = df["sales"].astype(float)
    df["discount"] = df["discount"].astype(float)
    df["profit"] = df["profit"].astype(float)
    df.drop_duplicates(inplace=True)
    logger.info(f"DataFrame: {len(df)} rows, columns: {list(df.columns)}")

    engine = get_sqlalchemy_engine()
    df.to_sql("stg_orders", engine, schema="staging", if_exists="append", index=False, method="multi")
    engine.dispose()
    logger.info("staging.stg_orders loaded successfully.")

def run_warehouse_load():
    logger.info("Loading dimensions...")
    from src.warehouse.load_dimensions import load_dim_date, load_dimensions
    load_dim_date()
    load_dimensions()
    logger.info("Dimensions loaded.")

    logger.info("Loading facts...")
    from src.warehouse.load_facts import load_fact_sales, load_fact_inventory, load_fact_fulfillment
    load_fact_sales()
    load_fact_inventory()
    load_fact_fulfillment()
    logger.info("Facts loaded.")

if __name__ == "__main__":
    drop_and_recreate_staging()
    load_csv_to_stg_orders()
    run_warehouse_load()
    logger.info("All done.")
