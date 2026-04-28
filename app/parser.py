from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
import re


SUPPORTED_CATEGORIES = {
    "food": ("food", "restaurant", "restaurants", "dining", "eating"),
    "travel": ("travel", "trip", "trips", "transport", "transportation", "flight", "flights", "cab", "cabs"),
    "shopping": ("shopping", "shop", "shops", "retail", "purchase", "purchases"),
    "bills": ("bills", "bill", "utilities", "utility", "recharge"),
    "entertainment": ("entertainment", "movies", "music", "streaming", "fun"),
    "health": ("health", "medical", "medicine", "pharmacy", "doctor"),
}
QUERY_KIND_PATTERNS = (
    ("spend_by_category", ("by category", "categories", "category wise", "category breakdown")),
    ("spend_by_merchant", ("by merchant", "which merchant", "merchant wise", "top merchant", "spent the most at")),
    ("average_spend", ("average", "avg", "mean spend")),
    ("transaction_count", ("count", "how many", "number of transactions", "how often")),
    ("total_spend", ("how much", "total spend", "spent", "spending on")),
)


@dataclass
class DateRange:
    start: str
    end: str
    label: str


@dataclass
class QueryInterpretation:
    user_id: int
    normalized_question: str
    query_kind: str
    category: str | None
    merchant: str | None
    date_range: DateRange


def parse_question(question: str, user_id: int) -> QueryInterpretation:
    normalized = _normalize_text(question)
    query_kind = _detect_query_kind(normalized)
    category = _extract_category(normalized)
    merchant = _extract_merchant(normalized)
    date_range = _extract_date_range(normalized)

    if query_kind == "spend_by_category":
        category = None
    if query_kind == "spend_by_merchant":
        merchant = None

    return QueryInterpretation(
        user_id=user_id,
        normalized_question=normalized,
        query_kind=query_kind,
        category=category,
        merchant=merchant,
        date_range=date_range,
    )


def _normalize_text(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9\s]", " ", text).lower()
    return re.sub(r"\s+", " ", cleaned).strip()


def _detect_query_kind(normalized: str) -> str:
    for query_kind, patterns in QUERY_KIND_PATTERNS:
        if any(pattern in normalized for pattern in patterns):
            return query_kind
    raise ValueError(
        "Unsupported question. Try asking about total spend, average spend, grouped spend by category or merchant, or transaction counts."
    )


def _extract_category(normalized: str) -> str | None:
    for category, aliases in SUPPORTED_CATEGORIES.items():
        if any(re.search(rf"\b{re.escape(alias)}\b", normalized) for alias in aliases):
            return category
    return None


def _extract_merchant(normalized: str) -> str | None:
    merchant_match = re.search(
        r"(?:at|from|with)\s+([a-z0-9]+(?:\s+[a-z0-9]+){0,2})(?=\s+(?:last|this|today|yesterday|\d+\s+days)\b|$)",
        normalized,
    )
    if merchant_match:
        return merchant_match.group(1).strip()
    return None


def _extract_date_range(normalized: str) -> DateRange:
    today = date.today()
    if "last month" in normalized:
        first_of_this_month = today.replace(day=1)
        last_day_previous_month = first_of_this_month - timedelta(days=1)
        start = last_day_previous_month.replace(day=1)
        end = first_of_this_month
        return DateRange(start=start.isoformat(), end=end.isoformat(), label="last_month")

    if "this month" in normalized or "current month" in normalized:
        start = today.replace(day=1)
        end = today + timedelta(days=1)
        return DateRange(start=start.isoformat(), end=end.isoformat(), label="this_month")

    if "last week" in normalized:
        end = today + timedelta(days=1)
        start = today - timedelta(days=7)
        return DateRange(start=start.isoformat(), end=end.isoformat(), label="last_week")

    if "this week" in normalized:
        start = today - timedelta(days=today.weekday())
        end = today + timedelta(days=1)
        return DateRange(start=start.isoformat(), end=end.isoformat(), label="this_week")

    day_match = re.search(r"last\s+(\d+)\s+days", normalized)
    if day_match:
        days = int(day_match.group(1))
        if days <= 0 or days > 365:
            raise ValueError("Supported rolling windows are between 1 and 365 days.")
        start = today - timedelta(days=days)
        end = today + timedelta(days=1)
        return DateRange(start=start.isoformat(), end=end.isoformat(), label=f"last_{days}_days")

    if "today" in normalized:
        start = today
        end = today + timedelta(days=1)
        return DateRange(start=start.isoformat(), end=end.isoformat(), label="today")

    if "yesterday" in normalized:
        start = today - timedelta(days=1)
        end = today
        return DateRange(start=start.isoformat(), end=end.isoformat(), label="yesterday")

    # Default to the last 30 days to keep demo queries useful even without an explicit date phrase.
    start = today - timedelta(days=30)
    end = today + timedelta(days=1)
    return DateRange(start=start.isoformat(), end=end.isoformat(), label="last_30_days")
