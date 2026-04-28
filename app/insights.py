from __future__ import annotations

import json
import os
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def generate_insight(question: str, rows: list[dict[str, Any]], query_kind: str) -> str:
    llm_insight = _generate_llm_insight(question, rows, query_kind)
    if llm_insight:
        return llm_insight

    if not rows:
        return "No matching transactions were found for that question."

    first_row = rows[0]
    if query_kind == "total_spend":
        total = first_row.get("total_amount", 0)
        return f"For this question, the total spend is {total:.2f}."

    if query_kind == "average_spend":
        average = first_row.get("average_amount", 0)
        count = first_row.get("transaction_count", 0)
        return f"The average transaction amount is {average:.2f} across {count} matching transactions."

    if query_kind == "transaction_count":
        count = first_row.get("transaction_count", 0)
        return f"There are {count} matching transactions for this request."

    if query_kind in {"spend_by_category", "spend_by_merchant"}:
        label_key = "category" if query_kind == "spend_by_category" else "merchant"
        top_label = first_row.get(label_key, "Unknown")
        top_total = first_row.get("total_amount", 0)
        return (
            f"The highest spend is with {top_label} at {top_total:.2f}. "
            f"I found {len(rows)} grouped result rows."
        )

    return f"Returned {len(rows)} result rows for: {question}"


def summarize_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    summary: list[dict[str, Any]] = []
    for row in rows[:10]:
        cleaned: dict[str, Any] = {}
        for key, value in row.items():
            cleaned[key] = round(value, 2) if isinstance(value, float) else value
        summary.append(cleaned)
    return summary


def _generate_llm_insight(question: str, rows: list[dict[str, Any]], query_kind: str) -> str | None:
    api_url = os.getenv("LLM_API_URL")
    model = os.getenv("LLM_MODEL")
    api_key = os.getenv("LLM_API_KEY")
    if not api_url or not model:
        return None

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You summarize financial query results in one short, precise sentence. "
                    "Do not invent values."
                ),
            },
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "question": question,
                        "query_kind": query_kind,
                        "rows": summarize_rows(rows),
                    }
                ),
            },
        ],
        "temperature": 0.2,
    }
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    request = Request(
        api_url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urlopen(request, timeout=5) as response:
            body = json.loads(response.read().decode("utf-8"))
        return body["choices"][0]["message"]["content"].strip()
    except (HTTPError, URLError, KeyError, IndexError, json.JSONDecodeError, TimeoutError):
        return None
