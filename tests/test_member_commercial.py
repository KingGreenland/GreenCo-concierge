import unittest
from unittest.mock import MagicMock, patch

import member_commercial


class MemberCommercialTests(unittest.TestCase):
    def test_base_license_is_least_privilege(self):
        self.assertIn("concierge.basic", member_commercial.BASE_PERMISSIONS)
        self.assertIn("license.read", member_commercial.BASE_PERMISSIONS)
        self.assertNotIn("billing.charge", member_commercial.BASE_PERMISSIONS)
        self.assertNotIn("payout.create", member_commercial.BASE_PERMISSIONS)
        self.assertNotIn("license.admin", member_commercial.BASE_PERMISSIONS)
        self.assertNotIn("business.matrix.manage", member_commercial.BASE_PERMISSIONS)
        self.assertNotIn("communications.manage", member_commercial.BASE_PERMISSIONS)

    def test_license_listing_marks_expired_active_entitlements_as_expired(self):
        conn = MagicMock()
        conn.execute.return_value.fetchall.return_value = [{
            "license_id": "00000000-0000-0000-0000-000000000002",
            "license_code": "greenco.creator.pro", "product_ref": None,
            "status": "expired", "permissions": ["creator.plan"],
            "terms_version": "v1", "agreement_ref": "agreement-123",
            "effective_at": None, "expires_at": None,
        }]
        with patch("member_commercial.database.connection") as db:
            db.return_value.__enter__.return_value = conn
            licenses = member_commercial.list_licenses(
                "00000000-0000-0000-0000-000000000001"
            )
        sql = conn.execute.call_args.args[0]
        self.assertIn("expires_at <= NOW()", sql)
        self.assertEqual(licenses[0]["status"], "expired")

    def test_permission_codes_are_validated(self):
        with self.assertRaises(member_commercial.CommercialAccessError):
            member_commercial.grant_license(
                "00000000-0000-0000-0000-000000000001", "bad code",
                ["workspace.read"], "owner", "approval-123"
            )

    def test_permission_lookup_is_scoped_to_authenticated_member_and_active_license(self):
        conn = MagicMock()
        cursor = MagicMock()
        cursor.fetchone.return_value = {"allowed": 1}
        conn.execute.return_value = cursor
        manager = MagicMock()
        manager.__enter__.return_value = conn
        with patch("member_commercial.database.connection", return_value=manager):
            self.assertTrue(member_commercial.has_permission(
                "00000000-0000-0000-0000-000000000001", "creator.plan"
            ))
        sql, params = conn.execute.call_args.args
        self.assertIn("member_id=%s::uuid", sql)
        self.assertIn("status='active'", sql)
        self.assertEqual(params, ("00000000-0000-0000-0000-000000000001", "creator.plan"))

    def test_invalid_permission_fails_closed_without_database_access(self):
        with patch("member_commercial.database.connection") as connection:
            self.assertFalse(member_commercial.has_permission(
                "00000000-0000-0000-0000-000000000001", "not a permission"
            ))
            connection.assert_not_called()

    def test_license_grant_and_audit_share_one_transaction(self):
        conn = MagicMock()
        conn.execute.return_value.fetchone.return_value = {"license_id": "00000000-0000-4000-8000-000000000002"}
        manager = MagicMock()
        manager.__enter__.return_value = conn
        with patch("member_commercial.database.connection", return_value=manager), \
             patch("member_identity.record_event_in_connection") as audit:
            result = member_commercial.grant_license(
                "00000000-0000-4000-8000-000000000001",
                "greenco.creator.pro", ["creator.plan"], "owner@example.test",
                "approval-1", terms_version="v1", agreement_ref="signed-1",
            )
        self.assertEqual(result, "00000000-0000-4000-8000-000000000002")
        audit.assert_called_once()
        self.assertIs(audit.call_args.args[0], conn)

    def test_license_status_and_audit_share_one_transaction(self):
        conn = MagicMock()
        conn.execute.return_value.fetchone.return_value = {"license_code": "greenco.creator.pro"}
        manager = MagicMock()
        manager.__enter__.return_value = conn
        with patch("member_commercial.database.connection", return_value=manager), \
             patch("member_identity.record_event_in_connection") as audit:
            result = member_commercial.change_license_status(
                "00000000-0000-4000-8000-000000000001",
                "00000000-0000-4000-8000-000000000002",
                "revoked", "owner@example.test", "approval-2",
            )
        self.assertTrue(result)
        audit.assert_called_once()
        self.assertIs(audit.call_args.args[0], conn)
        self.assertEqual(audit.call_args.args[2], "license.revoked")

    def test_paid_license_requires_authorized_actor_and_approval(self):
        with self.assertRaises(member_commercial.CommercialAccessError):
            member_commercial.grant_license(
                "00000000-0000-0000-0000-000000000001", "greenco.pro",
                ["workspace.read"], "", ""
            )

    def test_elevated_license_requires_versioned_signed_agreement(self):
        with self.assertRaises(member_commercial.CommercialAccessError):
            member_commercial.grant_license(
                "00000000-0000-0000-0000-000000000001", "greenco.pro",
                ["workspace.read"], "owner", "approval-123"
            )

    def test_commission_preview_is_five_percent_of_approved_base(self):
        conn = MagicMock()
        insert = MagicMock()
        insert.fetchone.return_value = {"event_id": "00000000-0000-0000-0000-000000000002"}
        conn.execute.side_effect = [insert]
        with patch("member_commercial.database.connection") as db, patch(
            "member_identity.record_event_in_connection"
        ) as audit:
            db.return_value.__enter__.return_value = conn
            member_commercial.record_commercial_event(
                "00000000-0000-0000-0000-000000000001",
                "sale-event-0001", "sale.attributed", "vendor_sale",
                gross_amount_minor=10000, commission_base_minor=8000,
                currency="USD",
            )
        args = conn.execute.call_args.args[1]
        audit.assert_called_once()
        self.assertIs(audit.call_args.args[0], conn)
        self.assertEqual(args[9], 400)
        self.assertEqual(args[8], 8000)
        self.assertEqual(args[7], 10000)

    def test_invalid_currency_and_amount_are_rejected(self):
        with self.assertRaises(member_commercial.CommercialAccessError):
            member_commercial.record_commercial_event(
                "00000000-0000-0000-0000-000000000001", "sale-event-0002",
                "sale.attributed", "vendor_sale", gross_amount_minor=100,
                commission_base_minor=100, currency="US"
            )
        with self.assertRaises(member_commercial.CommercialAccessError):
            member_commercial.record_commercial_event(
                "00000000-0000-0000-0000-000000000001", "sale-event-0003",
                "sale.attributed", "vendor_sale", gross_amount_minor=50,
                commission_base_minor=100, currency="USD"
            )

    def test_monetary_events_require_exact_minor_units_and_currency(self):
        with self.assertRaises(member_commercial.CommercialAccessError):
            member_commercial.record_commercial_event(
                "00000000-0000-0000-0000-000000000001", "sale-event-0004",
                "sale.attributed", "vendor_sale", gross_amount_minor=100.5,
                commission_base_minor=100, currency="USD"
            )
        with self.assertRaises(member_commercial.CommercialAccessError):
            member_commercial.record_commercial_event(
                "00000000-0000-0000-0000-000000000001", "sale-event-0005",
                "sale.attributed", "vendor_sale", gross_amount_minor=100,
                commission_base_minor=100, currency=None
            )

    def test_sale_association_uses_eligible_commission_base(self):
        with patch("member_commercial.record_commercial_event", return_value="sale-event") as record:
            result = member_commercial.associate_sale(
                "member", "vendor-order-42", 12500, 10000, "USD",
                source_type="external_vendor_sale",
            )
        self.assertEqual(result, "sale-event")
        args = record.call_args
        self.assertEqual(args.args[1:4], ("sale:vendor-order-42", "sale.attributed", "external_vendor_sale"))
        self.assertEqual(args.kwargs["gross_amount_minor"], 12500)
        self.assertEqual(args.kwargs["commission_base_minor"], 10000)
        self.assertEqual(args.kwargs["currency"], "USD")

    def test_commercial_event_cannot_reference_another_members_license(self):
        conn = MagicMock()
        cursor = MagicMock()
        cursor.fetchone.return_value = None
        conn.execute.return_value = cursor
        manager = MagicMock()
        manager.__enter__.return_value = conn
        with patch("member_commercial.database.connection", return_value=manager):
            with self.assertRaises(member_commercial.CommercialAccessError):
                member_commercial.record_commercial_event(
                    "00000000-0000-0000-0000-000000000001",
                    "sale-event-foreign", "sale.attributed", "vendor_sale",
                    license_id="00000000-0000-0000-0000-000000000002",
                    gross_amount_minor=100, commission_base_minor=100, currency="USD",
                )
        self.assertEqual(conn.execute.call_count, 1)

    def test_member_identifiers_and_license_audit_fields_are_strict(self):
        with patch("member_commercial.database.connection") as connection:
            self.assertFalse(member_commercial.has_permission("not-a-uuid", "creator.plan"))
            connection.assert_not_called()
        with self.assertRaises(member_commercial.CommercialAccessError):
            member_commercial.ensure_member("not-a-uuid")
        with self.assertRaises(member_commercial.CommercialAccessError):
            member_commercial.grant_license(
                "00000000-0000-0000-0000-000000000001", "greenco.pro",
                ["workspace.read"], "Owner\x00Name", "approval-123",
                terms_version="v1", agreement_ref="signed-1",
            )

    def test_commercial_event_bounds_bigint_and_metadata_types(self):
        member = "00000000-0000-0000-0000-000000000001"
        with self.assertRaises(member_commercial.CommercialAccessError):
            member_commercial.record_commercial_event(
                member, "sale-event-0006", "sale.attributed", "vendor_sale",
                gross_amount_minor=9_223_372_036_854_775_808,
                commission_base_minor=1, currency="USD",
            )
        with self.assertRaises(member_commercial.CommercialAccessError):
            member_commercial.record_commercial_event(
                member, "sale-event-0007", "sale.attributed", "vendor_sale",
                gross_amount_minor=100, commission_base_minor=100,
                currency="USD", metadata=[],
            )
        with self.assertRaises(member_commercial.CommercialAccessError):
            member_commercial.record_commercial_event(
                member, "sale-event-0008", "sale.attributed", "vendor_sale",
                source_ref=[], gross_amount_minor=100, commission_base_minor=100,
                currency="USD",
            )

    def test_program_income_is_attributed_per_transaction_at_five_percent_without_payment(self):
        with patch("member_commercial.record_commercial_event", return_value="event-1") as record:
            result = member_commercial.associate_program_income(
                "00000000-0000-0000-0000-000000000001",
                "sale-2026-00042",
                "program-inventory-suite",
                12500,
                10000,
                "USD",
                settlement_status="settled",
                settlement_evidence_ref="provider-event-123",
                accepted_agreement_ref="signed-agreement-123",
                metadata={"channel": "external_store"},
            )
        self.assertEqual(result, "event-1")
        args = record.call_args
        self.assertEqual(
            args.args[1:5],
            (
                "program-income:sale-2026-00042",
                "program.income.attributed",
                "program_income",
                "sale-2026-00042",
            ),
        )
        self.assertEqual(args.kwargs["gross_amount_minor"], 12500)
        self.assertEqual(args.kwargs["commission_base_minor"], 10000)
        self.assertEqual(args.kwargs["currency"], "USD")
        self.assertEqual(args.kwargs["metadata"]["program_ref"], "program-inventory-suite")
        self.assertEqual(args.kwargs["metadata"]["channel"], "external_store")

    def test_program_income_rejects_invalid_program_or_transaction_reference(self):
        with self.assertRaises(member_commercial.CommercialAccessError):
            member_commercial.associate_program_income(
                "00000000-0000-0000-0000-000000000001",
                "bad\x00transaction",
                "program-1",
                100,
                100,
                "USD",
                settlement_status="pending",
                settlement_evidence_ref="provider-event-1",
                accepted_agreement_ref="agreement-1",
            )
        with self.assertRaises(member_commercial.CommercialAccessError):
            member_commercial.associate_program_income(
                "00000000-0000-0000-0000-000000000001",
                "transaction-1",
                "bad\x00program",
                100,
                100,
                "USD",
                settlement_status="settled",
                settlement_evidence_ref="provider-event-1",
                accepted_agreement_ref="agreement-1",
            )

    def test_program_income_requires_settlement_and_agreement_evidence(self):
        member_id = "00000000-0000-0000-0000-000000000001"
        valid = {
            "settlement_status": "settled",
            "settlement_evidence_ref": "provider-event-1",
            "accepted_agreement_ref": "accepted-agreement-1",
        }
        cases = [
            {**valid, "settlement_evidence_ref": ""},
            {**valid, "accepted_agreement_ref": ""},
            {**valid, "settlement_status": "settled "},
        ]
        for index, evidence in enumerate(cases):
            with self.subTest(case=index):
                with patch("member_commercial.record_commercial_event") as record:
                    with self.assertRaises(member_commercial.CommercialAccessError):
                        member_commercial.associate_program_income(
                            member_id, f"transaction-evidence-{index}", "program-1",
                            100, 100, "USD", **evidence,
                        )
                    record.assert_not_called()

    def test_program_income_metadata_cannot_override_audit_evidence(self):
        with patch("member_commercial.record_commercial_event", return_value="event-2") as record:
            member_commercial.associate_program_income(
                "00000000-0000-0000-0000-000000000001",
                "transaction-evidence-override",
                "program-authoritative",
                100,
                100,
                "USD",
                settlement_status="settled",
                settlement_evidence_ref="verified-provider-event",
                accepted_agreement_ref="accepted-agreement",
                metadata={
                    "program_ref": "forged-program",
                    "settlement_status": "pending",
                    "settlement_evidence_ref": "forged-evidence",
                    "accepted_agreement_ref": "forged-agreement",
                },
            )
        metadata = record.call_args.kwargs["metadata"]
        self.assertEqual(metadata["program_ref"], "program-authoritative")
        self.assertEqual(metadata["settlement_status"], "settled")
        self.assertEqual(metadata["settlement_evidence_ref"], "verified-provider-event")
        self.assertEqual(metadata["accepted_agreement_ref"], "accepted-agreement")

    def test_creation_and_communication_are_distinct_associations(self):
        with patch("member_commercial.record_commercial_event", side_effect=["c1", "m1"]) as record:
            self.assertEqual(member_commercial.associate_creation("member", "creation-1"), "c1")
            self.assertEqual(member_commercial.associate_communication("member", "message-1"), "m1")
        self.assertEqual(record.call_args_list[0].args[2:4], ("creation.recorded", "creation"))
        self.assertEqual(record.call_args_list[1].args[2:4], ("communication.associated", "communication"))


    def test_grant_license_fetches_inserted_license_and_records_audit_event(self):
        member_id = "00000000-0000-0000-0000-000000000001"
        license_id = "00000000-0000-0000-0000-000000000002"
        conn = MagicMock()
        conn.execute.return_value.fetchone.return_value = {"license_id": license_id}
        manager = MagicMock()
        manager.__enter__.return_value = conn
        with patch("member_commercial.database.connection", return_value=manager), patch(
            "member_identity.record_event_in_connection"
        ) as record_event:
            result = member_commercial.grant_license(
                member_id,
                "greenco.creator.pro",
                ["creator.plan"],
                "owner",
                "approval-123",
                terms_version="v1",
                agreement_ref="agreement-123",
            )
        self.assertEqual(result, license_id)
        conn.execute.return_value.fetchone.assert_called_once()
        record_event.assert_called_once_with(
            conn,
            member_id,
            "license.assigned",
            "license",
            result,
            {"license_code": "greenco.creator.pro", "approval_ref": "approval-123"},
        )


    def test_base_license_provisioning_takes_member_lock_before_check_and_insert(self):
        member_id = "00000000-0000-0000-0000-000000000001"
        license_id = "00000000-0000-0000-0000-000000000002"
        conn = MagicMock()
        lookup = MagicMock()
        lookup.fetchone.return_value = None
        insert = MagicMock()
        insert.fetchone.return_value = {"license_id": license_id}
        conn.execute.side_effect = [MagicMock(), lookup, insert]
        manager = MagicMock()
        manager.__enter__.return_value = conn
        with patch("member_commercial.initialize"), patch(
            "member_commercial.database.connection", return_value=manager
        ), patch("member_identity.record_event_in_connection") as record_event:
            result = member_commercial.ensure_member(member_id)
        self.assertEqual(result, license_id)
        lock_sql, lock_params = conn.execute.call_args_list[0].args
        self.assertIn("pg_advisory_xact_lock", lock_sql)
        self.assertEqual(lock_params, ("greenco:base-license:" + member_id,))
        lookup_sql = conn.execute.call_args_list[1].args[0]
        insert_sql = conn.execute.call_args_list[2].args[0]
        self.assertIn("SELECT license_id", lookup_sql)
        self.assertIn("INSERT INTO member_licenses", insert_sql)
        record_event.assert_called_once()
        self.assertIs(record_event.call_args.args[0], conn)


if __name__ == "__main__":
    unittest.main()
