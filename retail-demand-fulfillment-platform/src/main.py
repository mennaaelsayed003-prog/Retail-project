import sys
import os
import argparse
from src.utils.logger import setup_logger
from src.data_generation import run_generation
from src.processing import process_superstore, process_inventory
from src.staging import load_to_staging, staging_quality_checks
from src.warehouse import load_dimensions, load_facts
from src.streaming.continuous_pipeline import run_continuous_pipeline

logger = setup_logger("main_orchestrator")

def run_pipeline():
    logger.info("Starting Full Retail ETL Pipeline...")
    
    # 1. Data Generation
    run_generation.main()
    
    # 2. PySpark Processing
    process_superstore.process_superstore()
    process_inventory.process_generated_data()
    
    # 3. Load to Staging
    load_to_staging.load_to_staging()
    
    # 4. Data Quality Checks
    if not staging_quality_checks.run_quality_checks():
        logger.error("Data Quality Checks failed. Aborting warehouse load.")
        return
        
    # 5. Load Warehouse
    load_dimensions.load_dim_date()
    load_dimensions.load_dimensions()
    load_facts.load_fact_sales()
    load_facts.load_fact_inventory()
    load_facts.load_fact_fulfillment()
    
    logger.info("Pipeline completed successfully.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Retail ETL Pipeline")
    parser.add_argument("--streaming", action="store_true", help="Run in continuous streaming simulation mode")
    parser.add_argument("--batch-size", type=int, default=5, help="Streaming batch size")
    parser.add_argument("--gen-interval", type=int, default=10, help="Data generation interval (seconds)")
    parser.add_argument("--proc-interval", type=int, default=8, help="Processing interval (seconds)")
    parser.add_argument("--max-batches", type=int, default=None, help="Max batches before stopping")
    args = parser.parse_args()

    if args.streaming:
        logger.info("Starting streaming mode...")
        run_continuous_pipeline(
            simulate=True,
            batch_size=args.batch_size,
            interval=args.gen_interval,
            processor_interval=args.proc_interval,
            max_batches=args.max_batches,
        )
    else:
        run_pipeline()
