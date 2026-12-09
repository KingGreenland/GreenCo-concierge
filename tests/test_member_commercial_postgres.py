import unittest
import uuid
from unittest.mock import patch

import database
import member_accounts
import member_commercial


@unittest.skipUnless(database.database_url(), "requires disposable PostgreSQL")
class ProgramIncomePostgresTests(unittest.TestCase):
    def setUp(self):
        member_accounts.initialize()
        member_commercial.initialize()
        self.member_id = str(uuid.uuid4())
        self.program_ref = "program-" + uuid.uuid4().hex[:16]
        self.transaction_ref = "transaction-" + uuid.uuid4().hex[:16]
        with database.connection() as conn:
            conn.execute(
                "INSERT INTO member_accounts(member_id,email,password_hash,full_name) VALUES (%s::uuid,%s,%s,%s)",
                (self.member_id, self.member_id + "@example.test", "test-only-hash", "Commercial Acceptance Test"),
            )

    def tearDown(self):
        with database.connection() as conn:
            conn.execute("DELETE FROM member_accounts WHERE member_id=%s::uuid", (self.member_id,))

    def test_program_income_ledger_applies_five_percent_and_is_idempotent_without_collection(self):
        with patch("member_identity.record_event"):
            first = member_commercial.associate_program_income(
                self.member_id,
                self.transaction_ref,
                self.program_ref,
                gross_amount_minor=12500,
                eligible_revenue_minor=10000,
                currency="USD",
                settlement_status="settled",
                settlement_evidence_ref="provider-event-acceptance-1",
                accepted_agreement_ref="signed-agreement-acceptance-1",
                metadata={"channel": "external_store"},
            )
            second = member_commercial.associate_program_income(
                self.member_id,
                self.transaction_ref,
                self.program_ref,
                gross_amount_minor=12500,
                eligible_revenue_minor=10000,
                currency="USD",
                settlement_status="settled",
                settlement_evidence_ref="provider-event-acceptance-1",
                accepted_agreement_ref="signed-agreement-acceptance-1",
                metadata={"channel": "external_store"},
            )
        self.assertEqual(first, second)
        with database.connection() as conn:
            rows = conn.execute(
                """
                SELECT event_id::text AS event_id, source_type, event_type,
                       gross_amount_minor, commission_base_minor,
                       commission_amount_minor, billing_state, metadata
                FROM member_commercial_events
                WHERE member_id=%s::uuid AND idempotency_key=%s
                """,
                (self.member_id, "program-income:" + self.transaction_ref),
            ).fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["source_type"], "program_income")
        self.assertEqual(rows[0]["event_type"], "program.income.attributed")
        self.assertEqual(rows[0]["gross_amount_minor"], 12500)
        self.assertEqual(rows[0]["commission_base_minor"], 10000)
        self.assertEqual(rows[0]["commission_amount_minor"], 500)
        self.assertEqual(rows[0]["billing_state"], "unbilled")
        self.assertEqual(rows[0]["metadata"]["program_ref"], self.program_ref)


    def test_replayed_transaction_cannot_change_program_or_commission_base(self):
        with patch("member_identity.record_event"):
            member_commercial.associate_program_income(
                self.member_id,
                self.transaction_ref,
                self.program_ref,
                gross_amount_minor=12500,
                eligible_revenue_minor=10000,
                currency="USD",
                settlement_status="settled",
                settlement_evidence_ref="provider-event-acceptance-1",
                accepted_agreement_ref="signed-agreement-acceptance-1",
            )
            with self.assertRaises(member_commercial.CommercialAccessError):
                member_commercial.associate_program_income(
                    self.member_id,
                    self.transaction_ref,
                    self.program_ref + "-changed",
                    gross_amount_minor=12500,
                    eligible_revenue_minor=9000,
                    currency="USD",
                    settlement_status="settled",
                    settlement_evidence_ref="provider-event-acceptance-1",
                    accepted_agreement_ref="signed-agreement-acceptance-1",
                )
        with database.connection() as conn:
            rows = conn.execute(
                """
                SELECT commission_base_minor, commission_amount_minor, metadata
                FROM member_commercial_events
                WHERE member_id=%s::uuid AND idempotency_key=%s
                """,
                (self.member_id, "program-income:" + self.transaction_ref),
            ).fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["commission_base_minor"], 10000)
        self.assertEqual(rows[0]["commission_amount_minor"], 500)
        self.assertEqual(rows[0]["metadata"]["program_ref"], self.program_ref)


if __name__ == "__main__":
    unittest.main()
