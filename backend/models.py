"""
Pydantic models for request/response validation.
"""
from typing import Optional, List, Any
from pydantic import BaseModel
from datetime import datetime


class QueryRequest(BaseModel):
    question: str
    stream: bool = False


class QueryResponse(BaseModel):
    question: str
    answer: str
    sql_used: Optional[str] = None
    rows_returned: Optional[int] = None
    execution_time_ms: float


class AnomalyRecord(BaseModel):
    ticket_id: str
    created_at: str
    category: str
    priority: str
    status: str
    response_time_hrs: Optional[float]
    resolution_time_hrs: Optional[float]
    agent_id: str
    customer_rating: Optional[float]
    issue_summary: str
    anomaly_type: str
    anomaly_reason: str
    severity_score: float


class AnomalyResponse(BaseModel):
    total_anomalies: int
    anomalies: List[AnomalyRecord]
    summary: dict


class TicketRecord(BaseModel):
    ticket_id: str
    created_at: str
    category: str
    priority: str
    status: str
    response_time_hrs: Optional[float]
    resolution_time_hrs: Optional[float]
    agent_id: str
    customer_rating: Optional[float]
    issue_summary: str


class TicketsResponse(BaseModel):
    total: int
    page: int
    page_size: int
    tickets: List[TicketRecord]


class AgentStat(BaseModel):
    agent_id: str
    tickets_handled: int
    tickets_resolved: int
    avg_resolution_hrs: Optional[float]
    avg_customer_rating: Optional[float]
    resolution_rate: float


class StatsResponse(BaseModel):
    total_tickets: int
    open_tickets: int
    resolved_tickets: int
    escalated_tickets: int
    avg_resolution_time_hrs: Optional[float]
    avg_response_time_hrs: Optional[float]
    avg_customer_rating: Optional[float]
    by_category: dict
    by_priority: dict
    by_status: dict
    agent_leaderboard: List[AgentStat]
    tickets_over_time: List[dict]


class HealthResponse(BaseModel):
    status: str
    version: str
    total_records: int
    uptime_seconds: float
    llm_model: str
    groq_configured: bool
