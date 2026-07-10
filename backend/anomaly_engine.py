"""
Anomaly Detection Engine.
Combines rule-based detection with statistical (IQR) outlier detection.
Each anomaly is assigned a severity score 0-10.
"""
import pandas as pd
import numpy as np
import logging
from typing import List, Dict, Any

from config import (
    HIGH_PRIORITY_UNRESOLVED_THRESHOLD_HRS,
    CRITICAL_PRIORITY_UNRESOLVED_THRESHOLD_HRS,
    IQR_MULTIPLIER,
)

logger = logging.getLogger(__name__)


def _severity(base: float, multiplier: float = 1.0) -> float:
    """Clamp severity to 0-10 range."""
    return round(min(10.0, max(0.1, base * multiplier)), 2)


def detect_anomalies(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """
    Run all anomaly detectors and return a deduplicated, severity-ranked list.
    """
    anomalies: List[Dict[str, Any]] = []
    seen_ids: Dict[str, float] = {}  # ticket_id → max severity

    def add(ticket_id, row, anomaly_type, reason, severity):
        record = {
            "ticket_id": ticket_id,
            "created_at": str(row["created_at"]),
            "category": row["category"],
            "priority": row["priority"],
            "status": row["status"],
            "response_time_hrs": None if pd.isna(row["response_time_hrs"]) else float(row["response_time_hrs"]),
            "resolution_time_hrs": None if pd.isna(row["resolution_time_hrs"]) else float(row["resolution_time_hrs"]),
            "agent_id": row["agent_id"],
            "customer_rating": None if pd.isna(row["customer_rating"]) else float(row["customer_rating"]),
            "issue_summary": row["issue_summary"],
            "anomaly_type": anomaly_type,
            "anomaly_reason": reason,
            "severity_score": severity,
        }
        # If this ticket was already flagged, keep the higher severity record
        if ticket_id not in seen_ids or seen_ids[ticket_id] < severity:
            seen_ids[ticket_id] = severity
            # Replace existing entry or append
            for i, a in enumerate(anomalies):
                if a["ticket_id"] == ticket_id and a["anomaly_type"] == anomaly_type:
                    anomalies[i] = record
                    return
            anomalies.append(record)

    # ── Rule 1: Critical tickets unresolved > CRITICAL threshold ──────────────
    mask = (
        (df["priority"] == "Critical")
        & (df["status"].isin(["Open", "Escalated"]))
        & (df["age_hrs"] > CRITICAL_PRIORITY_UNRESOLVED_THRESHOLD_HRS)
    )
    for _, row in df[mask].iterrows():
        age = row["age_hrs"]
        sev = _severity(9.0 + min(1.0, (age - CRITICAL_PRIORITY_UNRESOLVED_THRESHOLD_HRS) / 24))
        add(
            row["ticket_id"], row,
            "UNRESOLVED_CRITICAL",
            f"Critical ticket unresolved for {age:.1f} hrs (threshold: {CRITICAL_PRIORITY_UNRESOLVED_THRESHOLD_HRS} hrs)",
            sev,
        )

    # ── Rule 2: High tickets unresolved > HIGH threshold ─────────────────────
    mask = (
        (df["priority"] == "High")
        & (df["status"].isin(["Open", "Escalated"]))
        & (df["age_hrs"] > HIGH_PRIORITY_UNRESOLVED_THRESHOLD_HRS)
    )
    for _, row in df[mask].iterrows():
        age = row["age_hrs"]
        sev = _severity(7.0 + min(1.5, (age - HIGH_PRIORITY_UNRESOLVED_THRESHOLD_HRS) / 48))
        add(
            row["ticket_id"], row,
            "UNRESOLVED_HIGH_PRIORITY",
            f"High priority ticket unresolved for {age:.1f} hrs (threshold: {HIGH_PRIORITY_UNRESOLVED_THRESHOLD_HRS} hrs)",
            sev,
        )

    # ── Rule 3: Statistical outlier in resolution_time_hrs (IQR method) ───────
    resolved = df[df["resolution_time_hrs"].notna() & (df["resolution_time_hrs"] > 0)]
    if len(resolved) > 10:
        q1 = resolved["resolution_time_hrs"].quantile(0.25)
        q3 = resolved["resolution_time_hrs"].quantile(0.75)
        iqr = q3 - q1
        upper_fence = q3 + IQR_MULTIPLIER * iqr
        outliers = resolved[resolved["resolution_time_hrs"] > upper_fence]
        for _, row in outliers.iterrows():
            rt = row["resolution_time_hrs"]
            sev = _severity(5.0 + min(4.0, (rt - upper_fence) / upper_fence * 5))
            add(
                row["ticket_id"], row,
                "SLOW_RESOLUTION",
                f"Resolution time {rt:.1f} hrs exceeds IQR upper fence of {upper_fence:.1f} hrs",
                sev,
            )

    # ── Rule 4: Statistical outlier in response_time_hrs ─────────────────────
    has_resp = df[df["response_time_hrs"].notna() & (df["response_time_hrs"] > 0)]
    if len(has_resp) > 10:
        q1r = has_resp["response_time_hrs"].quantile(0.25)
        q3r = has_resp["response_time_hrs"].quantile(0.75)
        iqrr = q3r - q1r
        upper_fence_r = q3r + IQR_MULTIPLIER * iqrr
        outliers_r = has_resp[has_resp["response_time_hrs"] > upper_fence_r]
        for _, row in outliers_r.iterrows():
            rt = row["response_time_hrs"]
            sev = _severity(4.0 + min(3.0, (rt - upper_fence_r) / upper_fence_r * 4))
            add(
                row["ticket_id"], row,
                "SLOW_RESPONSE",
                f"Response time {rt:.1f} hrs exceeds IQR upper fence of {upper_fence_r:.1f} hrs",
                sev,
            )

    # ── Rule 5: Low customer rating on critical tickets ───────────────────────
    low_rating = df[
        (df["customer_rating"].notna())
        & (df["customer_rating"] <= 2)
        & (df["priority"].isin(["Critical", "High"]))
    ]
    for _, row in low_rating.iterrows():
        sev = _severity(6.0 if row["priority"] == "Critical" else 4.5)
        add(
            row["ticket_id"], row,
            "LOW_RATING_HIGH_PRIORITY",
            f"Rating of {int(row['customer_rating'])}/5 on {row['priority']} priority ticket",
            sev,
        )

    # ── Rule 6: Escalated tickets with no resolution ──────────────────────────
    escalated_old = df[
        (df["status"] == "Escalated")
        & (df["age_hrs"] > 48)
    ]
    for _, row in escalated_old.iterrows():
        age = row["age_hrs"]
        sev = _severity(6.5 + min(1.5, age / 168))
        add(
            row["ticket_id"], row,
            "STALE_ESCALATED",
            f"Escalated ticket stagnant for {age:.1f} hrs without resolution",
            sev,
        )

    # Sort by severity descending
    anomalies.sort(key=lambda x: x["severity_score"], reverse=True)

    # Build summary
    return anomalies


def build_anomaly_summary(anomalies: List[Dict[str, Any]]) -> dict:
    type_counts = {}
    for a in anomalies:
        t = a["anomaly_type"]
        type_counts[t] = type_counts.get(t, 0) + 1

    critical_count = sum(1 for a in anomalies if a["severity_score"] >= 8)
    high_count = sum(1 for a in anomalies if 5 <= a["severity_score"] < 8)
    medium_count = sum(1 for a in anomalies if a["severity_score"] < 5)

    return {
        "by_type": type_counts,
        "critical_severity": critical_count,
        "high_severity": high_count,
        "medium_severity": medium_count,
    }
