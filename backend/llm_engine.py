"""
LLM Engine: Groq API integration with SQL generation and natural language answering.
Falls back gracefully to pandas-based answering if Groq is not configured.
"""
import json
import re
import time
import logging
from typing import Tuple, Optional

import pandas as pd

from config import GROQ_API_KEY, GROQ_MODEL, GROQ_BASE_URL

logger = logging.getLogger(__name__)

# Lazy import so the app works without openai package if Groq not configured
_groq_client = None


def _get_client():
    global _groq_client
    if _groq_client is None and GROQ_API_KEY:
        try:
            from openai import OpenAI
            _groq_client = OpenAI(api_key=GROQ_API_KEY, base_url=GROQ_BASE_URL)
        except ImportError:
            logger.warning("openai package not installed; LLM features disabled.")
    return _groq_client


SYSTEM_PROMPT = """You are an expert SQL analyst and data assistant for a customer support ticket system.

You have access to a SQLite database with the following schema:
{schema}

Sample rows:
{sample_rows}

Your job is to:
1. Understand the user's natural language question about support tickets.
2. Generate a valid SQLite SQL query to answer it.
3. Return ONLY a JSON object in this exact format:
{{
  "sql": "<valid SQLite SQL query>",
  "explanation": "<brief explanation of what the query does>"
}}

Rules:
- ALWAYS use the table name: tickets
- For date comparisons, use strftime() or string comparison on created_at
- 'Unresolved' means status IN ('Open', 'Escalated')
- For averages/counts that may have NULLs, use proper NULL handling
- Return ONLY the JSON, no markdown fences, no extra text
- The SQL must be a SELECT query only (no INSERT/UPDATE/DELETE)
- For questions about "this week" or "this month", use age_hrs or created_month columns
"""

ANSWER_PROMPT = """You are a helpful customer support data analyst.

The user asked: "{question}"

The SQL query used was:
{sql}

The query returned {row_count} rows. Here are the results:
{results}

Please provide a clear, concise, business-friendly answer to the user's question based on these results.
- Be specific with numbers
- Highlight any key insights
- Keep it to 2-4 sentences
- Do NOT mention SQL or technical details
"""


def _clean_sql(raw: str) -> str:
    """Strip markdown code fences from SQL if present."""
    raw = raw.strip()
    raw = re.sub(r"^```(?:sql)?", "", raw, flags=re.IGNORECASE).strip()
    raw = re.sub(r"```$", "", raw).strip()
    return raw


def query_with_llm(
    question: str,
    schema: str,
    sample_rows: str,
    run_sql_fn,
) -> Tuple[str, Optional[str], Optional[int]]:
    """
    Use LLM to generate SQL, execute it, then summarize results.
    Returns: (answer, sql_used, rows_returned)
    """
    client = _get_client()

    if not client:
        return _fallback_answer(question, run_sql_fn)

    try:
        # ── Step 1: Generate SQL ───────────────────────────────────────────────
        sys_prompt = SYSTEM_PROMPT.format(schema=schema, sample_rows=sample_rows)
        sql_response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": question},
            ],
            temperature=0.1,
            max_tokens=512,
        )
        raw_json = sql_response.choices[0].message.content.strip()

        # Parse the JSON
        # Handle possible markdown wrapping
        if raw_json.startswith("```"):
            raw_json = re.sub(r"^```(?:json)?", "", raw_json, flags=re.IGNORECASE).strip()
            raw_json = re.sub(r"```$", "", raw_json).strip()

        parsed = json.loads(raw_json)
        sql = _clean_sql(parsed.get("sql", ""))

        if not sql.upper().strip().startswith("SELECT"):
            raise ValueError(f"LLM returned non-SELECT SQL: {sql[:100]}")

        # ── Step 2: Execute SQL ────────────────────────────────────────────────
        try:
            result_df = run_sql_fn(sql)
        except Exception as e:
            logger.error(f"SQL execution error: {e} for SQL: {sql}")
            return _fallback_answer(question, run_sql_fn)

        rows_returned = len(result_df)
        results_str = result_df.head(20).to_string(index=False) if rows_returned > 0 else "(no results)"

        # ── Step 3: Generate natural language answer ───────────────────────────
        answer_prompt = ANSWER_PROMPT.format(
            question=question,
            sql=sql,
            row_count=rows_returned,
            results=results_str,
        )
        answer_response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "user", "content": answer_prompt},
            ],
            temperature=0.3,
            max_tokens=512,
        )
        answer = answer_response.choices[0].message.content.strip()
        return answer, sql, rows_returned

    except json.JSONDecodeError as e:
        logger.error(f"JSON parse error from LLM: {e}. Raw: {raw_json[:200]}")
        return _fallback_answer(question, run_sql_fn)
    except Exception as e:
        logger.error(f"LLM query error: {e}")
        return _fallback_answer(question, run_sql_fn)


