import unittest
from unittest.mock import MagicMock, patch

import business_tenants

class BusinessMatrixValidationTests(unittest.TestCase):
    def test_business_name_is_normalized(self):
        self.assertEqual(business_tenants._company_name("  Example   Manufacturing "), "Example Manufacturing")

    def test_business_name_is_required_and_bounded(self):
        with self.assertRaises(business_tenants.BusinessMatrixError):
            business_tenants._company_name(" ")
        with self.assertRaises(business_tenants.BusinessMatrixError):
            business_tenants._company_name("x" * 161)

    def test_concierge_name_is_normalized(self):
        self.assertEqual(business_tenants._concierge_name("  Plant   Concierge "), "Plant Concierge")

    def test_invalid_company_id_is_rejected(self):
        with self.assertRaises(business_tenants.BusinessMatrixError):
            business_tenants._company_uuid("not-a-uuid")

    def test_public_record_keeps_plant_actions_disabled(self):
        record = business_tenants._public_record({
            "company_id": "00000000-0000-0000-0000-000000000001",
            "business_name": "Example", "concierge_name": "Example Concierge",
            "role": "owner", "plant_automation_enabled": True,
            "opportunity_matching_enabled": True, "created_at": None, "updated_at": None,
        })
        self.assertTrue(record["plant_automation_enabled"])
        self.assertTrue(record["opportunity_matching_enabled"])
        self.assertFalse(record["automatic_material_purchase"])
        self.assertFalse(record["machine_dispatch_enabled"])
        self.assertTrue(record["human_acceptance_required"])
        self.assertTrue(record["material_purchase_approval_required"])

    def test_plant_automation_requires_boolean(self):
        with self.assertRaises(business_tenants.BusinessMatrixError):
            business_tenants.update_settings("member", "00000000-0000-0000-0000-000000000001",
                                             {"plant_automation_enabled": "yes"})

    def test_unknown_settings_are_rejected(self):
        with self.assertRaises(business_tenants.BusinessMatrixError):
            business_tenants.update_settings("member", "00000000-0000-0000-0000-000000000001",
                                             {"endpoint_url": "https://example.test"})

    def test_member_role_cannot_change_company_settings(self):
        connection = MagicMock()
        connection.__enter__.return_value = connection
        connection.execute.return_value.fetchone.return_value = {"role": "operator"}
        with patch("business_tenants.database.connection", return_value=connection):
            with self.assertRaises(PermissionError):
                business_tenants.update_settings(
                    "00000000-0000-0000-0000-000000000002",
                    "00000000-0000-0000-0000-000000000001",
                    {"plant_automation_enabled": True},
                )

if __name__ == "__main__":
    unittest.main()
