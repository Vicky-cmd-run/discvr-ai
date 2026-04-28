from __future__ import annotations

from contextlib import asynccontextmanager
from hashlib import sha256
from time import perf_counter

from fastapi import FastAPI, HTTPException

from app.cache import InMemoryTTLCache
from app.db import DB_PATH, run_query
from app.insights import generate_insight, summarize_rows
from app.parser import QueryInterpretation, parse_question
from app.schemas import HealthResponse, QueryRequest, QueryResponse
from app.seed import ensure_database
from app.sql_builder import build_sql


cache = InMemoryTTLCache(max_size=256, ttl_seconds=600)


@asynccontextmanager
async def lifespan(_: FastAPI):
    ensure_database()
    yield


app = FastAPI(
    title="Intelligent Query & Insight Engine",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        database_ready=DB_PATH.exists(),
        cache=cache.stats(),
    )


@app.get("/capabilities")
def capabilities() -> dict[str, object]:
    return {
        "supported_categories": ["food", "travel", "shopping", "bills", "entertainment", "health"],
        "supported_queries": [
            "total_spend",
            "average_spend",
            "transaction_count",
            "spend_by_category",
            "spend_by_merchant",
        ],
        "sample_questions": [
            "How much did I spend on restaurants last month?",
            "Show my category breakdown this week",
            "Which merchant did I spend the most at in the last 30 days?",
            "What is my average spend on travel this month?",
            "How many transactions did I make yesterday?",
        ],
    }


@app.post("/query", response_model=QueryResponse)
def query_transactions(request: QueryRequest) -> QueryResponse:
    started_at = perf_counter()
    normalized_question = request.question.strip().lower()
    request_hash = sha256(f"{request.user_id}:{normalized_question}".encode("utf-8")).hexdigest()[:12]
    cache_key = f"{request.user_id}:{normalized_question}"
    cached = cache.get(cache_key)
    if cached is not None:
        return QueryResponse(**cached, cache_hit=True)

    try:
        interpretation: QueryInterpretation = parse_question(request.question, request.user_id)
        sql_query = build_sql(interpretation)
        rows = run_query(sql_query.sql, sql_query.parameters)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover - defensive path
        raise HTTPException(status_code=500, detail=f"Unexpected query failure: {exc}") from exc

    insight = generate_insight(request.question, rows, interpretation.query_kind)
    payload = {
        "question": request.question,
        "normalized_question": interpretation.normalized_question,
        "query_kind": interpretation.query_kind,
        "sql": sql_query.sql,
        "parameters": [str(value) for value in sql_query.parameters],
        "rows": summarize_rows(rows),
        "row_count": len(rows),
        "insight": insight,
        "request_hash": request_hash,
        "execution_time_ms": round((perf_counter() - started_at) * 1000, 2),
    }
    cache.set(cache_key, payload)
    return QueryResponse(**payload, cache_hit=False)
