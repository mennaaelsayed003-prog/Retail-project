from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator
from datetime import datetime, timedelta
import os

default_args = {
    'owner': 'retail_admin',
    'depends_on_past': False,
    'start_date': datetime(2025, 1, 1),
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=1),
}

with DAG(
    'retail_streaming_ingestion_dag',
    default_args=default_args,
    description='Micro-batch streaming ingestion (every 5 minutes)',
    schedule_interval=timedelta(minutes=5),
    catchup=False,
    max_active_runs=1,
) as dag:

    generate_streaming_data = BashOperator(
        task_id='generate_streaming_batch',
        bash_command='cd /app && python -m src.streaming.stream_simulator --batch-size 3 --max-batches 1',
    )

    process_streaming_batch = BashOperator(
        task_id='process_streaming_batch',
        bash_command='cd /app && python -c "from src.streaming.stream_processor import StreamProcessor; p = StreamProcessor(); p.process_all(); p.stop()"',
    )

    load_streaming_batch = BashOperator(
        task_id='load_streaming_batch',
        bash_command='cd /app && python -c "from src.streaming.stream_loader import StreamLoader; l = StreamLoader(); l.load_all()"',
    )

    generate_streaming_data >> process_streaming_batch >> load_streaming_batch
