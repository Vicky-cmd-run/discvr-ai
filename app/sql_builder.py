from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.parser import QueryInterpretation


@dataclass
class SQLQuery:
    sql: str
    parameters: tuple[Any, ...]


def build_sql(interpretation: QueryInterpretation) -> SQLQuery:
    where_clauses = ["user_id = ?", "transaction_date >= ?", "transaction_date < ?"]
    parameters: list[Any] = [
        interpretation.user_id,
        interpretation.date_range.start,
        interpretation.date_range.end,
    ]

    if interpretation.category:
        where_clauses.append("category = ?")
        parameters.append(interpretation.category)

    if interpretation.merchant:
        where_clauses.append("LOWER(merchant) = ?")
        parameters.append(interpretation.merchant.lower())

    where_sql = " WHERE " + " AND ".join(where_clauses)

    if interpretation.query_kind == "total_spend":
        return SQLQuery(
            sql=(
                "SELECT ROUND(COALESCE(SUM(amount), 0), 2) AS total_amount "
                "FROM transactions" + where_sql
            ),
            parameters=tuple(parameters),
        )

    if interpretation.query_kind == "average_spend":
        return SQLQuery(
            sql=(
                "SELECT ROUND(COALESCE(AVG(amount), 0), 2) AS average_amount, "
                "COUNT(*) AS transaction_count "
                "FROM transactions" + where_sql
            ),
            parameters=tuple(parameters),
        )

    if interpretation.query_kind == "transaction_count":
        return SQLQuery(
            sql="SELECT COUNT(*) AS transaction_count FROM transactions" + where_sql,
            parameters=tuple(parameters),
        )

    if interpretation.query_kind == "spend_by_category":
        return SQLQuery(
            sql=(
                "SELECT category, ROUND(SUM(amount), 2) AS total_amount, COUNT(*) AS transaction_count "
                "FROM transactions"
                + where_sql
                + " GROUP BY category ORDER BY total_amount DESC"
            ),
            parameters=tuple(parameters),
        )

    if interpretation.query_kind == "spend_by_merchant":
        return SQLQuery(
            sql=(
                "SELECT merchant, ROUND(SUM(amount), 2) AS total_amount, COUNT(*) AS transaction_count "
                "FROM transactions"
                + where_sql
                + " GROUP BY merchant ORDER BY total_amount DESC LIMIT 10"
            ),
            parameters=tuple(parameters),
        )

    raise ValueError("Unsupported query kind.")

