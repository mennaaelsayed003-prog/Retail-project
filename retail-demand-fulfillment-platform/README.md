# Retail Demand & Fulfillment Intelligence Platform

## Project Overview
A complete end-to-end data engineering platform designed to process the Superstore dataset alongside synthetic inventory and warehouse data. The project implements a multi-layer data architecture (Raw -> Processed -> Staging -> Warehouse) and utilizes a Star Schema for downstream BI consumption.

## Architecture
```text
CSV/Excel → Raw Layer (Local Storage)
    ↓
PySpark Processing (Cleaning, Standardizing, Deduplication)
    ↓
Parquet Storage (Processed Layer)
    ↓
PostgreSQL Staging (Staging Schema)
    ↓
Data Quality Checks (Python/SQL)
    ↓
PostgreSQL Warehouse (Star Schema - Dimensions & Facts)
    ↓
Airflow Orchestration (DAG Management)
    ↓
Power BI (Dashboarding)
```

## Tech Stack
- **Database**: PostgreSQL 15
- **Processing**: Apache Spark (PySpark)
- **Orchestration**: Apache Airflow
- **Data Generation**: Python (Faker, Pandas)
- **Containerization**: Docker Compose

## Folder Structure
- `data/`: Raw, Processed, and Quality Reports.
- `src/`: Source code for generation, processing, staging, and warehouse.
- `sql/`: SQL scripts for schema and table initialization.
- `airflow/`: DAGs and configurations.
- `docker/`: Dockerfiles for Spark, Airflow, and App.

## How to Run

### 1. Prerequisites
- Docker & Docker Compose installed.
- `Sample - Superstore.csv` placed in `data/raw/superstore/` (Automated if running from the root of this repo).

### 2. Start the Platform
```bash
docker compose up --build -d
```

### 3. Run the ETL Pipeline
You can run the pipeline in three ways:

**A. Manually via the App container:**
```bash
docker compose exec app python src/main.py
```

**B. Via Airflow UI:**
- Navigate to `http://localhost:8080` (admin/admin).
- Unpause `retail_etl_dag` and trigger it.

**C. Step-by-Step:**
```bash
# Generate data
docker compose exec app python src/data_generation/run_generation.py
# Process and Load
docker compose exec app python src/main.py
```

### 4. Accessing Tools
- **Airflow UI**: [http://localhost:8080](http://localhost:8080) (User: `admin`, Pass: `admin`)
- **pgAdmin (PostgreSQL UI)**: [http://localhost:5050](http://localhost:5050)
    - **Login**: `admin@admin.com` / `admin`
    - **Add Server**: 
        - Host: `postgres`
        - Port: `5432`
        - Username: `retail_user`
        - Password: `retail_password`
- **Spark UI**: [http://localhost:8081](http://localhost:8081)

## Data Quality Checks
The pipeline includes automated checks for:
- Null values in critical IDs.
- Negative quantities or sales.
- Date logic (Order Date <= Ship Date).
- Inventory stock levels.

Results are stored in `staging.data_quality_results`.

## Database Schema
- **Staging**: Mirror of processed files with metadata.
- **Warehouse**:
    - **Dimensions**: `dim_date`, `dim_customer`, `dim_product`, `dim_location`, `dim_warehouse`, `dim_ship_mode`.
    - **Facts**: `fact_sales`, `fact_inventory_snapshot`, `fact_warehouse_events`, `fact_fulfillment`.

## Future Improvements
- Implement Delta Lake for ACID transactions in the processed layer.
- Add more complex demand forecasting using Spark MLlib.
- Integrate Great Expectations for more robust data validation.
