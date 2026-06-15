from pyspark.sql import functions as F
from src.processing.spark_session import get_spark_session
from src.utils.logger import setup_logger
import os
import shutil

logger = setup_logger("process_superstore")

def process_superstore():
    spark = get_spark_session("ProcessSuperstore")
    base_dir = os.path.abspath(os.getcwd())
    input_path = os.path.join(base_dir, "data/raw/superstore/superstore.csv")
    output_path = os.path.join(base_dir, "data/processed/orders")
    
    logger.info(f"Reading raw data from {input_path}")
    if os.path.exists(output_path):
        logger.info(f"Removing existing output directory {output_path}")
        try:
            shutil.rmtree(output_path)
            logger.info("Successfully removed directory.")
        except Exception as e:
            logger.error(f"Failed to remove directory: {e}")
            # Try to chmod and remove again
            try:
                os.chmod(output_path, 0o777)
                shutil.rmtree(output_path)
                logger.info("Successfully removed directory after chmod.")
            except Exception as e2:
                logger.error(f"STILL failed to remove directory: {e2}")
    
    os.makedirs(output_path, exist_ok=True)
    
    df = spark.read.csv(input_path, header=True, inferSchema=True)
    
    # Standardize column names to snake_case
    for col in df.columns:
        new_col = col.lower().replace(" ", "_").replace("-", "_")
        df = df.withColumnRenamed(col, new_col)
    
    # Cast dates
    df = df.withColumn("order_date", F.to_date(F.col("order_date"), "M/d/y")) \
           .withColumn("ship_date", F.to_date(F.col("ship_date"), "M/d/y"))
           
    # If standard date format fails, try alternate (Superstore often has M/d/yyyy or similar)
    # Check if any nulls in order_date
    if df.filter(F.col("order_date").isNull()).count() > 0:
        logger.warning("Standard date format failed, trying secondary format...")
        df_raw = spark.read.csv(input_path, header=True, inferSchema=True)
        # Re-apply rename logic
        for col in df_raw.columns:
            new_col = col.lower().replace(" ", "_").replace("-", "_")
            df_raw = df_raw.withColumnRenamed(col, new_col)
        df = df_raw.withColumn("order_date", F.to_date(F.col("order_date"), "MM/dd/yyyy")) \
                   .withColumn("ship_date", F.to_date(F.col("ship_date"), "MM/dd/yyyy"))

    # Enforce numeric types for staging and downstream warehouse loads
    df = df.withColumn("quantity", F.col("quantity").cast("int")) \
           .withColumn("sales", F.col("sales").cast("double")) \
           .withColumn("discount", F.col("discount").cast("double")) \
           .withColumn("profit", F.col("profit").cast("double"))

    # Deduplicate
    df = df.dropDuplicates()
    
    logger.info(f"Saving processed data to {output_path}")
    temp_orders = os.path.join(base_dir, "data/processed/.tmp_orders")
    if os.path.exists(temp_orders):
        shutil.rmtree(temp_orders, ignore_errors=True)
    df.write.mode("overwrite").parquet(temp_orders)
    
    if os.path.exists(output_path):
        shutil.rmtree(output_path, ignore_errors=True)
    
    # Use copytree + rmtree as a more robust move for Windows mounts
    shutil.copytree(temp_orders, output_path, dirs_exist_ok=True)
    shutil.rmtree(temp_orders, ignore_errors=True)
    
    # Also create specific subsets for customers and products
    temp_customers = os.path.join(base_dir, "data/processed/.tmp_customers")
    if os.path.exists(temp_customers):
        shutil.rmtree(temp_customers, ignore_errors=True)
    df.select("customer_id", "customer_name", "segment").dropDuplicates() \
        .write.mode("overwrite").parquet(temp_customers)
    
    cust_path = os.path.join(base_dir, "data/processed/customers")
    if os.path.exists(cust_path):
        shutil.rmtree(cust_path, ignore_errors=True)
    
    shutil.copytree(temp_customers, cust_path, dirs_exist_ok=True)
    shutil.rmtree(temp_customers, ignore_errors=True)
        
    temp_products = os.path.join(base_dir, "data/processed/.tmp_products")
    if os.path.exists(temp_products):
        shutil.rmtree(temp_products, ignore_errors=True)
    df.select("product_id", "product_name", "category", "sub_category").dropDuplicates() \
        .write.mode("overwrite").parquet(temp_products)
    
    prod_path = os.path.join(base_dir, "data/processed/products")
    if os.path.exists(prod_path):
        shutil.rmtree(prod_path, ignore_errors=True)
    
    shutil.copytree(temp_products, prod_path, dirs_exist_ok=True)
    shutil.rmtree(temp_products, ignore_errors=True)
        
    spark.stop()

if __name__ == "__main__":
    process_superstore()
