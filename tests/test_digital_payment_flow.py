import unittest

import digital_payment_flow


class DigitalPaymentFlowStatusTests(unittest.TestCase):
    def test_flow_is_fail_closed(self):
        status = digital_payment_flow.digital_payment_flow_status()
        self.assertFalse(status["physical_cash_supported"])
        self.assertFalse(status["customer_authorized_provider_checkout"])
        self.assertFalse(status["provider_settlement_webhooks_verified"])
        self.assertFalse(status["approved_customer_funds_account_configured"])
        self.assertFalse(status["customer_funds_ledger_enabled"])
        self.assertFalse(status["currency_conversion_execution_enabled"])
        self.assertFalse(status["investment_allocation_enabled"])
        self.assertFalse(status["customer_funds_received"])
        self.assertFalse(status["funds_available_for_conversion"])
        self.assertFalse(status["funds_available_for_investment"])

    def test_operating_account_cannot_hold_customer_principal(self):
        status = digital_payment_flow.digital_payment_flow_status()
        self.assertFalse(status["green_co_operating_account_may_hold_customer_principal"])
        self.assertIn("written Pennsylvania and federal legal analysis of the exact funds flow",
                      status["blocking_requirements"])

    def test_flow_requires_settlement_before_conversion(self):
        stages = digital_payment_flow.digital_payment_flow_status()["required_stages"]
        self.assertLess(stages.index("provider_confirms_settlement"),
                        stages.index("customer_authorizes_currency_conversion"))
        self.assertLess(stages.index("greenco_verifies_settlement_to_approved_customer_funds_account"),
                        stages.index("customer_authorizes_currency_conversion"))


if __name__ == "__main__":
    unittest.main()
