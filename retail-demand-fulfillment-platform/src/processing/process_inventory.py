from src.processing.spark_session import get_spark_session
from src.utils.logger import setup_logger
import os
import shutil

logger = setup_logger("process_inventory")

def process_generated_data():
    spark = get_spark_session("ProcessGeneratedData")
    base_dir = os.path.abspath(os.getcwd())
    
    datasets = {
        "inventory": os.path.join(base_dir, "data/raw/generated/inventory.csv"),
        "warehouses": os.path.join(base_dir, "data/raw/generated/warehouses.csv"),
        "warehouse_events": os.path.join(base_dir, "data/raw/generated/warehouse_events.csv"),
        "pricing_history": os.path.join(base_dir, "data/raw/generated/pricing_history.csv")
    }
    
    for name, path in datasets.items():
        if os.path.exists(path):
            logger.info(f"Processing {name} from {path}")
            output_path = os.path.join(base_dir, f"data/processed/{name}")
            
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
            df = spark.read.csv(path, header=True, inferSchema=True)
            
            temp_path = os.path.join(base_dir, f"data/processed/.tmp_{name}")
            if os.path.exists(temp_path):
                shutil.rmtree(temp_path, ignore_errors=True)
                
            df.write.mode("overwrite").parquet(temp_path)
            
            if os.path.exists(output_path):
                shutil.rmtree(output_path, ignore_errors=True)
            
            # Robust move for Windows mounts
            shutil.copytree(temp_path, output_path, dirs_exist_ok=True)
            shutil.rmtree(temp_path, ignore_errors=True)
            
            logger.info(f"Saved {name} to Parquet")
        else:
            logger.warning(f"Path {path} does not exist. Skipping.")
            
    spark.stop()

if __name__ == "__main__":
    process_generated_data()
