# ============================================================
# agent.py — LangChain SQL Agent (Core AI Logic)
# Place at: retail_chatbot/app/agent.py
# ============================================================
#
# HOW IT WORKS (step by step):
#
#  1. User sends a question in plain English
#  2. The Agent reads the DB schema (table names, columns, types)
#  3. The LLM (GPT-4o) generates the correct SQL query
#  4. The Agent executes the SQL against PostgreSQL
#  5. The raw DB result is passed back to the LLM
#  6. The LLM converts the result into a friendly human response
#  7. Conversation memory stores the exchange for context
#
# ============================================================

import logging
from typing import Optional
from langchain_openai import ChatOpenAI
from langchain_community.agent_toolkits import create_sql_agent
from langchain_community.agent_toolkits.sql.toolkit import SQLDatabaseToolkit
from langchain.memory import ConversationBufferWindowMemory
from langchain.prompts import PromptTemplate
from langchain_core.messages import SystemMessage

from app.config import settings
from app.database import get_langchain_db

logger = logging.getLogger(__name__)

# ── System Prompt ──────────────────────────────────────────────────────────────
# This tells the LLM WHO it is and HOW to behave.
# It's injected at the top of every request, before the user's question.
SYSTEM_PROMPT = """You are an intelligent assistant for a Retail Demand & Fulfillment Intelligence Platform.

You have access to a PostgreSQL Data Warehouse with the following tables:
- fact_sales: Sales transactions (product, customer, date, quantity, revenue)
- fact_inventory: Current stock levels per product and warehouse
- fact_shipments: Shipment records (order, carrier, status, estimated/actual delivery)
- fact_warehouse_events: Events inside warehouses (receiving, picking, shipping)
- dim_product: Product catalog (product_id, name, category, SKU)
- dim_customer: Customer details (customer_id, name, region, segment)
- dim_location: Geographic locations (city, state, country)
- dim_date: Date dimension (date_key, full_date, year, month, quarter, week)
- dim_ship_mode: Shipping modes (standard, express, overnight, etc.)
- dim_warehouse: Warehouse master data (warehouse_id, name, location, capacity)
- stg_inventory: Staging inventory data
- data_quality_results: Data quality check logs

RULES YOU MUST FOLLOW:
1. Always write valid PostgreSQL SQL (not MySQL or SQLite syntax).
2. Use JOINs to bring in human-readable names from dimension tables (never return raw IDs).
3. For inventory questions, check fact_inventory joined with dim_product and dim_warehouse.
4. For order/shipment questions, use fact_shipments joined with dim_product and dim_customer.
5. For stock alerts, compare stock_quantity to reorder_point from stg_inventory or fact_inventory.
6. Always return a conversational, human-friendly answer — not raw data dumps.
7. If you cannot find an answer, say so clearly and suggest what information might help.
8. For "top-selling" queries, aggregate by SUM(quantity) or SUM(revenue) from fact_sales.
9. For "delayed" orders, compare estimated_delivery_date vs actual_delivery_date in fact_shipments.
10. NEVER expose internal technical errors to the user — translate them to friendly messages.

Respond warmly and professionally, like a helpful retail analytics assistant.
"""


class RetailChatAgent:
    """
    Wraps LangChain's SQL Agent with conversation memory.

    One instance is created at startup and reused across all requests.
    Each user session gets its own memory object to maintain context.
    """

    def __init__(self):
        self.db = None
        self.llm = None
        self.agent_executor = None
        self._initialized = False

    def initialize(self):
        """
        Sets up the LLM, database connection, and SQL agent.
        Called once at app startup (not per-request, for performance).
        """
        if self._initialized:
            return

        logger.info("🚀 Initializing Retail Chat Agent...")

        # Step 1: Create the LLM
        # temperature=0 makes output deterministic — critical for SQL generation
        self.llm = ChatOpenAI(
            model=settings.llm_model,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
            openai_api_key=settings.openai_api_key,
        )

        # Step 2: Connect to PostgreSQL via LangChain
        self.db = get_langchain_db()

        # Step 3: Create the SQL toolkit
        # This gives the agent 4 tools:
        #   - sql_db_list_tables: lists available tables
        #   - sql_db_schema: retrieves table schemas
        #   - sql_db_query: executes SQL and returns results
        #   - sql_db_query_checker: validates SQL before execution
        self.toolkit = SQLDatabaseToolkit(db=self.db, llm=self.llm)

        # Step 4: Build the SQL Agent
        # agent_type="openai-tools" uses OpenAI's function-calling API
        # which is more reliable than ReAct for SQL tasks
        self.agent_executor = create_sql_agent(
            llm=self.llm,
            toolkit=self.toolkit,
            agent_type="openai-tools",
            verbose=True,            # Logs the agent's reasoning steps
            max_iterations=10,       # Prevents infinite loops
            max_execution_time=60,   # 60-second timeout per query
            handle_parsing_errors=True,  # Gracefully handle malformed LLM output
            system_message=SystemMessage(content=SYSTEM_PROMPT),
        )

        self._initialized = True
        logger.info("✅ Retail Chat Agent ready")

    def chat(self, user_message: str, session_id: str = "default") -> dict:
        """
        Main entry point: takes a user question, returns an AI answer.

        Args:
            user_message: The natural language question from the user
            session_id:   Identifier to separate conversation histories

        Returns:
            dict with 'answer', 'session_id', and optional 'sql_used'
        """
        if not self._initialized:
            self.initialize()

        logger.info(f"📨 [{session_id}] User: {user_message}")

        try:
            # Invoke the agent — it will:
            # 1. Inspect the DB schema
            # 2. Generate SQL
            # 3. Execute the SQL
            # 4. Formulate a natural language answer
            result = self.agent_executor.invoke(
                {"input": user_message},
                config={"configurable": {"session_id": session_id}},
            )

            answer = result.get("output", "I couldn't generate an answer. Please try rephrasing.")
            logger.info(f"📤 [{session_id}] Answer: {answer[:200]}...")  # Log first 200 chars

            return {
                "answer": answer,
                "session_id": session_id,
                "status": "success",
            }

        except ValueError as e:
            # Typically a parsing error from the LLM
            logger.warning(f"⚠️ Parsing error for session {session_id}: {e}")
            return {
                "answer": "I had trouble understanding the database response. Could you rephrase your question?",
                "session_id": session_id,
                "status": "error",
                "error_type": "parsing_error",
            }

        except Exception as e:
            logger.error(f"❌ Agent error for session {session_id}: {e}", exc_info=True)
            return {
                "answer": "I encountered an unexpected error while looking up that information. Please try again.",
                "session_id": session_id,
                "status": "error",
                "error_type": "agent_error",
            }


# ── Module-level singleton ─────────────────────────────────────────────────────
# One agent instance shared across all HTTP requests.
# This avoids re-creating the LLM and DB connection on every request.
retail_agent = RetailChatAgent()
