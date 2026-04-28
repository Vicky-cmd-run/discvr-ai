from __future__ import annotations

import unittest

from app.main import health, query_transactions
from app.parser import parse_question
from app.schemas import QueryRequest
from app.seed import ensure_database


class ParserTests(unittest.TestCase):
    def test_category_alias_maps_to_food(self) -> None:
        interpretation = parse_question("How much did I spend on restaurants last month?", 1)
        self.assertEqual(interpretation.category, "food")
        self.assertEqual(interpretation.query_kind, "total_spend")

    def test_this_week_category_breakdown_is_supported(self) -> None:
        interpretation = parse_question("Show my category breakdown this week", 1)
        self.assertEqual(interpretation.query_kind, "spend_by_category")
        self.assertEqual(interpretation.date_range.label, "this_week")

    def test_invalid_window_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            parse_question("How much did I spend in the last 500 days?", 1)


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        ensure_database()

    def test_health_endpoint(self) -> None:
        payload = health().model_dump()
        self.assertEqual(payload["status"], "ok")
        self.assertIn("cache", payload)

    def test_query_endpoint_returns_metadata(self) -> None:
        response = query_transactions(
            QueryRequest(user_id=1, question="How much did I spend on food last month?")
        )
        payload = response.model_dump()
        self.assertEqual(payload["query_kind"], "total_spend")
        self.assertIn("request_hash", payload)
        self.assertIn("execution_time_ms", payload)
        self.assertFalse(payload["cache_hit"])

    def test_query_endpoint_hits_cache_for_repeat_request(self) -> None:
        request_payload = QueryRequest(user_id=2, question="How many transactions did I make yesterday?")
        first_response = query_transactions(request_payload)
        second_response = query_transactions(request_payload)
        self.assertFalse(first_response.cache_hit)
        self.assertTrue(second_response.cache_hit)


if __name__ == "__main__":
    unittest.main()
