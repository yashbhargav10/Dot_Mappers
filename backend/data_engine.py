"""
Data Engine: CSV ingestion, SQLite storage, and Pandas-based analytics.
"""
import sqlite3
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Optional
import logging

from config import CSV_PATH, DB_PATH

logger = logging.getLogger(__name__)


class DataEngine:
    """Manages data ingestion from CSV into SQLite and exposes query utilities."""

    def __init__(self):
        self.df: Optional[pd.DataFrame] = None
        self.conn: Optional[sqlite3.Connection] = None
        self._load()

    def _load(self):
        """Load CSV into pandas DataFrame and persist to SQLite."""
        logger.info(f"Loading data from {CSV_PATH}")
        self.df = pd.read_csv(CSV_PATH)

        # ── Clean & type-cast ─────────────────────────────────────────────────
        self.df.columns = self.df.columns.str.strip()
        self.df["created_at"] = pd.to_datetime(self.df["created_at"], errors="coerce")
        self.df["response_time_hrs"] = pd.to_numeric(self.df["response_time_hrs"], errors="coerce")
        self.df["resolution_time_hrs"] = pd.to_numeric(self.df["resolution_time_hrs"], errors="coerce")
        self.df["customer_rating"] = pd.to_numeric(self.df["customer_rating"], errors="coerce")
        self.df["priority"] = self.df["priority"].str.strip()
        self.df["status"] = self.df["status"].str.strip()
        self.df["category"] = self.df["category"].str.strip()

        # Derived columns
        self.df["age_hrs"] = (
            pd.Timestamp.now() - self.df["created_at"]
        ).dt.total_seconds() / 3600

        self.df["created_date"] = self.df["created_at"].dt.date
        self.df["created_month"] = self.df["created_at"].dt.to_period("M").astype(str)

        # ── Persist to SQLite ─────────────────────────────────────────────────
        self.conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        # Export a clean version (no complex types) to SQLite
        export_df = self.df.copy()
        export_df["created_at"] = export_df["created_at"].astype(str)
        export_df["created_date"] = export_df["created_date"].astype(str)
        export_df.to_sql("tickets", self.conn, if_exists="replace", index=False)
        self.conn.commit()
        logger.info(f"Loaded {len(self.df)} tickets into SQLite")

    def run_sql(self, sql: str) -> pd.DataFrame:
        """Execute arbitrary SQL against the tickets table."""
        return pd.read_sql_query(sql, self.conn)

    def get_schema_description(self) -> str:
        """Return a human-readable schema description for LLM context."""
        return """
SQLite table name: tickets

Columns:
  ticket_id          TEXT    -- Unique identifier e.g. TKT-001
  created_at         TEXT    -- ISO datetime string e.g. '2024-01-03 09:12:00'
  category           TEXT    -- One of: Billing, Technical, General
  priority           TEXT    -- One of: Low, Medium, High, Critical
  status             TEXT    -- One of: Open, Resolved, Escalated
  response_time_hrs  REAL    -- Hours from creation to first response (may be NULL)
  resolution_time_hrs REAL   -- Hours to resolution (NULL if unresolved)
  agent_id           TEXT    -- e.g. AGT-04
  customer_rating    REAL    -- 1-5 (NULL if unresolved)
  issue_summary      TEXT    -- Free text description
  age_hrs            REAL    -- Hours since ticket was created (computed)
  created_date       TEXT    -- Date only e.g. '2024-01-03'
  created_month      TEXT    -- Year-month e.g. '2024-01'

Common filters:
  Unresolved tickets: status IN ('Open', 'Escalated')
  High priority unresolved: priority IN ('High','Critical') AND status IN ('Open','Escalated')
""".strip()

    def get_sample_rows(self, n: int = 3) -> str:
        """Return a few sample rows as string for LLM context."""
        return self.df.head(n)[
            ["ticket_id", "category", "priority", "status",
             "resolution_time_hrs", "agent_id", "customer_rating"]
        ].to_string(index=False)

    def aggregate_stats(self) -> dict:
        """Compute all aggregate statistics."""
        df = self.df
        total = len(df)

        by_status = df["status"].value_counts().to_dict()
        by_category = df["category"].value_counts().to_dict()
        by_priority = df["priority"].value_counts().to_dict()

        resolved = df[df["status"] == "Resolved"]

        # Agent leaderboard
        agent_stats = []
        for agent_id, grp in df.groupby("agent_id"):
            resolved_grp = grp[grp["status"] == "Resolved"]
            agent_stats.append({
                "agent_id": agent_id,
                "tickets_handled": len(grp),
                "tickets_resolved": len(resolved_grp),
                "avg_resolution_hrs": round(resolved_grp["resolution_time_hrs"].mean(), 2)
                    if len(resolved_grp) > 0 else None,
                "avg_customer_rating": round(resolved_grp["customer_rating"].mean(), 2)
                    if len(resolved_grp) > 0 else None,
                "resolution_rate": round(len(resolved_grp) / len(grp) * 100, 1),
            })
        agent_stats.sort(key=lambda x: (x["avg_customer_rating"] or 0), reverse=True)

        # Tickets over time (by month)
        monthly = df.groupby("created_month").size().reset_index(name="count")
        tickets_over_time = monthly.sort_values("created_month").to_dict(orient="records")

        return {
            "total_tickets": total,
            "open_tickets": by_status.get("Open", 0),
            "resolved_tickets": by_status.get("Resolved", 0),
            "escalated_tickets": by_status.get("Escalated", 0),
            "avg_resolution_time_hrs": round(df["resolution_time_hrs"].mean(), 2) if not df["resolution_time_hrs"].isna().all() else None,
            "avg_response_time_hrs": round(df["response_time_hrs"].mean(), 2) if not df["response_time_hrs"].isna().all() else None,
            "avg_customer_rating": round(df["customer_rating"].mean(), 2) if not df["customer_rating"].isna().all() else None,
            "by_category": by_category,
            "by_priority": by_priority,
            "by_status": by_status,
            "agent_leaderboard": agent_stats,
            "tickets_over_time": tickets_over_time,
        }

    def get_tickets_paginated(
        self,
        page: int = 1,
        page_size: int = 20,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        category: Optional[str] = None,
        search: Optional[str] = None,
    ) -> dict:
        """Return paginated and filtered tickets."""
        df = self.df.copy()

        if status:
            df = df[df["status"].str.lower() == status.lower()]
        if priority:
            df = df[df["priority"].str.lower() == priority.lower()]
        if category:
            df = df[df["category"].str.lower() == category.lower()]
        if search:
            mask = (
                df["ticket_id"].str.contains(search, case=False, na=False)
                | df["issue_summary"].str.contains(search, case=False, na=False)
                | df["agent_id"].str.contains(search, case=False, na=False)
            )
            df = df[mask]

        total = len(df)
        start = (page - 1) * page_size
        end = start + page_size
        page_df = df.iloc[start:end]

        tickets = []
        for _, row in page_df.iterrows():
            tickets.append({
                "ticket_id": row["ticket_id"],
                "created_at": str(row["created_at"]),
                "category": row["category"],
                "priority": row["priority"],
                "status": row["status"],
                "response_time_hrs": None if pd.isna(row["response_time_hrs"]) else float(row["response_time_hrs"]),
                "resolution_time_hrs": None if pd.isna(row["resolution_time_hrs"]) else float(row["resolution_time_hrs"]),
                "agent_id": row["agent_id"],
                "customer_rating": None if pd.isna(row["customer_rating"]) else float(row["customer_rating"]),
                "issue_summary": row["issue_summary"],
            })

        return {"total": total, "page": page, "page_size": page_size, "tickets": tickets}

    def reload(self):
        """Hot-reload data from CSV."""
        if self.conn:
            self.conn.close()
        self._load()
