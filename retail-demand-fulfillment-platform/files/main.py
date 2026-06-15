# ============================================================
# main.py — FastAPI Application Entry Point
# Place at: retail_chatbot/main.py
# ============================================================
# This is the file you run to start the server:
#   uvicorn main:app --reload --port 8000
#
# It wires together: FastAPI, CORS, routers, startup logic,
# exception handlers, and logging.
# ============================================================

import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.routes.chat import router as chat_router
from app.agent import retail_agent
from app.database import test_connection

# ── Logging Setup ──────────────────────────────────────────────────────────────
# Configure logging before anything else so we capture startup messages
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),  # Print to console
        # To also log to a file, uncomment:
        # logging.FileHandler("chatbot.log"),
    ],
)
logger = logging.getLogger(__name__)


# ── Lifespan (Startup / Shutdown) ─────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Code here runs ONCE at startup, before accepting requests.
    The 'yield' separates startup (before) from shutdown (after).
    """
    logger.info("=" * 60)
    logger.info("🏪 Retail Demand & Fulfillment Intelligence Platform")
    logger.info("=" * 60)

    # 1. Test database connectivity on startup
    db_status = test_connection()
    if db_status["status"] == "error":
        logger.error(f"❌ Cannot connect to database: {db_status['message']}")
        logger.error("   Check your .env DB_* settings and ensure PostgreSQL is running")
        # We don't sys.exit here — let the app start so /health can report the error
    else:
        logger.info("✅ Database connection verified")

    # 2. Initialize the LangChain SQL Agent (loads schema, warms up LLM client)
    # This runs at startup so the first user request is fast
    try:
        retail_agent.initialize()
    except Exception as e:
        logger.error(f"❌ Agent initialization failed: {e}")
        logger.error("   Check your OPENAI_API_KEY in .env")

    logger.info(f"🌐 Server running on port {settings.app_port}")
    logger.info(f"📚 API docs: http://localhost:{settings.app_port}/docs")
    logger.info("=" * 60)

    yield  # ← App runs while waiting here

    # Shutdown logic (if needed, e.g., close DB pools)
    logger.info("👋 Shutting down Retail Chatbot...")


# ── FastAPI App ────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Retail Demand & Fulfillment Intelligence Platform",
    description="""
    AI-powered chatbot for retail analytics. Ask questions in plain English about:
    - Product inventory and availability
    - Order and shipment status  
    - Warehouse operations
    - Sales analytics and trends
    
    The AI automatically generates SQL queries against the PostgreSQL Data Warehouse.
    """,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",       # Swagger UI at http://localhost:8000/docs
    redoc_url="/redoc",     # ReDoc at http://localhost:8000/redoc
)


# ── CORS Middleware ────────────────────────────────────────────────────────────
# REQUIRED for the React frontend to call this API.
# In production, replace "*" with your actual frontend domain.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",    # React dev server (Create React App)
        "http://localhost:5173",    # React dev server (Vite)
        "http://localhost:4200",    # Angular dev server
        "*",                        # ← Change this in production!
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Global Exception Handler ───────────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Catches any unhandled exception and returns a clean JSON error response.
    Without this, FastAPI would return a raw 500 error to the frontend.
    """
    logger.error(f"Unhandled exception on {request.method} {request.url}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": "An unexpected error occurred. Please try again.",
        },
    )


# ── Mount Routers ──────────────────────────────────────────────────────────────
# All chat routes are defined in app/routes/chat.py
app.include_router(chat_router)


# ── Root Endpoint ──────────────────────────────────────────────────────────────
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint — confirms the API is running"""
    return {
        "message": "🏪 Retail Intelligence Chatbot API is running",
        "docs": "/docs",
        "health": "/api/health",
        "chat": "POST /api/chat",
    }
