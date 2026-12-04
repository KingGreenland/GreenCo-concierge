import unittest

import autonomous_investing_store as store


def valid_policy():
    return {
        "max_daily_loss_fraction": 0.02,
        "max_total_drawdown_fraction": 0.10,
        "max_single_position_fraction": 0.15,
        "max_order_fraction": 0.05,
        "allowed_asset_classes": ["equities", "funds_etfs"],
    }


class AutonomousInvestingStoreValidationTests(unittest.TestCase):
    def test_live_mode_is_rejected_before_storage(self):
        with self.assertRaises(store.AutonomousStoreError):
            store.set_mode("00000000-0000-0000-0000-000000000001", "live_autonomous")

    def test_paper_mode_requires_risk_policy(self):
        with self.assertRaises(store.AutonomousStoreError):
            store.set_mode("00000000-0000-0000-0000-000000000001", "paper_autonomous")

    def test_paper_mode_requires_every_disclosure(self):
        with self.assertRaises(store.AutonomousStoreError):
            store.set_mode(
                "00000000-0000-0000-0000-000000000001",
                "paper_autonomous", valid_policy(), []
            )

    def test_derivatives_are_not_supported_by_current_paper_engine(self):
        policy = valid_policy()
        policy["allowed_asset_classes"] = ["derivatives"]
        with self.assertRaises(store.AutonomousStoreError):
            store.set_mode(
                "00000000-0000-0000-0000-000000000001",
                "paper_autonomous", policy, list(store.PAPER_DISCLOSURES)
            )

    def test_rejects_non_string_disclosure_values(self):
        disclosures = list(store.PAPER_DISCLOSURES) + [{"unexpected": "object"}]
        with self.assertRaises(store.AutonomousStoreError):
            store.set_mode(
                "00000000-0000-0000-0000-000000000001",
                "paper_autonomous", valid_policy(), disclosures
            )

    def test_rejects_unknown_disclosure_identifiers(self):
        disclosures = list(store.PAPER_DISCLOSURES) + ["unknown_disclosure"]
        with self.assertRaises(store.AutonomousStoreError):
            store.set_mode(
                "00000000-0000-0000-0000-000000000001",
                "paper_autonomous", valid_policy(), disclosures
            )

    def test_rejects_non_boolean_margin_setting(self):
        policy = valid_policy()
        policy["allow_margin"] = "false"
        with self.assertRaises(store.AutonomousStoreError):
            store.set_mode(
                "00000000-0000-0000-0000-000000000001",
                "paper_autonomous", policy, list(store.PAPER_DISCLOSURES)
            )

    def test_status_is_default_off_and_non_custodial(self):
        status = store.status()
        self.assertEqual(status["default_mode"], "off")
        self.assertEqual(status["live_autonomous_mode"], "blocked_not_implemented")
        self.assertFalse(status["broker_connection"])
        self.assertFalse(status["customer_funds_access"])


if __name__ == "__main__":
    unittest.main()
