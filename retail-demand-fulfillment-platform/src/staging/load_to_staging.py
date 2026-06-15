import os
from pyspark.sql import functions as F
from src.processing.spark_session import get_spark_session
from src.utils.logger import setup_logger
from src.utils.db import get_db_connection
from dotenv import load_dotenv

load_dotenv()
logger = setup_logger("load_to_staging")

def load_to_staging():
    spark = get_spark_session("LoadToStaging")
    
    url = os.getenv("JDBC_URL")
    properties = {
        "user": os.getenv("POSTGRES_USER"),
        "password": os.getenv("POSTGRES_PASSWORD"),
        "driver": "org.postgresql.Driver"
    }
    
    mappings = {
        "data/processed/orders": "staging.stg_orders",
        "data/processed/inventory": "staging.stg_inventory",
        "data/processed/warehouses": "staging.stg_warehouses",
        "data/processed/warehouse_events": "staging.stg_warehouse_events",
        "data/processed/pricing_history": "staging.stg_pricing_history"
    }

    def drop_table_if_exists(table_name: str):
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(f"DROP TABLE IF EXISTS {table_name}")
        conn.commit()
        cur.close()
        conn.close()

    for path, table in mappings.items():
        if os.path.exists(path):
            logger.info(f"Loading {path} to {table}")
            drop_table_if_exists(table)
            df = spark.read.parquet(path)

            if table == "staging.stg_orders":
                df = df.withColumn("quantity", F.col("quantity").cast("int")) \
                       .withColumn("sales", F.col("sales").cast("double")) \
                       .withColumn("discount", F.col("discount").cast("double")) \
                       .withColumn("profit", F.col("profit").cast("double")) \
                       .withColumn("order_date", F.to_date(F.col("order_date"))) \
                       .withColumn("ship_date", F.to_date(F.col("ship_date")))

            if table == "staging.stg_inventory":
                df = df.withColumn("stock_quantity", F.col("stock_quantity").cast("int")) \
                       .withColumn("reorder_point", F.col("reorder_point").cast("int")) \
                       .withColumn("safety_stock", F.col("safety_stock").cast("int"))

            if table == "staging.stg_warehouse_events":
                df = df.withColumn("quantity", F.col("quantity").cast("int"))

            if table == "staging.stg_pricing_history":
                df = df.withColumn("price", F.col("price").cast("double")) \
                       .withColumn("discount", F.col("discount").cast("double"))

            df.write.jdbc(url=url, table=table, mode="overwrite", properties=properties)
            logger.info(f"Successfully loaded {table}")
        else:
            logger.warning(f"Path {path} not found.")
            
    spark.stop()

if __name__ == "__main__":
    load_to_staging()
