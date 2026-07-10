"""
Configuration for the AI Support Ticket System.
Set GROQ_API_KEY as an environment variable or in a .env file.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the same directory as this file
load_dotenv(Path(__file__).parent / ".env")

# ─── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
CSV_PATH = BASE_DIR / "support_tickets.csv"
DB_PATH = BASE_DIR / "tickets.db"

# ─── LLM ──────────────────────────────────────────────────────────────────────
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = "llama-3.3-70b-versatile"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"

# ─── Anomaly Thresholds ────────────────────────────────────────────────────────
# Tickets older than these hours without resolution are flagged
HIGH_PRIORITY_UNRESOLVED_THRESHOLD_HRS = 24
CRITICAL_PRIORITY_UNRESOLVED_THRESHOLD_HRS = 12

# IQR multiplier for statistical outlier detection
IQR_MULTIPLIER = 1.5

# ─── API ──────────────────────────────────────────────────────────────────────
API_VERSION = "1.0.0"
API_TITLE = "AI Support Ticket System"
CORS_ORIGINS = ["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"]
