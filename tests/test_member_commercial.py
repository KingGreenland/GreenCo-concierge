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

    def test_permission_codes_are_validated(self):
        with self.assertRaises(member_commercial.CommercialAccessError):
            member_commercial.grant_license(
                "00000000-0000-0000-0000-000000000001", "bad code",
                ["workspace.read"], "owner", "approval-123"
            )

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
            "member_identity.record_event"
        ):
            db.return_value.__enter__.return_value = conn
            member_commercial.record_commercial_event(
                "00000000-0000-0000-0000-000000000001",
                "sale-event-0001", "sale.attributed", "vendor_sale",
                gross_amount_minor=10000, commission_base_minor=8000,
                currency="USD",
            )
        args = conn.execute.call_args.args[1]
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

    def test_creation_and_communication_are_distinct_associations(self):
        with patch("member_commercial.record_commercial_event", side_effect=["c1", "m1"]) as record:
            self.assertEqual(member_commercial.associate_creation("member", "creation-1"), "c1")
            self.assertEqual(member_commercial.associate_communication("member", "message-1"), "m1")
        self.assertEqual(record.call_args_list[0].args[2:4], ("creation.recorded", "creation"))
        self.assertEqual(record.call_args_list[1].args[2:4], ("communication.associated", "communication"))


if __name__ == "__main__":
    unittest.main()
