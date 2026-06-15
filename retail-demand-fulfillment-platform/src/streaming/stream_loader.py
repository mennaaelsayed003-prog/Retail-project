import os
import glob
from src.streaming.watermark_manager import WatermarkManager
from src.utils.db import get_db_connection
from src.utils.logger import setup_logger
from psycopg2.extras import execute_values
import pandas as pd

logger = setup_logger("stream_loader")

PROCESSED_STREAMING_DIR = os.path.join(os.path.abspath(os.getcwd()), "data", "processed", "streaming")


class StreamLoader:
    def __init__(self, watermark_manager=None):
        self.wm = watermark_manager or WatermarkManager()

    def get_unloaded_batches(self):
        """Find processed batches not yet loaded to staging."""
        pattern = os.path.join(PROCESSED_STREAMING_DIR, "batch_*")
        all_batches = sorted(glob.glob(pattern))

        unloaded = []
        for batch_dir in all_batches:
            batch_name = os.path.basename(batch_dir)
            source_key = f"loaded:{batch_name}"
            wm = self.wm.get_watermark(source_key)
            if not wm:
                unloaded.append({
                    "batch_name": batch_name,
                    "batch_dir": batch_dir,
                    "source_key": source_key,
                })
        return unloaded

    def load_orders_batch(self, batch_dir, conn):
        """Load orders parquet to staging.stg_orders."""
        orders_path = os.path.join(batch_dir, "*.parquet")
        files = glob.glob(orders_path)
        if not files:
            logger.warning(f"No parquet files in {batch_dir}")
            return 0

        df = pd.read_parquet(batch_dir)
        if df.empty:
            return 0

        columns = df.columns.tolist()
        values = [tuple(row) for row in df[columns].itertuples(index=False, name=None)]

        insert_sql = f"""
            INSERT INTO staging.stg_orders ({', '.join(columns)})
            VALUES %s
            ON CONFLICT DO NOTHING
        """
        cursor = conn.cursor()
        execute_values(cursor, insert_sql, values)
        conn.commit()
        cursor.close()
        logger.info(f"Loaded {len(values)} streaming orders to staging")
        return len(values)

    def load_incremental_dimensions(self, conn):
        """Upsert new dimension entries from staging data."""
        cursor = conn.cursor()

        dim_queries = [
            ("warehouse.dim_customer", """
                INSERT INTO warehouse.dim_customer (customer_id, customer_name, segment)
                SELECT DISTINCT customer_id, customer_name, segment
                FROM staging.stg_orders
                ON CONFLICT (customer_id) DO UPDATE SET
                    customer_name = EXCLUDED.customer_name,
                    segment = EXCLUDED.segment
            """),
            ("warehouse.dim_product", """
                INSERT INTO warehouse.dim_product (product_id, product_name, category, sub_category)
                SELECT product_id, product_name, category, sub_category FROM (
                    SELECT DISTINCT ON (product_id) product_id, product_name, category, sub_category
                    FROM staging.stg_orders
                    WHERE product_id IS NOT NULL
                    ORDER BY product_id, row_id DESC
                ) subq
                ON CONFLICT (product_id) DO UPDATE SET
                    product_name = EXCLUDED.product_name,
                    category = EXCLUDED.category,
                    sub_category = EXCLUDED.sub_category
            """),
            ("warehouse.dim_location", """
                INSERT INTO warehouse.dim_location (country, region, state, city, postal_code)
                SELECT DISTINCT country, region, state, city, postal_code::text
                FROM staging.stg_orders
                ON CONFLICT (country, region, state, city, postal_code) DO NOTHING
            """),
            ("warehouse.dim_ship_mode", """
                INSERT INTO warehouse.dim_ship_mode (ship_mode_name)
                SELECT DISTINCT ship_mode
                FROM staging.stg_orders
                ON CONFLICT (ship_mode_name) DO NOTHING
            """),
            ("warehouse.dim_warehouse", """
                INSERT INTO warehouse.dim_warehouse (warehouse_id, warehouse_name, region, city, capacity)
                SELECT DISTINCT warehouse_id, warehouse_name, region, city, capacity
                FROM staging.stg_warehouses
                ON CONFLICT (warehouse_id) DO UPDATE SET
                    warehouse_name = EXCLUDED.warehouse_name,
                    region = EXCLUDED.region,
                    city = EXCLUDED.city,
                    capacity = EXCLUDED.capacity
            """),
        ]

        for table, query in dim_queries:
            try:
                cursor.execute(query)
                conn.commit()
                logger.info(f"Upserted {table}")
            except Exception as e:
                conn.rollback()
                logger.warning(f"Skipping {table} upsert: {e}")

        cursor.close()

    def load_incremental_facts(self, conn):
        """Append new fact records from staging."""
        cursor = conn.cursor()

        fact_queries = [
            ("warehouse.fact_sales", """
                INSERT INTO warehouse.fact_sales (order_id, date_key, customer_key, product_key, location_key, ship_mode_key, sales, quantity, discount, profit)
                SELECT o.order_id, d.date_key, c.customer_key, p.product_key, l.location_key, s.ship_mode_key,
                       o.sales, o.quantity, o.discount, o.profit
                FROM staging.stg_orders o
                JOIN warehouse.dim_date d ON o.order_date = d.full_date
                JOIN warehouse.dim_customer c ON o.customer_id = c.customer_id
                JOIN warehouse.dim_product p ON o.product_id = p.product_id
                JOIN warehouse.dim_location l ON o.country = l.country AND o.region = l.region
                    AND o.state = l.state AND o.city = l.city AND o.postal_code::text = l.postal_code
                JOIN warehouse.dim_ship_mode s ON o.ship_mode = s.ship_mode_name
                WHERE o.order_id NOT IN (SELECT order_id FROM warehouse.fact_sales WHERE order_id IS NOT NULL)
            """),
            ("warehouse.fact_fulfillment", """
                INSERT INTO warehouse.fact_fulfillment (order_id, order_date_key, ship_date_key, delivery_days, ship_mode_key, location_key, fulfillment_status)
                SELECT o.order_id, d1.date_key, d2.date_key, (o.ship_date - o.order_date),
                       s.ship_mode_key, l.location_key,
                       CASE WHEN (o.ship_date - o.order_date) > 4 THEN 'LATE' ELSE 'ON-TIME' END
                FROM staging.stg_orders o
                JOIN warehouse.dim_date d1 ON o.order_date = d1.full_date
                JOIN warehouse.dim_date d2 ON o.ship_date = d2.full_date
                JOIN warehouse.dim_ship_mode s ON o.ship_mode = s.ship_mode_name
                JOIN warehouse.dim_location l ON o.country = l.country AND o.region = l.region
                    AND o.state = l.state AND o.city = l.city AND o.postal_code::text = l.postal_code
                WHERE o.order_id NOT IN (SELECT order_id FROM warehouse.fact_fulfillment WHERE order_id IS NOT NULL)
            """),
        ]

        for table, query in fact_queries:
            try:
                cursor.execute(query)
                conn.commit()
                logger.info(f"Loaded incremental {table}")
            except Exception as e:
                conn.rollback()
                logger.warning(f"Skipping {table} incremental load: {e}")

        cursor.close()

    def load_all(self):
        """Load all unloaded batches to staging + warehouse."""
        unloaded = self.get_unloaded_batches()
        if not unloaded:
            logger.info("No unloaded batches found")
            return 0

        conn = get_db_connection()
        total = 0
        try:
            for batch in unloaded:
                logger.info(f"Loading batch {batch['batch_name']} to staging")
                count = self.load_orders_batch(batch["batch_dir"], conn)
                total += count

                self.wm.set_watermark(batch["source_key"], "", count, batch["batch_dir"])

            self.load_incremental_dimensions(conn)
            self.load_incremental_facts(conn)
        finally:
            conn.close()

        logger.info(f"Loaded {total} total streaming records")
        return total
