import inspect
import json
import re
import unittest
from pathlib import Path

import database
import customer_asset_rights as rights


class CustomerAssetRightsPolicyTests(unittest.TestCase):
    def test_creator_can_edit_but_is_not_automatically_owner(self):
        self.assertTrue(rights.evaluate_asset_permission(role="creator", scopes={"read", "edit"}, action="edit"))
        self.assertFalse(rights.evaluate_asset_permission(role="creator", scopes={"read", "edit", "manage_rights"}, action="manage_rights"))

    def test_legal_owner_requires_explicit_scope(self):
        self.assertTrue(rights.evaluate_asset_permission(role="legal_owner", scopes={"read", "export"}, action="export"))
        self.assertFalse(rights.evaluate_asset_permission(role="legal_owner", scopes={"read"}, action="export"))

    def test_joint_owner_is_scoped_and_transfer_is_never_implicit(self):
        self.assertTrue(rights.evaluate_asset_permission(role="joint_owner", scopes={"read", "share"}, action="share"))
        self.assertFalse(rights.evaluate_asset_permission(role="joint_owner", scopes={"read", "transfer"}, action="transfer"))

    def test_licensee_cannot_manage_rights_or_archive(self):
        scopes = {"read", "edit", "export", "manage_rights", "archive"}
        self.assertTrue(rights.evaluate_asset_permission(role="licensee", scopes=scopes, action="export"))
        self.assertFalse(rights.evaluate_asset_permission(role="licensee", scopes=scopes, action="manage_rights"))
        self.assertFalse(rights.evaluate_asset_permission(role="licensee", scopes=scopes, action="archive"))

    def test_account_administrator_is_not_legal_owner(self):
        scopes = {"read", "edit", "export", "manage_rights"}
        self.assertTrue(rights.evaluate_asset_permission(role="administrator", scopes=scopes, action="edit"))
        self.assertFalse(rights.evaluate_asset_permission(role="administrator", scopes=scopes, action="manage_rights"))

    def test_unknown_action_role_or_scope_fails_closed(self):
        self.assertFalse(rights.evaluate_asset_permission(role="unknown", scopes={"read"}, action="read"))
        self.assertFalse(rights.evaluate_asset_permission(role="legal_owner", scopes={"read", "superuser"}, action="read"))
        self.assertFalse(rights.evaluate_asset_permission(role="legal_owner", scopes={"read"}, action="delete"))

    def test_inactive_membership_denies_every_role(self):
        self.assertFalse(rights.evaluate_asset_permission(role="legal_owner", scopes={"read"}, action="read", membership_active=False))

    def test_tenant_identity_is_not_a_right(self):
        source = inspect.getsource(rights.authorize_asset_action)
        self.assertIn("JOIN customer_asset_party_rights", source)
        self.assertIn("customer_asset_rights_evidence_reviews", source)
        self.assertIn("matrix_asset_rights_read_only_connection", source)
        self.assertIn("m.membership_status='active'", source)

    def test_schema_has_tenant_scoped_foreign_keys_and_append_only_audit(self):
        ddl = "\n".join(rights._SCHEMA)
        self.assertIn("FOREIGN KEY (tenant_id, asset_id)", ddl)
        self.assertIn("ON DELETE RESTRICT", ddl)
        self.assertIn("customer_asset_rights_events_append_only", ddl)
        self.assertIn("customer_asset_export_receipts_append_only", ddl)
        self.assertIn("customer_asset_rights_evidence_reviews_append_only", ddl)
        self.assertIn("JOIN LATERAL", ddl + inspect.getsource(rights.authorize_asset_action))

    def test_schema_and_reader_allowlist_match_exactly(self):
        ddl = "\\n".join(rights._SCHEMA)
        names = set(re.findall(r"CREATE TABLE IF NOT EXISTS ([a-z_]+)", ddl))
        allowed = {name for schema, name in database.MATRIX_ASSET_RIGHTS_READ_TABLES}
        self.assertEqual(names, allowed)
        self.assertEqual(len(allowed), 11)
        self.assertTrue(database.MATRIX_ASSET_RIGHTS_READ_TABLES.isdisjoint(database.MATRIX_READ_TABLES))

    def test_schema_is_not_applied_implicitly(self):
        self.assertFalse(any("apply_schema()" in statement for statement in rights._SCHEMA))

    def test_rights_and_language_assets_are_in_portable_clone_manifest(self):
        root = Path(__file__).resolve().parents[1]
        manifest = json.loads((root / "CLONE_RUNTIME_MANIFEST.json").read_text(encoding="utf-8"))
        required = set(manifest["required_files"])
        for path in (
            "customer_asset_rights.py",
            "tests/test_customer_asset_rights.py",
            "tests/test_language_intelligence.py",
            "knowledge/developer/matrix-language-intelligence-and-adaptation-service.md",
            "knowledge/developer/kjv-moral-reference-index.md",
        ):
            with self.subTest(path=path):
                self.assertIn(path, required)


if __name__ == "__main__":
    unittest.main()
