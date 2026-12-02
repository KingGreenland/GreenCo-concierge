import unittest

import database


class ParticipationLedgerSafetyTests(unittest.TestCase):
    def valid_payment(self):
        return {
            "provider_event_verified": True,
            "payment_status": "paid",
            "provider": "example-processor",
            "provider_event_id": "evt-1",
            "provider_transaction_id": "txn-1",
            "product_id": "GC-PROD-001",
            "provider_account_ref": "acct-1",
            "provider_product_ref": "prod-1",
            "currency": "USD",
            "currency_exponent": 2,
            "gross_amount_minor": 10000,
            "sales_tax_minor": 0,
            "refunded_ex_tax_minor": 0,
        }

    def test_unverified_payment_event_is_rejected_before_database_access(self):
        data = self.valid_payment()
        data["provider_event_verified"] = False
        with self.assertRaisesRegex(ValueError, "signature must be verified"):
            database.record_verified_participation_transaction(data)

    def test_pending_payment_is_not_eligible(self):
        data = self.valid_payment()
        data["payment_status"] = "pending"
        with self.assertRaisesRegex(ValueError, "successfully paid or captured"):
            database.record_verified_participation_transaction(data)

    def test_payment_requires_provider_currency_precision(self):
        data = self.valid_payment()
        data.pop("currency_exponent")
        with self.assertRaisesRegex(ValueError, "currency exponent"):
            database.record_verified_participation_transaction(data)

    def test_payment_rejects_invalid_currency_precision(self):
        data = self.valid_payment()
        data["currency_exponent"] = 19
        with self.assertRaisesRegex(ValueError, "currency exponent"):
            database.record_verified_participation_transaction(data)

    def test_payment_amounts_must_be_integer_minor_units(self):
        data = self.valid_payment()
        data["gross_amount_minor"] = 100.50
        with self.assertRaisesRegex(TypeError, "integer minor units"):
            database.record_verified_participation_transaction(data)

    def test_payment_requires_exact_provider_account_and_product_mapping(self):
        data = self.valid_payment()
        data.pop("provider_product_ref")
        with self.assertRaisesRegex(ValueError, "provider account and product mapping"):
            database.record_verified_participation_transaction(data)

    def test_unverified_adjustment_is_rejected_before_database_access(self):
        data = {
            "provider_event_verified": False,
            "adjustment_type": "refund",
            "amount_minor": 100,
            "provider": "example-processor",
            "provider_event_id": "evt-refund-1",
            "provider_transaction_id": "txn-1",
            "currency": "USD",
        }
        with self.assertRaisesRegex(ValueError, "signature must be verified"):
            database.record_verified_participation_adjustment(data)

    def test_adjustment_amount_must_be_integer_minor_units(self):
        data = {
            "provider_event_verified": True,
            "adjustment_type": "refund",
            "amount_minor": 10.5,
            "provider": "example-processor",
            "provider_event_id": "evt-refund-1",
            "provider_transaction_id": "txn-1",
            "currency": "USD",
        }
        with self.assertRaisesRegex(ValueError, "integer in minor units"):
            database.record_verified_participation_adjustment(data)

    def test_adjustment_requires_provider_currency_precision(self):
        data = {
            "provider_event_verified": True,
            "adjustment_type": "refund",
            "amount_minor": 100,
            "provider": "example-processor",
            "provider_event_id": "evt-refund-precision",
            "provider_transaction_id": "txn-1",
            "provider_account_ref": "acct-1",
            "currency": "JPY",
        }
        with self.assertRaisesRegex(ValueError, "currency exponent"):
            database.record_verified_participation_adjustment(data)

    def test_unknown_adjustment_type_is_rejected(self):
        data = {
            "provider_event_verified": True,
            "adjustment_type": "manual-credit",
            "amount_minor": 100,
            "provider": "example-processor",
            "provider_event_id": "evt-adjust-1",
            "provider_transaction_id": "txn-1",
            "currency": "USD",
        }
        with self.assertRaisesRegex(ValueError, "Unsupported adjustment type"):
            database.record_verified_participation_adjustment(data)


if __name__ == "__main__":
    unittest.main()
