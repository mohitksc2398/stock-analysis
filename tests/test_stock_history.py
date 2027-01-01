import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from fastapi import HTTPException

from backend.main import app, stock_history


class StockHistoryApiTests(unittest.TestCase):
    @patch("backend.main.get_stock_history")
    def test_valid_history_returns_summary_and_observations(self, get_history):
        timestamp = datetime(2026, 12, 31, 10, tzinfo=timezone.utc)
        history = {
            "summary": {
                "symbol": "RELIANCE",
                "company_name": "Reliance Industries Ltd",
                "observation_count": 1,
                "earliest_market_timestamp": timestamp,
                "latest_market_timestamp": timestamp,
                "latest_stored_price": 1500,
            },
            "observations": [{"market_timestamp": timestamp, "last_traded_price": 1500}],
        }
        get_history.return_value = history

        response = stock_history("reliance")

        self.assertEqual(response, history)
        get_history.assert_called_once_with("reliance", 100)

    @patch("backend.main.get_stock_history", return_value=None)
    def test_unknown_symbol_returns_404(self, _get_history):
        with self.assertRaises(HTTPException) as raised:
            stock_history("NOPE")
        self.assertEqual(raised.exception.status_code, 404)
        self.assertIn("was not found", raised.exception.detail)

    @patch(
        "backend.main.get_stock_history",
        return_value={"summary": {}, "observations": []},
    )
    def test_empty_history_returns_404(self, _get_history):
        with self.assertRaises(HTTPException) as raised:
            stock_history("RELIANCE")
        self.assertEqual(raised.exception.status_code, 404)
        self.assertIn("No historical observations", raised.exception.detail)

    @patch("backend.main.get_stock_history")
    def test_limit_validation_and_forwarding(self, get_history):
        get_history.return_value = {"summary": {}, "observations": [{"last_traded_price": 1}]}
        self.assertEqual(stock_history("RELIANCE", 500), get_history.return_value)
        get_history.assert_called_once_with("RELIANCE", 500)

        route = next(
            route for route in app.routes
            if getattr(route, "path", None) == "/api/stocks/{symbol}/history"
        )
        limit_field = next(
            field for field in route.dependant.query_params if field.name == "limit"
        )
        for limit in (0, 501):
            with self.subTest(limit=limit):
                _value, errors = limit_field.validate(
                    limit, {}, loc=("query", "limit")
                )
                self.assertTrue(errors)


if __name__ == "__main__":
    unittest.main()
