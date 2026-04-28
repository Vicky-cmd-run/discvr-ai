from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator


class QueryRequest(BaseModel):
    user_id: int = Field(..., gt=0)
    question: str = Field(..., min_length=3, max_length=240)

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        cleaned = " ".join(value.split()).strip()
        if len(cleaned) < 3:
            raise ValueError("Question must contain at least 3 non-space characters.")
        return cleaned


class QueryResponse(BaseModel):
    question: str
    normalized_question: str
    query_kind: str
    sql: str
    parameters: list[str]
    rows: list[dict[str, Any]]
    row_count: int
    insight: str
    cache_hit: bool
    request_hash: str
    execution_time_ms: float


class HealthResponse(BaseModel):
    status: str
    database_ready: bool
    cache: dict[str, Any]
