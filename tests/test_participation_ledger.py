import unittest
from unittest.mock import patch

import database


class FakeCursor:
    def __init__(self, row):
        self.row = row

    def fetchone(self):
        return self.row


class FakeConnection:
    def __init__(self, rows):
        self.rows = iter(rows)
        self.statements = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def execute(self, sql, params=None):
        params = params or ()
        placeholders = sql.count("%s")
        if placeholders != len(params):
            raise AssertionError(
                f"SQL has {placeholders} placeholders but received {len(params)} parameters"
            )
        self.statements.append((sql, params))
        return FakeCursor(next(self.rows))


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

    def test_enrollment_stores_sales_currency_separately_from_payout_currency(self):
        data = {
            "enrollment_ref": "GCP-TEST-002",
            "full_name": "Test User", "email": "test@example.com",
            "business_name": None, "country_code": "Japan",
            "product_id": "GC-PROD-002", "product_name": "Test Product",
            "product_url": None, "sales_platform": "Storefront",
            "payment_provider": "Processor", "platform_account_ref": None,
            "platform_product_ref": None, "platform_price_ref": None,
            "transaction_currency": "JPY", "payout_currency": "USDC",
            "disclosure_version": "setup-disclosure-1.2",
            "disclosure_acknowledged": True, "setup_only_acknowledged": True,
        }
        connection = FakeConnection([
            {"id": 22, "enrollment_ref": "GCP-TEST-002"},
            None,
        ])
        with patch("database.connection", return_value=connection):
            database.create_participation_enrollment(data)
        enrollment_params = connection.statements[0][1]
        product_params = connection.statements[1][1]
        self.assertEqual(enrollment_params[13], "JPY")
        self.assertEqual(enrollment_params[14], "USDC")
        self.assertEqual(product_params[10], "JPY")

    def test_external_agreement_record_requires_verified_product_and_stores_evidence(self):
        data = {
            "agreement_ref": "GCA-TEST-001",
            "product_id": "GC-PROD-001",
            "version": "final-v1",
            "terms_sha256": "a" * 64,
            "accepted_by_email": "test@example.com",
            "acceptance_method": "External e-sign",
            "acceptance_evidence_ref": "signed-doc-987",
            "accepted_at": "2026-01-01T12:00:00Z",
            "effective_at": "2026-01-01T12:00:00Z",
            "expires_at": "2027-01-01T12:00:00Z",
            "review_note": "Signature evidence checked",
        }
        connection = FakeConnection([
            {
                "product_id": "GC-PROD-001",
                "product_verification_status": "verified",
                "provider_coverage_status": "supported",
                "platform_account_ref": "acct-1",
                "platform_product_ref": "prod-1",
                "email": "test@example.com",
            },
            {"id": 10, "agreement_ref": "GCA-TEST-001", "status": "accepted"},
            None,
            None,
        ])
        with patch("database.connection", return_value=connection):
            result = database.record_external_participation_agreement(data)
        self.assertEqual(result["status"], "accepted")
        self.assertIn("acceptance_evidence_ref", connection.statements[1][0])
        self.assertEqual(connection.statements[1][1][3], "a" * 64)

    def test_external_agreement_rejects_customer_email_mismatch(self):
        data = {
            "agreement_ref": "GCA-TEST-002", "product_id": "GC-PROD-001",
            "version": "final-v1", "terms_sha256": "b" * 64,
            "accepted_by_email": "other@example.com",
            "acceptance_method": "External e-sign", "acceptance_evidence_ref": "signed-doc-988",
            "accepted_at": "2026-01-01T12:00:00Z", "effective_at": "2026-01-01T12:00:00Z",
        }
        connection = FakeConnection([{
            "product_id": "GC-PROD-001",
            "product_verification_status": "verified",
            "provider_coverage_status": "supported",
            "platform_account_ref": "acct-1",
            "platform_product_ref": "prod-1",
            "email": "test@example.com",
        }])
        with patch("database.connection", return_value=connection):
            with self.assertRaisesRegex(ValueError, "must match the registered customer"):
                database.record_external_participation_agreement(data)
        self.assertEqual(len(connection.statements), 1)

    def test_transaction_writer_persists_provider_currency_precision(self):
        connection = FakeConnection([
            {
                "transaction_currency": "USD", "participation_rate_bps": 500,
                "product_verification_status": "verified",
                "provider_coverage_status": "supported", "agreement_status": "accepted",
                "agreement_id": 42,
            },
            {"id": 1, "provider_event_id": "evt-1"},
        ])
        with patch("database.connection", return_value=connection):
            result = database.record_verified_participation_transaction(self.valid_payment())
        self.assertFalse(result["duplicate"])
        insert_sql, params = connection.statements[1]
        self.assertIn("currency_exponent", insert_sql)
        self.assertEqual(params[8], 2)

    def test_adjustment_writer_persists_and_matches_currency_precision(self):
        data = {
            "provider_event_verified": True,
            "adjustment_type": "refund",
            "amount_minor": 1000,
            "provider": "example-processor",
            "provider_event_id": "evt-refund-2",
            "provider_transaction_id": "txn-1",
            "provider_account_ref": "acct-1",
            "currency": "USD",
            "currency_exponent": 2,
            "occurred_at": None,
        }
        connection = FakeConnection([
            {"id": 1, "currency": "USD", "currency_exponent": 2, "qualifying_base_minor": 10000},
            None,
            {"total": 0},
            {"id": 2, "transaction_id": 1, "currency_exponent": 2},
        ])
        with patch("database.connection", return_value=connection):
            result = database.record_verified_participation_adjustment(data)
        self.assertFalse(result["duplicate"])
        insert_sql, params = connection.statements[3]
        self.assertIn("currency_exponent", insert_sql)
        self.assertEqual(params[9], 2)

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
