# ============================================================
# database.py — PostgreSQL Connection via LangChain SQLDatabase
# Place at: retail_chatbot/app/database.py
# ============================================================
# LangChain's SQLDatabase wraps SQLAlchemy and gives the SQL
# Agent everything it needs: schema introspection, query
# execution, and result formatting — all in one object.
# ============================================================

import logging
from langchain_community.utilities import SQLDatabase
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

from app.config import settings

logger = logging.getLogger(__name__)


def get_db_engine():
    """
    Creates a raw SQLAlchemy engine.
    Used for health-checks and direct queries outside LangChain.
    """
    engine = create_engine(
        settings.database_url,
        pool_pre_ping=True,       # Automatically reconnect on stale connections
        pool_size=5,              # Connection pool size
        max_overflow=10,          # Extra connections allowed beyond pool_size
        echo=False,               # Set True to log all SQL (useful for debugging)
    )
    return engine


def get_langchain_db() -> SQLDatabase:
    """
    Creates and returns a LangChain SQLDatabase instance.

    We explicitly list ONLY the tables the agent should know about.
    This is critical for two reasons:
      1. Security — the agent can't accidentally touch system tables
      2. Accuracy — fewer tables = less token waste = better SQL generation

    The agent will read the schema (column names, types, sample rows)
    from these tables to understand how to write queries.
    """

    # Tables visible to the AI agent
    # These match your Data Warehouse schema
    include_tables = [
        "fact_sales",
        "fact_inventory",
        "fact_shipments",
        "fact_warehouse_events",
        "dim_product",
        "dim_customer",
        "dim_location",
        "dim_date",
        "dim_ship_mode",
        "dim_warehouse",
        # Staging tables from your pgAdmin screenshot
        "stg_inventory",
        "data_quality_results",
    ]

    try:
        db = SQLDatabase.from_uri(
            settings.database_url,
            include_tables=include_tables,
            sample_rows_in_table_info=2,   # Show 2 sample rows per table in schema
            max_string_length=300,          # Truncate long strings in samples
        )
        logger.info("✅ LangChain SQLDatabase connected successfully")
        return db

    except Exception as e:
        logger.error(f"❌ Failed to connect to PostgreSQL: {e}")
        raise


def test_connection() -> dict:
    """
    Runs a simple SELECT 1 to verify the DB is reachable.
    Called on app startup and by the /health endpoint.
    """
    try:
        engine = get_db_engine()
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            result.fetchone()
        return {"status": "ok", "message": "Database connection successful"}
    except OperationalError as e:
        logger.error(f"DB health check failed: {e}")
        return {"status": "error", "message": str(e)}
