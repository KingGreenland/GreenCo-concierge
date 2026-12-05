"""Tests for the read-only finance audit adapter."""
import unittest
from unittest.mock import patch

import finance_bot_audit


class FinanceBotAuditTests(unittest.TestCase):
    @patch("finance_data.market_data_status", return_value={
        "status": "not_configured", "live_quotes": False, "streaming": False
    })
    def test_audit_completes_without_external_financial_actions(self, _status):
        result = finance_bot_audit.run_finance_audit({"payload": {"scope": "read_only"}})
        self.assertTrue(result["verified"])
        self.assertFalse(result["external_actions_performed"])
        self.assertFalse(result["live_quotes_enabled"])
        self.assertFalse(result["brokerage_enabled"])
        self.assertFalse(result["trading_enabled"])
        self.assertFalse(result["money_movement_enabled"])
        self.assertIn("finance_data.py", result["scanned_python_files"])
        self.assertTrue(result["fx_reference_converter"]["convert_currency_present"])
        self.assertTrue(result["findings"])

    def test_rejects_malformed_work_order(self):
        with self.assertRaises(ValueError):
            finance_bot_audit.run_finance_audit({"payload": []})


if __name__ == "__main__":
    unittest.main()
