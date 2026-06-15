from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from datetime import datetime, timedelta
import os

default_args = {
    'owner': 'retail_admin',
    'depends_on_past': False,
    'start_date': datetime(2025, 1, 1),
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
}

with DAG(
    'retail_etl_dag',
    default_args=default_args,
    description='End-to-end Retail ETL Pipeline',
    schedule_interval=timedelta(days=1), # @daily
    catchup=False
) as dag:

    check_raw_files = BashOperator(
        task_id='check_raw_files',
        bash_command='ls /app/data/raw/superstore/superstore.csv'
    )

    generate_data = BashOperator(
        task_id='generate_missing_datasets',
        bash_command='cd /app && python -m src.data_generation.run_generation'
    )

    run_spark_processing = BashOperator(
        task_id='run_pyspark_processing',
        bash_command='cd /app && python -m src.processing.process_superstore && python -m src.processing.process_inventory'
    )

    load_staging = BashOperator(
        task_id='load_to_staging',
        bash_command='cd /app && python -m src.staging.load_to_staging'
    )

    quality_checks = BashOperator(
        task_id='run_data_quality_checks',
        bash_command='cd /app && python -m src.staging.staging_quality_checks'
    )

    load_warehouse = BashOperator(
        task_id='load_to_warehouse',
        bash_command='cd /app && python -m src.warehouse.load_dimensions && python -m src.warehouse.load_facts'
    )

    check_raw_files >> generate_data >> run_spark_processing >> load_staging >> quality_checks >> load_warehouse
