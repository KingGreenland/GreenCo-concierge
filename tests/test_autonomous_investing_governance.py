import unittest

import autonomous_investing_governance as gov


def policy():
    return {
        "max_daily_loss_fraction": 0.02,
        "max_total_drawdown_fraction": 0.10,
        "max_single_position_fraction": 0.15,
        "max_order_fraction": 0.05,
        "allowed_asset_classes": ["equities", "funds_etfs"],
    }


class AutonomousInvestingGovernanceTests(unittest.TestCase):
    def test_default_is_off_and_cannot_trade(self):
        result = gov.evaluate_autonomous_mode({"mode": "off"})
        self.assertEqual(result["status"], "disabled")
        self.assertFalse(result["live_trading_authorized"])

    def test_paper_mode_is_not_live_authority(self):
        result = gov.evaluate_autonomous_mode({
            "mode": "paper_autonomous", "user_opt_in": True,
            "risk_policy": policy(), "paper_environment_verified": True,
            "strategy_validation_passed": True, "audit_and_kill_switch_tested": True,
        })
        self.assertEqual(result["status"], "paper_ready")
        self.assertFalse(result["live_trading_authorized"])
        self.assertFalse(result["order_execution_enabled"])

    def test_live_mode_blocks_without_separate_consent_and_gates(self):
        result = gov.evaluate_autonomous_mode({
            "mode": "live_autonomous", "user_opt_in": True, "risk_policy": policy(),
            "accepted_disclosures": list(gov.REQUIRED_DISCLOSURES),
        })
        self.assertEqual(result["status"], "blocked")
        self.assertIn("jurisdiction_legal_clearance", result["failed_gates"])
        self.assertFalse(result["live_trading_authorized"])

    def test_disclaimer_alone_does_not_authorize_trading(self):
        result = gov.evaluate_autonomous_mode({
            "mode": "live_autonomous", "user_opt_in": True,
            "accepted_disclosures": list(gov.REQUIRED_DISCLOSURES),
        })
        self.assertFalse(result["live_trading_authorized"])
        self.assertFalse(result["order_execution_enabled"])

    def test_rejects_invalid_risk_policy(self):
        bad = policy()
        bad["max_daily_loss_fraction"] = 0.20
        with self.assertRaises(gov.AutonomousInvestingInputError):
            gov.evaluate_autonomous_mode({"mode": "paper_autonomous", "risk_policy": bad})

    def test_live_mode_requires_all_disclosures(self):
        result = gov.evaluate_autonomous_mode({
            "mode": "live_autonomous", "accepted_disclosures": ["returns_and_predictions_not_guaranteed"]
        })
        self.assertIn("all_risk_disclosures_accepted", result["failed_gates"])

    def test_rejects_non_finite_risk_limits(self):
        bad = policy()
        bad["max_daily_loss_fraction"] = float("nan")
        with self.assertRaises(gov.AutonomousInvestingInputError):
            gov.evaluate_autonomous_mode({"mode": "paper_autonomous", "risk_policy": bad})

    def test_rejects_non_boolean_leverage_flags(self):
        bad = policy()
        bad["allow_margin"] = "false"
        with self.assertRaises(gov.AutonomousInvestingInputError):
            gov.evaluate_autonomous_mode({"mode": "paper_autonomous", "risk_policy": bad})

    def test_rejects_non_list_asset_allowlist(self):
        bad = policy()
        bad["allowed_asset_classes"] = "equities"
        with self.assertRaises(gov.AutonomousInvestingInputError):
            gov.evaluate_autonomous_mode({"mode": "paper_autonomous", "risk_policy": bad})

    def test_rejects_unhashable_disclosure_values(self):
        with self.assertRaises(gov.AutonomousInvestingInputError):
            gov.evaluate_autonomous_mode({
                "mode": "live_autonomous", "accepted_disclosures": [{"unexpected": "object"}]
            })

    def test_status_defaults_to_off(self):
        status = gov.autonomous_investing_status()
        self.assertEqual(status["default_mode"], "off")
        self.assertFalse(status["live_order_execution"])


if __name__ == "__main__":
    unittest.main()
