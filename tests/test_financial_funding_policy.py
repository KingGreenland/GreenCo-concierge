import unittest

import financial_funding_policy as policy


class FinancialFundingPolicyTests(unittest.TestCase):
    def test_investment_area_rejects_direct_debit_and_cards(self):
        for method in ("direct_bank_debit", "ach_pull", "credit_card", "debit_card", "physical_cash"):
            result = policy.evaluate_funding_eligibility(
                method, True, True, True, True
            )
            self.assertFalse(result["eligible_for_funded_status"])
            self.assertFalse(result["funds_available_for_conversion"])

    def test_provider_authorization_without_settlement_is_not_funded(self):
        result = policy.evaluate_funding_eligibility(
            "approved_digital_payment_account",
            provider_settlement_verified=False,
            approved_customer_funds_destination=True,
            reconciled_customer_ledger=False,
            compliance_clear=True,
        )
        self.assertFalse(result["eligible_for_funded_status"])
        self.assertEqual(result["account_status"], "registered_unfunded_or_pending")

    def test_only_all_verified_gates_unlock_conversion(self):
        result = policy.evaluate_funding_eligibility(
            "approved_digital_payment_account", True, True, True, True
        )
        self.assertTrue(result["eligible_for_funded_status"])
        self.assertTrue(result["funds_available_for_conversion"])
        self.assertFalse(result["funds_available_for_investment"])
        self.assertTrue(result["investment_allocation_requires_separate_customer_authorization"])

    def test_sales_checkout_is_separate(self):
        sales = policy.sales_checkout_policy()
        investing = policy.investment_funding_policy()
        self.assertTrue(sales["may_support_customer_authorized_bank_payment"])
        self.assertTrue(sales["may_support_debit_and_credit_cards"])
        self.assertFalse(investing["direct_bank_debit_allowed"])
        self.assertFalse(investing["credit_card_allowed"])
        self.assertFalse(investing["debit_card_allowed"])


if __name__ == "__main__":
    unittest.main()
