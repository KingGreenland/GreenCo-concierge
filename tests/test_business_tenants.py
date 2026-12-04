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

    def test_business_and_concierge_names_reject_control_characters(self):
        with self.assertRaises(business_tenants.BusinessMatrixError):
            business_tenants._company_name("Factory\x00Name")
        with self.assertRaises(business_tenants.BusinessMatrixError):
            business_tenants._concierge_name("Plant\x7fConcierge")

    def test_business_creation_rejects_invalid_member_id_before_database_write(self):
        with self.assertRaises(business_tenants.BusinessMatrixError):
            business_tenants.create_business("not-a-member", {"business_name": "Example"})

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

    def test_owner_setting_update_writes_matching_flag_and_reads_tenant_record(self):
        company_id = "00000000-0000-0000-0000-000000000001"
        member_id = "00000000-0000-0000-0000-000000000002"
        update_conn = MagicMock()
        read_conn = MagicMock()
        update_conn.__enter__.return_value = update_conn
        read_conn.__enter__.return_value = read_conn
        update_conn.execute.return_value.fetchone.return_value = {"role": "owner"}
        read_conn.execute.return_value.fetchone.return_value = {
            "company_id": company_id, "business_name": "Example",
            "concierge_name": "Example Concierge", "role": "owner",
            "plant_automation_enabled": True, "opportunity_matching_enabled": True,
            "created_at": None, "updated_at": None,
        }
        with patch("business_tenants.database.connection", side_effect=[update_conn, read_conn]):
            result = business_tenants.update_settings(
                member_id, company_id, {"plant_automation_enabled": True}
            )
        self.assertTrue(result["plant_automation_enabled"])
        self.assertTrue(result["opportunity_matching_enabled"])
        update_call = update_conn.execute.call_args_list[1]
        self.assertEqual(update_call.args[1], [True, True, company_id, company_id, member_id])

    def test_assigned_manager_can_change_its_company_settings(self):
        company_id = "00000000-0000-0000-0000-000000000001"
        member_id = "00000000-0000-0000-0000-000000000002"
        update_conn = MagicMock()
        read_conn = MagicMock()
        update_conn.__enter__.return_value = update_conn
        read_conn.__enter__.return_value = read_conn
        update_conn.execute.return_value.fetchone.return_value = {"role": "manager"}
        read_conn.execute.return_value.fetchone.return_value = {
            "company_id": company_id, "business_name": "Example",
            "concierge_name": "Example Concierge", "role": "manager",
            "plant_automation_enabled": False, "opportunity_matching_enabled": False,
            "created_at": None, "updated_at": None,
        }
        with patch("business_tenants.database.connection", side_effect=[update_conn, read_conn]):
            result = business_tenants.update_settings(member_id, company_id, {"concierge_name": "Local Manager"})
        self.assertEqual(result["role"], "manager")
        update_sql = update_conn.execute.call_args_list[1].args[0]
        self.assertIn("member_id = %s::uuid", update_sql)
        self.assertIn("role IN ('owner','admin','manager')", update_sql)

    def test_cross_tenant_read_is_scoped_to_authenticated_member(self):
        connection = MagicMock()
        connection.__enter__.return_value = connection
        connection.execute.return_value.fetchone.return_value = None
        with patch("business_tenants.database.connection", return_value=connection):
            result = business_tenants.get_business(
                "00000000-0000-0000-0000-000000000002",
                "00000000-0000-0000-0000-000000000001",
            )
        self.assertIsNone(result)
        sql, params = connection.execute.call_args.args
        self.assertIn("m.member_id = %s::uuid AND b.company_id = %s::uuid", sql)
        self.assertEqual(params, ("00000000-0000-0000-0000-000000000002", "00000000-0000-0000-0000-000000000001"))

    def test_invalid_member_id_cannot_list_any_tenant(self):
        with self.assertRaises(business_tenants.BusinessMatrixError):
            business_tenants.list_businesses("not-a-member")

    def test_owner_can_assign_manager_only_within_company(self):
        company_id = "00000000-0000-0000-0000-000000000001"
        owner_id = "00000000-0000-0000-0000-000000000002"
        manager_id = "00000000-0000-0000-0000-000000000003"
        connection = MagicMock()
        connection.__enter__.return_value = connection
        connection.execute.side_effect = [
            MagicMock(fetchone=MagicMock(return_value={"role": "owner"})),
            MagicMock(),
            MagicMock(fetchone=MagicMock(return_value={
                "company_id": company_id, "business_name": "Example",
                "concierge_name": "Example Concierge", "role": "manager",
                "plant_automation_enabled": False, "opportunity_matching_enabled": False,
                "created_at": None, "updated_at": None,
            })),
        ]
        with patch("business_tenants.database.connection", return_value=connection):
            result = business_tenants.assign_member_role(owner_id, company_id, manager_id, "manager")
        self.assertEqual(result["role"], "manager")
        assignment_sql, assignment_params = connection.execute.call_args_list[1].args
        self.assertIn("company_id, member_id, role", assignment_sql)
        self.assertEqual(assignment_params, (company_id, manager_id, "manager"))

    def test_operator_cannot_assign_company_roles(self):
        connection = MagicMock()
        connection.__enter__.return_value = connection
        connection.execute.return_value.fetchone.return_value = {"role": "operator"}
        with patch("business_tenants.database.connection", return_value=connection):
            with self.assertRaises(PermissionError):
                business_tenants.assign_member_role(
                    "00000000-0000-0000-0000-000000000002",
                    "00000000-0000-0000-0000-000000000001",
                    "00000000-0000-0000-0000-000000000003",
                    "manager",
                )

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
