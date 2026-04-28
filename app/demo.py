from __future__ import annotations

from app.db import run_query
from app.insights import generate_insight, summarize_rows
from app.parser import parse_question
from app.seed import ensure_database
from app.sql_builder import build_sql


def run_demo_question(user_id: int, question: str) -> dict[str, object]:
    ensure_database()
    interpretation = parse_question(question, user_id)
    sql_query = build_sql(interpretation)
    rows = run_query(sql_query.sql, sql_query.parameters)
    return {
        "question": question,
        "sql": sql_query.sql,
        "parameters": sql_query.parameters,
        "rows": summarize_rows(rows),
        "insight": generate_insight(question, rows, interpretation.query_kind),
    }
