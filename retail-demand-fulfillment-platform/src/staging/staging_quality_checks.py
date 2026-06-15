from src.utils.db import get_db_connection
from src.utils.logger import setup_logger
import pandas as pd

logger = setup_logger("data_quality")

def run_quality_checks():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    checks = [
        {
            "name": "Null Order IDs",
            "table": "staging.stg_orders",
            "sql": "SELECT count(*) FROM staging.stg_orders WHERE order_id IS NULL"
        },
        {
            "name": "Invalid Quantity",
            "table": "staging.stg_orders",
            "sql": "SELECT count(*) FROM staging.stg_orders WHERE CAST(quantity AS INTEGER) <= 0"
        },
        {
            "name": "Negative Sales",
            "table": "staging.stg_orders",
            "sql": "SELECT count(*) FROM staging.stg_orders WHERE CAST(sales AS DOUBLE PRECISION) < 0"
        },
        {
            "name": "Invalid Ship Date",
            "table": "staging.stg_orders",
            "sql": "SELECT count(*) FROM staging.stg_orders WHERE order_date > ship_date"
        },
        {
            "name": "Negative Inventory",
            "table": "staging.stg_inventory",
            "sql": "SELECT count(*) FROM staging.stg_inventory WHERE stock_quantity < 0"
        }
    ]
    
    all_passed = True
    
    for check in checks:
        logger.info(f"Running check: {check['name']}")
        cursor.execute(check['sql'])
        failed_count = cursor.fetchone()[0]
        status = "PASSED" if failed_count == 0 else "FAILED"
        
        if status == "FAILED":
            all_passed = False
            
        cursor.execute("""
            INSERT INTO staging.data_quality_results (table_name, check_name, status, failed_count)
            VALUES (%s, %s, %s, %s)
        """, (check['table'], check['name'], status, failed_count))
        
    conn.commit()
    cursor.close()
    conn.close()
    
    if all_passed:
        logger.info("All quality checks passed.")
    else:
        logger.error("Some quality checks failed. Check staging.data_quality_results for details.")
        
    return all_passed

if __name__ == "__main__":
    run_quality_checks()
