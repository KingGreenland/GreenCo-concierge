import unittest
from unittest.mock import patch
import access_boundary


class AccessBoundaryTests(unittest.TestCase):
    def test_unknown_resources_and_actions_are_rejected(self):
        for payload in (
            {"resource_type":"entire_phone","resource_ref":"device","purpose":"task","actions":["read"],"confirmed":True},
            {"resource_type":"cloud_folder","resource_ref":"f1","purpose":"task","actions":["admin"],"confirmed":True},
            {"resource_type":"cloud_folder","resource_ref":"f1","purpose":"","actions":["read"],"confirmed":True},
        ):
            with self.subTest(payload=payload), self.assertRaises(access_boundary.AccessGrantError):
                access_boundary.create_grant("member", payload)

    def test_task_grant_defaults_to_one_hour(self):
        with patch.object(access_boundary.database, "connection") as connection:
            conn = connection.return_value.__enter__.return_value
            grant = access_boundary.create_grant("00000000-0000-0000-0000-000000000001", {
                "resource_type":"cloud_folder","resource_ref":"folder-1",
                "purpose":"Upload this recovery archive","actions":["create"],"confirmed":True
            })
        self.assertFalse(grant["persistent"])
        self.assertEqual(grant["actions"], ["create"])
        self.assertEqual(conn.execute.call_count, 2)

    def test_persistent_grant_requires_explicit_flag_and_is_capped(self):
        base = {"resource_type":"cloud_folder","resource_ref":"folder-1","purpose":"backup","actions":["create"],"confirmed":True}
        with self.assertRaises(access_boundary.AccessGrantError):
            access_boundary.create_grant("member", {**base,"duration_seconds":7200})
        with self.assertRaises(access_boundary.AccessGrantError):
            access_boundary.create_grant("member", {**base,"persistent":True,"duration_seconds":access_boundary.MAX_GRANT_SECONDS+1})


    def test_access_check_is_member_resource_and_action_scoped(self):
        with patch.object(access_boundary.database, "connection") as connection:
            conn = connection.return_value.__enter__.return_value
            conn.execute.return_value.fetchone.return_value = {"actions": ["read"], "purpose": "Read selected folder"}
            allowed = access_boundary.authorize_access(
                "00000000-0000-0000-0000-000000000001",
                "00000000-0000-0000-0000-000000000002",
                "cloud_folder", "folder-1", "read"
            )
            self.assertTrue(allowed)
            query, params = conn.execute.call_args_list[0][0]
            self.assertIn("member_id=%s::uuid", query)
            self.assertIn("resource_ref=%s", query)
            self.assertEqual(params, (
                "00000000-0000-0000-0000-000000000002",
                "00000000-0000-0000-0000-000000000001",
                "cloud_folder", "folder-1"
            ))

    def test_insufficient_action_scope_is_denied_and_audited(self):
        with patch.object(access_boundary.database, "connection") as connection:
            conn = connection.return_value.__enter__.return_value
            conn.execute.return_value.fetchone.return_value = {"actions": ["read"], "purpose": "Read only"}
            allowed = access_boundary.authorize_access(
                "00000000-0000-0000-0000-000000000001",
                "00000000-0000-0000-0000-000000000002",
                "cloud_folder", "folder-1", "delete"
            )
            self.assertFalse(allowed)
            audit_query, audit_params = conn.execute.call_args_list[1][0]
            self.assertIn("'access_attempt'", audit_query)
            self.assertEqual(audit_params[-1], "denied")

    def test_invalid_grant_is_denied(self):
        self.assertFalse(access_boundary.authorize_access("member","bad-id","cloud_folder","folder-1","read"))
        self.assertFalse(access_boundary.authorize_access("member","00000000-0000-0000-0000-000000000001","cloud_folder","folder-1","admin"))


if __name__ == "__main__":
    unittest.main()
