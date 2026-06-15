# Retail Demand & Fulfillment Intelligence Platform — Documentation

> منصة تحليلات ذكية متكاملة لبيانات التجزئة باستخدام Superstore Dataset + بيانات مُولّدة إضافية
> Tech Stack: PostgreSQL · PySpark · Airflow · Docker · Streamlit · Power BI

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Architecture & Data Flow](#2-architecture--data-flow)
3. [Tech Stack Details](#3-tech-stack-details)
4. [Pipeline Stages (تفاصيل الـ ETL Pipeline)](#4-pipeline-stages)
5. [Database Schema](#5-database-schema)
6. [Project Structure (هيكل المشروع)](#6-project-structure)
7. [Docker Deployment](#7-docker-deployment)
8. [Dashboard Pages](#8-dashboard-pages)
9. [Streaming Module](#9-streaming-module)
10. [Airflow Orchestration](#10-airflow-orchestration)
11. [Date Shifting Utility](#11-date-shifting-utility)
12. [How to Run (كيفية التشغيل)](#12-how-to-run)
13. [Files/ Directory — AI Chatbot (FastAPI + LangChain)](#13-files-directory--ai-chatbot)
14. [Power BI Integration](#14-power-bi-integration)
15. [Current Issues & Known Limitations](#15-current-issues--known-limitations)
16. [Future Improvements](#16-future-improvements)

---

## 1. Project Overview

### What is this project?

هذا المشروع هو **منصة تحليلات متكاملة** (End-to-End Data Engineering Platform) بتشتغل على:

- **Superstore Dataset** — بيانات مبيعات حقيقية (Sample - Superstore.csv) فيها 9,994 طلبية، منتجات، عملاء، أرباح
- **بيانات مُولّدة (Synthetic)** — مخزون، مستودعات، أحداث مستودع، تاريخ تسعير (اتولّدت باستخدام Python Faker)

### الهدف

بناء pipeline كامل من:
1. **Data Generation** → توليد بيانات إضافية
2. **PySpark Processing** → تنظيف وتحويل
3. **Staging** → تحميل في PostgreSQL
4. **Data Quality** → فحص الجودة
5. **Warehouse (Star Schema)** → تحميل في أبعاد وجداول حقائق
6. **Streaming** → محاكاة بيانات لحظية
7. **Airflow** → جدولة وتشغيل آلي
8. **Dashboard** → تصور بياني وعرض التحليلات

### Dataset Summary

| Metric | Value |
|---|---|
| Orders | 9,994 |
| Products | 1,862 |
| Customers | 793 |
| Locations | 632 |
| Date Range | 2024-01-01 → 2024-12-31 |
| Warehouses | 5 |
| Inventory Records | 3,711 |
| Warehouse Events | 10,982 |
| Pricing Records | 7,448 |

---

## 2. Architecture & Data Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│  RAW LAYER (ملفات مصدر)                                              │
│  superstore.csv + generated/*.csv + streaming batches               │
└──────────────────────────┬──────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────────┐
│  PROCESSING LAYER (PySpark)                                         │
│  • Column renaming → snake_case                                     │
│  • Date parsing (M/d/y → DATE)                                      │
│  • Numeric casting (int, double)                                    │
│  • Deduplication                                                    │
│  • Write to Parquet                                                 │
└──────────────────────────┬──────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STAGING LAYER (PostgreSQL — staging schema)                        │
│  • stg_orders · stg_inventory · stg_warehouses                     │
│  • stg_warehouse_events · stg_pricing_history                      │
└──────────────────────────┬──────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────────┐
│  DATA QUALITY (staging.data_quality_results)                        │
│  5 checks: NULLs, negatives, date logic, stock levels              │
└──────────────────────────┬──────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────────┐
│  WAREHOUSE LAYER (PostgreSQL — warehouse schema)                    │
│  Star Schema: 6 Dimensions + 4 Facts                               │
│  dim_date · dim_customer · dim_product · dim_location              │
│  dim_warehouse · dim_ship_mode                                     │
│  fact_sales · fact_inventory_snapshot · fact_warehouse_events      │
│  fact_fulfillment                                                  │
└──────────┬──────────────┬──────────────────────────┬────────────────┘
           │              │                          │
           ▼              ▼                          ▼
     Streamlit Dashboard   Power BI Report        AI Chatbot (files/)
     (6 pages)             (report_powerbi.pbix)   (FastAPI+LangChain)
```

---

## 3. Tech Stack Details

### Core Technologies

| Technology | Version | Usage |
|---|---|---|
| **PostgreSQL** | 15 | Database (Staging + Warehouse) |
| **PySpark** | 3.4.1 | Data processing, cleaning, Parquet |
| **Apache Airflow** | 2.7.1 | Pipeline orchestration & scheduling |
| **Docker Compose** | — | Container orchestration (8 services) |
| **Streamlit** | ≥1.32 | Dashboard & visualization |
| **Power BI** | — | Reporting (desktop + service) |
| **MinIO** | RELEASE.2024-06-13 | S3-compatible object storage |
| **Python** | 3.10 | All backend logic |

### Python Packages (Root)

```
pyspark==3.4.1            ← Spark processing
numpy==1.26.4             ← Numerical ops
pandas==2.0.3             ← Data manipulation
psycopg2-binary==2.9.7    ← PostgreSQL connection
sqlalchemy==1.4.49        ← ORM
python-dotenv==1.0.0      ← .env loading
faker==19.3.0             ← Synthetic data generation
openpyxl==3.1.2           ← Excel support
pyarrow==12.0.1           ← Parquet
apache-airflow-providers-apache-spark==4.1.1
apache-airflow-providers-postgres==5.6.0
```

### Dashboard Packages

```
streamlit                ← Dashboard framework
plotly                   ← Interactive charts
pandas, numpy            ← Data manipulation
psycopg2-binary          ← DB connection
sqlalchemy               ← ORM
python-dotenv            ← Environment vars
```

---

## 4. Pipeline Stages

### Stage 1: Data Generation (`src/data_generation/`)

بتولّد بيانات إضافية مش موجودة في Superstore:

| Script | Output | Records |
|---|---|---|
| `generate_warehouses.py` | `warehouses.csv` | 5 مستودعات بأسماء ومواقع عشوائية |
| `generate_inventory.py` | `inventory.csv` | 3,711 سجل مخزون (product × warehouse × date) |
| `generate_warehouse_events.py` | `warehouse_events.csv` | 10,982 حدث (STOCK_IN, STOCK_OUT, RETURN) |
| `generate_pricing_history.py` | `pricing_history.csv` | 7,448 سجل تغير سعر مع `effective_from`/`effective_to` |

كل الملفات في `data/raw/generated/`.

### Stage 2: PySpark Processing (`src/processing/`)

**`process_superstore.py`**:
1. يقرأ `superstore.csv` من raw layer
2. يسمّي الأعمدة (snake_case: `Order ID` → `order_id`)
3. يحوّل التواريخ (`M/d/y` → DATE)
4. يعمل numeric casting (`quantity` → int, `sales/profit` → double)
5. يشيل الـ duplicates
6. يكتب Parquet في `data/processed/orders/`
7. يستخرج `customers/` و `products/` كملفات Parquet منفصلة

**`process_inventory.py`**:
- يقرأ generated CSVs (inventory, warehouses, warehouse_events, pricing_history)
- يكتب Parquet في `data/processed/inventory/`, `warehouses/`, `warehouse_events/`, `pricing_history/`

**`spark_session.py`**:
- بيعمل Spark Session مع PostgreSQL JDBC driver للقراءة/الكتابة في Postgres

### Stage 3: Load to Staging (`src/staging/load_to_staging.py`)

بيقرأ Parquet files ويكتب في PostgreSQL **staging schema**:

```
stg_orders           ← data/processed/orders/
stg_inventory        ← data/processed/inventory/
stg_warehouses       ← data/processed/warehouses/
stg_warehouse_events ← data/processed/warehouse_events/
stg_pricing_history  ← data/processed/pricing_history/
```

بيستخدم JDBC connection عبر Spark (بديل عن psycopg2 للكميات الكبيرة).

### Stage 4: Data Quality Checks (`src/staging/staging_quality_checks.py`)

بيعمل 5 فحوصات جودة:

| Check # | Description | SQL Logic |
|---|---|---|
| 1 | NULL values in critical IDs (order_id, product_id, customer_id) | `COUNT(*) WHERE order_id IS NULL` |
| 2 | Negative quantities or sales | `COUNT(*) WHERE quantity < 0 OR sales < 0` |
| 3 | Invalid date logic (order_date > ship_date) | `COUNT(*) WHERE order_date > ship_date` |
| 4 | NULLs in inventory stock levels | `COUNT(*) WHERE stock_quantity IS NULL` |
| 5 | Negative inventory stock | `COUNT(*) WHERE stock_quantity < 0` |

النتائج بتتخزّن في `staging.data_quality_results`. لو أي check فشل، الـ warehouse load بيتوقف.

### Stage 5: Warehouse Load (`src/warehouse/`)

#### Dimensions (`load_dimensions.py`)

1. **`ensure_warehouse_schema_and_tables()`** — يشوف الـ schema موجود ولا ويخلقه
2. **`load_dim_date()`** — بيولّد جدول التواريخ من `generate_series()` (أقل/أكبر تاريخ من الـ staging tables)
3. **`load_dimensions()`** — بتحمل:
   - `dim_customer` ← من `stg_orders` (customer_id, customer_name, segment)
   - `dim_product` ← من `stg_orders` (product_id, product_name, category, sub_category)
   - `dim_location` ← من `stg_orders` (country, region, state, city, postal_code) — UNIQUE constraint
   - `dim_warehouse` ← من `stg_warehouses`
   - `dim_ship_mode` ← من `stg_orders` (ship_mode)
4. بيستخدم `INSERT ... ON CONFLICT DO NOTHING` مع `execute_values` عشان السرعة

#### Facts (`load_facts.py`)

1. **`load_fact_sales()`**: `stg_orders` → `fact_sales` (join مع كل الأبعاد عشان الـ foreign keys)
   - Columns: order_id, date_key, customer_key, product_key, location_key, ship_mode_key, sales, quantity, discount, profit
2. **`load_fact_inventory()`**: `stg_inventory` → `fact_inventory_snapshot`
   - Columns: date_key, product_key, warehouse_key, stock_quantity, reorder_point, safety_stock
3. **`load_fact_fulfillment()`**: `stg_orders` → `fact_fulfillment`
   - Columns: order_id, order_date_key, ship_date_key, delivery_days (ship_date - order_date), ship_mode_key, location_key, fulfillment_status
   - Fulfillment status: إذا `delivery_days > 4` يبقى `'LATE'`، ولا `'ON-TIME'`

**ملاحظة**: `fact_warehouse_events` مش ليه `load_*` function في `load_facts.py` — الـ table موجود في الـ schema بس فاضي (0 rows).

### Stage 6: Dashboard (Streamlit)

بعد ما الـ warehouse يتحمّل، تقدر تشغّل الداشبورد (تفاصيل في Section 8)

### Stage 7: Streaming Mode (اختياري)

المشروع يدعم محاكاة streaming data (تفاصيل في Section 9)

### Stage 8: Airflow Orchestration (اختياري)

Pipeline متاحة كـ DAG في Airflow (تفاصيل في Section 10)

---

## 5. Database Schema

### Staging Schema (5 tables)

```
stg_orders
├── row_id, order_id, order_date, ship_date, ship_mode
├── customer_id, customer_name, segment
├── country, city, state, postal_code, region
├── product_id, category, sub_category, product_name
├── sales, quantity, discount, profit
└── processed_at TIMESTAMP

stg_inventory
├── inventory_id, product_id, warehouse_id
├── stock_quantity, reorder_point, safety_stock
└── last_updated TIMESTAMP

stg_warehouses
├── warehouse_id, warehouse_name, region, city
├── capacity INT
└── created_at TIMESTAMP

stg_warehouse_events
├── event_id, product_id, warehouse_id, event_type
├── quantity, event_timestamp, source_order_id
└── notes TEXT

stg_pricing_history
├── pricing_id, product_id, price, discount
└── effective_from, effective_to, is_current BOOLEAN
```

### Warehouse Schema — Star Schema

```
DIMENSIONS:

dim_date (date_key INT PK, full_date, day, month, year, quarter, day_of_week, is_weekend)
dim_customer (customer_key PK, customer_id UNIQUE, customer_name, segment)
dim_product (product_key PK, product_id UNIQUE, product_name, category, sub_category)
dim_location (location_key PK, country, region, state, city, postal_code) ← UNIQUE(5 columns)
dim_warehouse (warehouse_key PK, warehouse_id UNIQUE, warehouse_name, region, city, capacity)
dim_ship_mode (ship_mode_key PK, ship_mode_name UNIQUE)

FACTS:

fact_sales
├── sales_key PK
├── order_id VARCHAR(50)
├── date_key → dim_date
├── customer_key → dim_customer
├── product_key → dim_product
├── location_key → dim_location
├── ship_mode_key → dim_ship_mode
├── sales, quantity, discount, profit

fact_inventory_snapshot
├── snapshot_key PK
├── date_key → dim_date
├── product_key → dim_product
├── warehouse_key → dim_warehouse
├── stock_quantity, reorder_point, safety_stock

fact_warehouse_events (فاضي — 0 rows حالياً)
├── event_key PK
├── date_key, product_key, warehouse_key
├── event_type, quantity, source_order_id

fact_fulfillment
├── fulfillment_key PK
├── order_id VARCHAR(50)
├── order_date_key → dim_date
├── ship_date_key → dim_date
├── delivery_days INT
├── ship_mode_key → dim_ship_mode
├── location_key → dim_location
└── fulfillment_status ('ON-TIME' / 'LATE')
```

---

## 6. Project Structure

```
retail-demand-fulfillment-platform/
│
├── .env                          ← Environment variables (DB, Spark, MinIO, Airflow)
├── docker-compose.yml            ← 8 services
├── requirements.txt              ← Python packages (11)
│
├── README.md                     ← English README
├── DOCUMENTATION.md              ← هذه الوثيقة
├── report_powerbi.pbix           ← Power BI report
│
├── src/                          ← 👈 كود المصدر الأساسي
│   ├── main.py                   ← Entry point orchestrator
│   ├── data_generation/          ← توليد البيانات الاصطناعية
│   │   ├── run_generation.py
│   │   ├── generate_inventory.py
│   │   ├── generate_pricing_history.py
│   │   ├── generate_warehouses.py
│   │   └── generate_warehouse_events.py
│   ├── processing/               ← PySpark processing
│   │   ├── spark_session.py
│   │   ├── process_superstore.py
│   │   └── process_inventory.py
│   ├── staging/                  ← Staging load + quality
│   │   ├── load_to_staging.py
│   │   └── staging_quality_checks.py
│   ├── streaming/                ← محاكاة streaming
│   │   ├── __init__.py
│   │   ├── continuous_pipeline.py
│   │   ├── stream_loader.py
│   │   ├── stream_processor.py
│   │   ├── stream_simulator.py
│   │   └── watermark_manager.py
│   ├── warehouse/                ← Warehouse load (dimensions + facts)
│   │   ├── load_dimensions.py
│   │   └── load_facts.py
│   └── utils/                    ← Helpers
│       ├── csv_utils.py, db.py, logger.py
│
├── sql/                          ← SQL scripts
│   ├── init/001_create_databases.sql
│   ├── staging/002_create_staging_tables.sql
│   └── warehouse/
│       ├── 002_create_dimensions.sql
│       └── 003_create_facts.sql
│
├── data/                         ← Data files
│   ├── raw/
│   │   ├── superstore/superstore.csv         (2.3 MB)
│   │   ├── generated/inventory.csv            (266 KB)
│   │   ├── generated/warehouses.csv           (532 B)
│   │   ├── generated/warehouse_events.csv     (1 MB)
│   │   ├── generated/pricing_history.csv      (389 KB)
│   │   └── streaming/                        (batches)
│   ├── processed/                             (Parquet files)
│   │   ├── orders/        customers/       products/
│   │   ├── inventory/     warehouses/     warehouse_events/
│   │   ├── pricing_history/  streaming/
│   └── watermark.json                        (streaming state)
│
├── docker/                       ← Dockerfiles
│   ├── app/Dockerfile
│   ├── spark/Dockerfile
│   └── airflow/Dockerfile + entrypoint.sh
│
├── airflow/                      ← Airflow DAGs
│   ├── dags/retail_etl_dag.py
│   ├── dags/retail_streaming_dag.py
│   ├── logs/
│   └── plugins/
│
├── dashboard/                    ← 👈 Streamlit Dashboard
│   ├── app.py                    ← Main entry (6 pages)
│   ├── .env                      ← DB connection (localhost:5433)
│   ├── .streamlit/config.toml
│   ├── assets/style.css          ← Custom CSS
│   ├── utils/
│   │   ├── db.py                 ← DB connection
│   │   └── queries.py            ← 25+ SQL queries
│   ├── components/
│   │   ├── charts.py             ← Plotly chart wrappers (12 types)
│   │   ├── chatbot.py            ← Floating AI chatbot widget
│   │   ├── filters.py            ← Filter clause builder
│   │   └── kpi_cards.py          ← KPI helpers
│   └── requirements.txt
│
├── scripts/
│   └── shift_dates.py            ← Date shifting utility
│
├── files/                        ← AI Chatbot (FastAPI + LangChain)
│   ├── main.py, README.md
│   ├── retail_chatbot.zip
│   └── app/agent.py, database.py, routes/
│
└── notebooks/ (empty)
    tmp_debug_load_dimensions.py
    tmp_run_warehouse.py
```

---

## 7. Docker Deployment

### Services (8 containers)

| Service | Image | Port (Host:Container) | Dependencies |
|---|---|---|---|
| **postgres** | `postgres:15` | 5433:5432 | — |
| **spark-master** | Custom (`docker/spark/Dockerfile`) | 8081:8080, 7077:7077 | — |
| **spark-worker** | Custom | — | spark-master |
| **minio** | `minio/minio:RELEASE.2024-06-13` | 9000:9000, 9001:9001 | — |
| **airflow-webserver** | Custom (`docker/airflow/Dockerfile`) | 8082:8080 | postgres (healthy) |
| **airflow-scheduler** | Custom | — | postgres (healthy) |
| **app** | Custom (`docker/app/Dockerfile`) | — | postgres, spark-master |
| **pgadmin** | `dpage/pgadmin4` | 5050:80 | postgres |

### Volumes

- `postgres_data` — بيانات PostgreSQL
- `minio_data` — بيانات MinIO

### Network

- `retail_network` (bridge) — جميع الخدمات على شبكة واحدة

### Important URLs

| Service | URL |
|---|---|
| Streamlit Dashboard | `http://localhost:8501` |
| Airflow UI | `http://localhost:8082` (admin / admin) |
| pgAdmin | `http://localhost:5050` (admin@admin.com / admin) |
| Spark UI | `http://localhost:8081` |
| MinIO Console | `http://localhost:9001` (minio / minio123) |
| MinIO API | `http://localhost:9000` |

### PostgreSQL Connection (Host → Container)

- **From host machine**: `localhost:5433` (للداشبورد و pgAdmin)
- **From containers**: `postgres:5432` (للـ app و Airflow)
- **Username**: `retail_user`
- **Password**: `retail_password`
- **Database**: `retail_analytics`

---

## 8. Dashboard Pages

### Page 1: Executive Overview
- **KPIs**: Total Sales, Total Profit, Total Orders, Avg Delivery Days
- **Tab 1 (Trends)**: Sales vs Profit combo chart + Sales by Category bar chart
- **Tab 2 (Breakdown)**: Top 10 Products + Sales by Segment donut
- **Tab 3 (Geography)**: Sales by Region table + bar chart

### Page 2: Sales Analytics
- **KPIs**: Total Sales, Profit, Margin %, Avg Order Value, Avg Discount
- **Tab 1 (Trends)**: Sales Trend + Profit Trend (area charts)
- **Tab 2 (Monthly)**: Monthly Sales + Monthly Orders (bar charts)
- **Tab 3 (Daily Data)**: Raw data table + CSV download
- **Filters**: Category, Region, Segment, Date Range (sidebar)

### Page 3: Inventory Monitoring
- **KPIs**: Total Stock, Low Stock Items, Stock/Reorder Ratio
- **Tab 1 (Stock Levels)**: Stock vs Reorder grouped bar + Warehouse Utilization
- **Tab 2 (Warehouses)**: Gauge charts per warehouse
- **Tab 3 (Alerts)**: Low stock alerts table + CSV download

### Page 4: Fulfillment Analytics
- **KPIs**: Total Shipments, Avg Delivery Days, On-Time Rate, Late Deliveries
- **Tab 1 (Performance)**: Fulfillment Status donut + Delivery by Ship Mode bar
- **Tab 2 (Regional)**: Monthly Delivery Days line + Late % by Region bar
- **Tab 3 (Details)**: Ship mode summary table + CSV download

### Page 5: Customer Analytics
- **KPIs**: Top Customers count, Total Revenue, Avg per Customer
- **Tab 1 (Segments)**: Sales by Segment donut + Segment comparison grouped bar
- **Tab 2 (Activity)**: Active Customers line + Orders per Month bar
- **Tab 3 (Top Customers)**: Customer ranking table + CSV download

### Page 6: Product Performance
- **KPIs**: Total Products, Total Sales, Total Profit, Margin %
- **Tab 1 (Categories)**: Sales by Category donut + Sub-Category bar chart
- **Tab 2 (Discount Impact)**: Sales by Discount Range + Margin % by Discount
- **Tab 3 (Top Products)**: Detailed product ranking + CSV download

### Chatbot Widget (Floating)

"Retail Assistant" — widget عائم في كل الصفحات:
- 🤖 FAB button (bottom-right) يفتح panel
- 6 suggestion cards: on-time rate, fastest ship mode, late deliveries, top region, avg delivery time, performance trending
- Text input للأسئلة المخصصة
- الإجابات من PostgreSQL عبر `get_answer()`

---

## 9. Streaming Module

### Components

1. **`stream_simulator.py`**: بيولّد fake streaming data في batches
   - `OrderGenerator`, `InventoryGenerator`, `WarehouseEventGenerator`, `PricingGenerator`
   - كل batch بيولّد CSV files في `data/raw/streaming/batch_NNNN/`
2. **`stream_processor.py`**: يكتشف batches الجديدة ويعالجها إلى Parquet
3. **`stream_loader.py`**: يحمّل Parquet إلى staging ثم upsert dimensions + append facts
4. **`watermark_manager.py`**: JSON-based persistence — بيعرف ايه اتشغل واتنفذ
5. **`continuous_pipeline.py`**: Orchestrator — loop يشتغل كل `interval` ثانية

### How to Run Streaming

```bash
python src/main.py --streaming --batch-size 5 --gen-interval 10 --proc-interval 8
```

أو عبر Airflow DAG `retail_streaming_ingestion_dag` (كل 5 دقائق).

### Airflow DAG (`retail_streaming_dag.py`)
```python
schedule_interval = timedelta(minutes=5)
```
بيشغّل `StreamProcessor` و `StreamLoader` دوريًا.

---

## 10. Airflow Orchestration

### DAG 1: `retail_etl_dag` (تشغيل الـ ETL الأساسي)

**Schedule**: `@daily`

**Task Dependencies**:
```
check_raw_files
    → generate_missing_datasets
        → run_pyspark_processing
            → load_to_staging
                → run_data_quality_checks
                    → load_to_warehouse
```

### DAG 2: `retail_streaming_ingestion_dag` (تشغيل الـ streaming)

**Schedule**: كل 5 دقائق

### Airflow Setup

- الـ webserver على port `8082`
- Login: `admin` / `admin`
- بيستخدم `LocalExecutor`
- قاعدة بيانات Airflow في نفس PostgreSQL

---

## 11. Date Shifting Utility

### `scripts/shift_dates.py`

**الغرض**: تحويل التواريخ من 2014-2017 (أو أي مدى) إلى 2024-2025

**آلية العمل** — Two‑pass approach:
1. **Pass 1**: `process_csv()` — يحوّل الـ order_id patterns (`CA-2016-XXXXX` → `CA-2024-XXXXX`) والتواريخ (year + 10 للـ 2014، year + 9 للـ 2015، إلخ)
2. **Pass 2**: `subtract_one_year_from_all_dates()` — لو البيانات كانت مسبقًا متحولة إلى 2025-2026، يرجعها سنة واحدة (2025→2024, 2026→2025)

**Year Mapping**:

| Old Year | Add Years | Target Year |
|---|---|---|
| 2014 | +10 | 2024 |
| 2015 | +9 | 2024 |
| 2016 | +8 | 2024 |
| 2017 | +7 | 2024 |
| 2018 | +6 | 2024 |
| 2022 | +2 | 2024 |
| 2023 | +1 | 2024 |

**Files Processed**:
- `superstore.csv`, `superstore_cleaned.csv`, `pricing_cleaned.csv`
- Generated files: `pricing_history.csv`, `warehouse_events.csv`, `inventory.csv`, `warehouses.csv`

---

## 12. How to Run

### Prerequisites
- Docker & Docker Compose
- Python 3.10+ (للداشبورد محليًا)

### Full Pipeline via Docker

```bash
# 1. Build and start all services
docker compose up --build -d

# 2. Run ETL pipeline
docker compose exec app python src/main.py

# 3. Run dashboard locally
cd dashboard
pip install -r requirements.txt
streamlit run app.py --server.port 8501
```

### Run Dashboard Only (إذا PostgreSQL شغال)

```bash
cd dashboard
streamlit run app.py
```

ما يحتاجش Docker — الـ `.env` فيه `localhost:5433` بتوصل على PostgreSQL.

### Access the Data

```bash
# PostgreSQL (via psql)
psql -h localhost -p 5433 -U retail_user -d retail_analytics

# After connecting, check:
SELECT COUNT(*) FROM warehouse.fact_sales;
SELECT COUNT(*) FROM warehouse.dim_product;
SELECT MIN(full_date), MAX(full_date) FROM warehouse.dim_date;
```

### Run Streaming Mode

```bash
docker compose exec app python src/main.py --streaming --batch-size 5 --gen-interval 10 --proc-interval 8
```

---

## 13. Files/ Directory — AI Chatbot

فيه مشروع منفصل داخل `files/`:

| File | Description |
|---|---|
| `main.py` | FastAPI server entry point (+ uvicorn) |
| `app/agent.py` | LangChain agent with tools for DB queries |
| `app/database.py` | PostgreSQL connection for the chatbot |
| `database.py` | Async DB session management |
| `retail_chatbot.zip` | أرشيف المشروع |
| `README.md` | شرح الاستخدام |

### How to Run the Chatbot

```bash
cd files
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

---

## 14. Power BI Integration

ملف `report_powerbi.pbix` متصل بقاعدة PostgreSQL:

**الصفحات المتاحة**:
1. **Executive Overview** — KPIs (Sales, Profit, Orders, Delivery)
2. **Demand Trends** — Monthly sales growth, Sales by Region map, Top 10 Products
3. **Inventory Monitoring** — Stock vs Reorder, Warehouse Capacity, Low Stock Alerts
4. **Fulfillment Analytics** — On-time vs Late, Delivery by Ship Mode, Late by Region
5. **Warehouse Operations** — Event Volume by Type, Daily Event Trend, Active Warehouses

### Power BI Connection Setup
- **Server**: `localhost:5433`
- **Database**: `retail_analytics`
- **Authentication**: Database (username/password)
- **Username**: `retail_user`
- **Password**: `retail_password`

---

## 15. Current Issues & Known Limitations

| Issue | Details |
|---|---|
| **fact_sales duplicate rows** | 19,988 rows بدل 9,994 — `load_fact_sales()` بتعمل `INSERT INTO ... SELECT` من غير `ON CONFLICT`، فكل تشغيلة بتضاعف البيانات. |
| **fact_warehouse_events empty** | 0 rows — مفيش `load_*` function ليها في `load_facts.py`. |
| **Spark date format** | الـ date parsing في Spark ممكن يبوظ لو الـ CSV له format تاني غير `M/d/y` |
| **Docker DNS issues** | `pip install pyspark` (310 MB) ممكن يوقف 20+ دقيقة على اتصال بطيء |
| **Docker Desktop idle** | لو قفل Docker Desktop، استخدم `docker compose start postgres pgadmin` عشان ترجعه |
| **Multiple date shifting passes** | `shift_dates.py` اتصلح من double-shift bug (كان بيعمل `re.sub(r'-2025-', '-2024-', s)` مرتين) — بس في ملفات قديمة ممكن يكونوا اتأثروا. |

---

## 16. Future Improvements

- [ ] Add `ON CONFLICT DO NOTHING` to `load_fact_sales()` لمنع duplicate rows
- [ ] Implement `load_fact_warehouse_events()` function
- [ ] Implement Delta Lake for ACID transactions in the processed layer
- [ ] Add demand forecasting using Spark MLlib
- [ ] Integrate Great Expectations for more robust data validation
- [ ] Add CI/CD with GitHub Actions
- [ ] Deploy to cloud (AWS/GCP) — RDS, EMR, MWAA, S3
- [ ] Add unit tests and integration tests
- [ ] Improve streaming with Kafka instead of file-based batches
- [ ] Add user authentication to the dashboard
