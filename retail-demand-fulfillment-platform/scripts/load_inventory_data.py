"""
Loads generated inventory/warehouse CSV data into staging, then populates warehouse dims/facts.
Ensures dim_date covers both the 2014-2017 order dates AND 2026 inventory dates.
"""
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pandas as pd
from src.utils.db import get_db_connection, get_sqlalchemy_engine
from src.utils.logger import setup_logger
from dotenv import load_dotenv

load_dotenv()
logger = setup_logger("load_inventory_data")

BASE = "data/raw/generated"

def load_csv_to_staging(table, csv_path, schema="staging"):
    logger.info(f"Loading {csv_path} -> {schema}.{table}...")
    df = pd.read_csv(os.path.join(BASE, csv_path))
    engine = get_sqlalchemy_engine()
    df.to_sql(table, engine, schema=schema, if_exists="replace", index=False, method="multi")
    engine.dispose()
    logger.info(f"Loaded {len(df)} rows into {schema}.{table}")

def run_warehouse_reload():
    from src.warehouse.load_dimensions import load_dim_date, load_dimensions
    from src.warehouse.load_facts import load_fact_inventory

    logger.info("Regenerating dim_date (to cover 2026 inventory dates)...")
    load_dim_date()

    logger.info("Reloading dimensions (dim_warehouse will now be populated)...")
    load_dimensions()

    logger.info("Reloading fact_inventory_snapshot...")
    load_fact_inventory()

if __name__ == "__main__":
    load_csv_to_staging("stg_warehouses", "warehouses.csv")
    load_csv_to_staging("stg_inventory", "inventory.csv")
    load_csv_to_staging("stg_warehouse_events", "warehouse_events.csv")
    load_csv_to_staging("stg_pricing_history", "pricing_history.csv")
    run_warehouse_reload()
    logger.info("All inventory/warehouse data loaded.")
