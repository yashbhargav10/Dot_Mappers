"""
FastAPI application entry point.
Exposes: /health, /query, /anomalies, /stats, /tickets, /reload
"""
import time
import logging
from typing import Optional

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import json

from config import API_TITLE, API_VERSION, CORS_ORIGINS, GROQ_API_KEY, GROQ_MODEL
from models import (
    QueryRequest, QueryResponse,
    AnomalyResponse, AnomalyRecord,
    TicketsResponse,
    StatsResponse, AgentStat,
    HealthResponse,
)
from data_engine import DataEngine
from anomaly_engine import detect_anomalies, build_anomaly_summary
from llm_engine import query_with_llm

# ── Logging ────────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# ── App Setup ──────────────────────────────────────────────────────────────────
app = FastAPI(
    title=API_TITLE,
    version=API_VERSION,
    description="AI-powered customer support ticket analysis system.",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Startup ────────────────────────────────────────────────────────────────────
START_TIME = time.time()
data_engine = DataEngine()

logger.info(f"Data engine loaded: {len(data_engine.df)} tickets")


# ── Routes ─────────────────────────────────────────────────────────────────────

@app.get("/health", response_model=HealthResponse, tags=["System"])
def health_check():
    """Health check endpoint. Returns system status and configuration."""
    return {
        "status": "ok",
        "version": API_VERSION,
        "total_records": len(data_engine.df),
        "uptime_seconds": round(time.time() - START_TIME, 2),
        "llm_model": GROQ_MODEL,
        "groq_configured": bool(GROQ_API_KEY),
    }


@app.post("/query", response_model=QueryResponse, tags=["AI"])
def natural_language_query(req: QueryRequest):
    """
    Answer a natural language question about the support ticket data.
    Uses an LLM to generate SQL then synthesizes a human-readable answer.
    """
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    t0 = time.time()
    answer, sql_used, rows_returned = query_with_llm(
        question=req.question,
        schema=data_engine.get_schema_description(),
        sample_rows=data_engine.get_sample_rows(),
        run_sql_fn=data_engine.run_sql,
    )
    elapsed_ms = round((time.time() - t0) * 1000, 2)

    return {
        "question": req.question,
        "answer": answer,
        "sql_used": sql_used,
        "rows_returned": rows_returned,
        "execution_time_ms": elapsed_ms,
    }


@app.get("/anomalies", response_model=AnomalyResponse, tags=["Analytics"])
def get_anomalies(
    min_severity: float = Query(0.0, ge=0, le=10, description="Minimum severity score filter"),
    anomaly_type: Optional[str] = Query(None, description="Filter by anomaly type"),
    limit: int = Query(100, ge=1, le=500),
):
    """
    Detect and return all anomalies in the dataset.
    Anomaly types: UNRESOLVED_CRITICAL, UNRESOLVED_HIGH_PRIORITY, SLOW_RESOLUTION,
                   SLOW_RESPONSE, LOW_RATING_HIGH_PRIORITY, STALE_ESCALATED
    """
    anomalies = detect_anomalies(data_engine.df)

    # Apply filters
    if min_severity > 0:
        anomalies = [a for a in anomalies if a["severity_score"] >= min_severity]
    if anomaly_type:
        anomalies = [a for a in anomalies if a["anomaly_type"] == anomaly_type]

    anomalies = anomalies[:limit]
    summary = build_anomaly_summary(anomalies)

    return {
        "total_anomalies": len(anomalies),
        "anomalies": anomalies,
        "summary": summary,
    }


@app.get("/stats", response_model=StatsResponse, tags=["Analytics"])
def get_statistics():
    """
    Return comprehensive aggregate statistics:
    totals, averages, breakdowns by category/priority/status, agent leaderboard.
    """
    stats = data_engine.aggregate_stats()
    # Convert agent_leaderboard to AgentStat models
    return stats


@app.get("/tickets", response_model=TicketsResponse, tags=["Data"])
def get_tickets(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None, description="Filter by status: Open, Resolved, Escalated"),
    priority: Optional[str] = Query(None, description="Filter by priority: Low, Medium, High, Critical"),
    category: Optional[str] = Query(None, description="Filter by category: Billing, Technical, General"),
    search: Optional[str] = Query(None, description="Search in ticket_id, issue_summary, agent_id"),
):
    """
    Return paginated, filterable ticket list.
    Supports filtering by status, priority, category, and free-text search.
    """
    return data_engine.get_tickets_paginated(
        page=page,
        page_size=page_size,
        status=status,
        priority=priority,
        category=category,
        search=search,
    )


@app.post("/reload", tags=["System"])
def reload_data():
    """Hot-reload data from CSV without restarting the server."""
    data_engine.reload()
    return {"message": f"Reloaded {len(data_engine.df)} tickets from CSV."}


# ── Entry point ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
