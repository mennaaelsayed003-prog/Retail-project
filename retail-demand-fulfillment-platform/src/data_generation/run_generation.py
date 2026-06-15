import os
import subprocess
from src.utils.logger import setup_logger

logger = setup_logger("data_generation")

def run_script(module_name):
    logger.info(f"Running {module_name}...")
    result = subprocess.run(["python", "-m", module_name], cwd="/app", capture_output=True, text=True)
    if result.returncode == 0:
        logger.info(f"Successfully finished {module_name}")
        logger.info(result.stdout)
    else:
        logger.error(f"Error running {module_name}")
        logger.error(result.stderr)

def main():
    logger.info("Starting synthetic data generation...")
    
    # Order matters
    scripts = [
        "src.data_generation.generate_warehouses",
        "src.data_generation.generate_inventory",
        "src.data_generation.generate_pricing_history",
        "src.data_generation.generate_warehouse_events"
    ]
    
    for script in scripts:
        run_script(script)
        
    logger.info("Data generation complete.")

if __name__ == "__main__":
    main()