def _fallback_answer(question: str, run_sql_fn) -> Tuple[str, Optional[str], Optional[int]]:
    """
    Simple keyword-based fallback when LLM is unavailable.
    Handles the most common queries from the assessment spec.
    """
    q = question.lower()

    try:
        if "open" in q and ("how many" in q or "count" in q):
            sql = "SELECT COUNT(*) as count FROM tickets WHERE status = 'Open'"
            df = run_sql_fn(sql)
            return f"There are {df.iloc[0,0]} open tickets.", sql, 1

        if "critical" in q and "unresolved" in q:
            sql = "SELECT COUNT(*) as count FROM tickets WHERE priority = 'Critical' AND status IN ('Open','Escalated')"
            df = run_sql_fn(sql)
            return f"There are {df.iloc[0,0]} unresolved critical tickets.", sql, 1

        if "agent" in q and ("most" in q or "highest" in q) and "resolved" in q:
            sql = "SELECT agent_id, COUNT(*) as resolved FROM tickets WHERE status='Resolved' GROUP BY agent_id ORDER BY resolved DESC LIMIT 1"
            df = run_sql_fn(sql)
            if len(df) > 0:
                return f"Agent {df.iloc[0]['agent_id']} resolved the most tickets ({int(df.iloc[0]['resolved'])}).", sql, 1

        if "average" in q and "rating" in q:
            if "technical" in q:
                sql = "SELECT ROUND(AVG(customer_rating), 2) as avg_rating FROM tickets WHERE category='Technical' AND customer_rating IS NOT NULL"
            else:
                sql = "SELECT ROUND(AVG(customer_rating), 2) as avg_rating FROM tickets WHERE customer_rating IS NOT NULL"
            df = run_sql_fn(sql)
            return f"The average customer rating is {df.iloc[0,0]}.", sql, 1

        if "lowest" in q and "rating" in q and "agent" in q:
            sql = "SELECT agent_id, ROUND(AVG(customer_rating),2) as avg_rating FROM tickets WHERE customer_rating IS NOT NULL GROUP BY agent_id ORDER BY avg_rating ASC LIMIT 1"
            df = run_sql_fn(sql)
            if len(df) > 0:
                return f"Agent {df.iloc[0]['agent_id']} has the lowest average rating of {df.iloc[0]['avg_rating']}.", sql, 1

        if "12 hour" in q or "12hrs" in q or "12 hrs" in q:
            sql = "SELECT COUNT(*) as count FROM tickets WHERE priority='Critical' AND resolution_time_hrs > 12 AND status='Resolved'"
            df = run_sql_fn(sql)
            return f"There are {df.iloc[0,0]} critical tickets that took more than 12 hours to resolve.", sql, 1

    except Exception as e:
        logger.error(f"Fallback answer error: {e}")

    return (
        "I couldn't generate an automated answer. Please configure a GROQ_API_KEY for full LLM-powered responses.",
        None,
        None,
    )
