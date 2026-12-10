import unittest

import customer_asset_rights as rights


class CustomerAssetRightsPolicyTests(unittest.TestCase):
    def test_creator_can_edit_but_is_not_automatically_owner(self):
        self.assertTrue(rights.evaluate_asset_permission(
            role="creator", scopes={"read", "edit", "manage_rights"}, action="edit"
        ))
        self.assertFalse(rights.evaluate_asset_permission(
            role="creator", scopes={"read", "edit", "manage_rights"}, action="manage_rights"
        ))

    def test_legal_owner_requires_explicit_scope(self):
        self.assertTrue(rights.evaluate_asset_permission(
            role="legal_owner", scopes={"read", "export"}, action="export"
        ))
        self.assertFalse(rights.evaluate_asset_permission(
            role="legal_owner", scopes={"read"}, action="export"
        ))

    def test_joint_owner_is_scoped_and_transfer_is_never_implicit(self):
        self.assertTrue(rights.evaluate_asset_permission(
            role="joint_owner", scopes={"read", "share"}, action="share"
        ))
        self.assertFalse(rights.evaluate_asset_permission(
            role="joint_owner", scopes={"read", "transfer"}, action="transfer"
        ))

    def test_licensee_cannot_manage_rights_or_archive(self):
        scopes = {"read", "edit", "export", "manage_rights", "archive"}
        self.assertTrue(rights.evaluate_asset_permission(
            role="licensee", scopes=scopes, action="export"
        ))
        self.assertFalse(rights.evaluate_asset_permission(
            role="licensee", scopes=scopes, action="manage_rights"
        ))
        self.assertFalse(rights.evaluate_asset_permission(
            role="licensee", scopes=scopes, action="archive"
        ))

    def test_account_administrator_is_not_legal_owner(self):
        scopes = {"read", "edit", "export", "manage_rights"}
        self.assertTrue(rights.evaluate_asset_permission(
            role="administrator", scopes=scopes, action="edit"
        ))
        self.assertFalse(rights.evaluate_asset_permission(
            role="administrator", scopes=scopes, action="manage_rights"
        ))

    def test_unknown_action_role_or_scope_fails_closed(self):
        self.assertFalse(rights.evaluate_asset_permission(
            role="unknown", scopes={"read"}, action="read"
        ))
        self.assertFalse(rights.evaluate_asset_permission(
            role="legal_owner", scopes={"read", "superuser"}, action="read"
        ))
        self.assertFalse(rights.evaluate_asset_permission(
            role="legal_owner", scopes={"read"}, action="delete"
        ))

    def test_inactive_membership_denies_every_role(self):
        self.assertFalse(rights.evaluate_asset_permission(
            role="legal_owner", scopes={"read"}, action="read", membership_active=False
        ))

    def test_tenant_identity_is_not_a_right(self):
        # Membership/administrator status is necessary but not sufficient;
        # the database authorization query also requires an explicit asset-party row.
        self.assertIn("JOIN customer_asset_party_rights", rights.authorize_asset_action.__doc__)
        self.assertIn("m.membership_status='active'", rights.authorize_asset_action.__code__.co_consts)

    def test_schema_has_tenant_scoped_foreign_keys_and_append_only_audit(self):
        ddl = "\n".join(rights._SCHEMA)
        self.assertIn("FOREIGN KEY (tenant_id, asset_id)", ddl)
        self.assertIn("ON DELETE RESTRICT", ddl)
        self.assertIn("customer_asset_rights_events_append_only", ddl)
        self.assertIn("customer_asset_export_receipts_append_only", ddl)
        self.assertIn("customer_asset_rights_evidence_append_only", ddl)

    def test_schema_is_not_applied_implicitly(self):
        self.assertFalse(any("apply_schema()" in statement for statement in rights._SCHEMA))


if __name__ == "__main__":
    unittest.main()
