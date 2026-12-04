import unittest
import business_concierge_federation as federation


class BusinessConciergeFederationTests(unittest.TestCase):
    def registration(self, **updates):
        payload = {"company_id": "11111111-1111-4111-8111-111111111111", "display_name": "Atlas Concierge",
                   "endpoint_id": "atlas-prod-matrix", "roles": ["company_concierge", "billing_coordinator"]}
        payload.update(updates)
        return payload

    def test_registration_requires_company_admin_and_is_company_scoped(self):
        with self.assertRaises(federation.FederationPermissionError):
            federation.register_business_concierge(self.registration(), company_admin_approved=False)
        result = federation.register_business_concierge(self.registration(), company_admin_approved=True)
        self.assertEqual(result["display_name"], "Atlas Concierge")
        self.assertTrue(result["tenant_data_isolation"])
        self.assertEqual(result["central_matrix_access"], "approved_handoff_envelopes_only")
        self.assertEqual(result["registration_status"], "pending_secure_connector")

    def test_registration_rejects_unknown_role_and_unsafe_endpoint_identifier(self):
        with self.assertRaises(federation.FederationError):
            federation.register_business_concierge(self.registration(roles=["root_admin"]), company_admin_approved=True)
        with self.assertRaises(federation.FederationError):
            federation.register_business_concierge(self.registration(endpoint_id="https://untrusted.example"), company_admin_approved=True)

    def test_handoff_is_scoped_and_does_not_include_machine_or_payment_commands(self):
        handoff = federation.build_handoff(
            company_id="11111111-1111-4111-8111-111111111111", concierge_id="bizconcierge-11111111-1111-4111-8111-111111111111",
            handoff_type="production_opportunity", reference_id="order-456",
            payload_summary="Customer demand for 250 aluminum brackets.",
            requested_action="Assess capability and return a quote proposal."
        )
        self.assertEqual(handoff["status"], "awaiting_business_concierge")
        self.assertTrue(handoff["company_approval_required"])
        self.assertFalse(handoff["audit"]["machine_commands_included"])
        self.assertFalse(handoff["audit"]["payment_instructions_included"])

    def test_handoff_converts_to_signed_connector_payload(self):
        handoff = federation.build_handoff(
            company_id="11111111-1111-4111-8111-111111111111",
            concierge_id="bizconcierge-11111111-1111-4111-8111-111111111111",
            handoff_type="production_opportunity", reference_id="opportunity-1",
            payload_summary="Review a customer production request.",
            requested_action="Return a capability and quote proposal."
        )
        message = federation.to_transport_message(handoff)
        self.assertEqual(message["message_type"], "production_opportunity")
        self.assertEqual(message["message_id"], handoff["message_id"])
        self.assertEqual(set(message), {
            "message_id", "message_type", "reference_id", "summary",
            "requested_action", "created_at"
        })

    def test_federation_rejects_malformed_roles_and_non_boolean_approval(self):
        with self.assertRaises(federation.FederationError):
            federation.register_business_concierge(
                self.registration(roles=[[]]), company_admin_approved=True
            )
        with self.assertRaises(federation.FederationPermissionError):
            federation.register_business_concierge(
                self.registration(), company_admin_approved="true"
            )
        with self.assertRaises(federation.FederationError):
            federation.build_handoff(
                company_id="11111111-1111-4111-8111-111111111111",
                concierge_id="bizconcierge-11111111-1111-4111-8111-111111111111",
                handoff_type=[], reference_id="ref-1", payload_summary="Summary",
                requested_action="Review.", requires_company_approval=True,
            )
        with self.assertRaises(federation.FederationError):
            federation.build_handoff(
                company_id="11111111-1111-4111-8111-111111111111",
                concierge_id="bizconcierge-11111111-1111-4111-8111-111111111111",
                handoff_type="quote_request", reference_id="ref-1",
                payload_summary="Summary", requested_action="Review.",
                requires_company_approval="false",
            )

    def test_federation_response_requires_literal_boolean_approval(self):
        handoff = federation.build_handoff(
            company_id="11111111-1111-4111-8111-111111111111",
            concierge_id="bizconcierge-11111111-1111-4111-8111-111111111111",
            handoff_type="quote_request", reference_id="quote-1",
            payload_summary="Prepare quote.", requested_action="Return estimate.",
        )
        base = {
            "handoff_id": handoff["handoff_id"],
            "company_id": handoff["company_id"],
            "status": "proposed",
            "note": "Reviewing capacity.",
        }
        with self.assertRaises(federation.FederationError):
            federation.validate_handoff_response(
                handoff, {**base, "company_approval": 1},
                authenticated_business_concierge=True,
            )
        with self.assertRaises(federation.FederationError):
            federation.validate_handoff_response(
                handoff, {**base, "status": []},
                authenticated_business_concierge=True,
            )

    def test_handoff_rejects_concierge_identity_for_another_company(self):
        with self.assertRaises(federation.FederationPermissionError):
            federation.build_handoff(
                company_id="11111111-1111-4111-8111-111111111111",
                concierge_id="bizconcierge-99999999-9999-4999-8999-999999999999",
                handoff_type="quote_request", reference_id="quote-1",
                payload_summary="Prepare a quote.", requested_action="Return estimate."
            )

    def test_only_authenticated_recipient_can_respond(self):
        handoff = federation.build_handoff(
            company_id="11111111-1111-4111-8111-111111111111", concierge_id="bizconcierge-11111111-1111-4111-8111-111111111111",
            handoff_type="quote_request", reference_id="quote-1",
            payload_summary="Prepare quote for requested production.",
            requested_action="Return estimate and assumptions."
        )
        response = {"handoff_id": handoff["handoff_id"], "company_id": "11111111-1111-4111-8111-111111111111",
                    "status": "proposed", "note": "Reviewing capacity."}
        with self.assertRaises(federation.FederationPermissionError):
            federation.validate_handoff_response(handoff, response, authenticated_business_concierge=False)
        accepted = federation.validate_handoff_response(handoff, response, authenticated_business_concierge=True)
        self.assertEqual(accepted["status"], "proposed")
        self.assertFalse(accepted["machine_action_executed"])
        self.assertFalse(accepted["payment_executed"])

    def test_cross_company_response_is_rejected(self):
        handoff = federation.build_handoff(
            company_id="11111111-1111-4111-8111-111111111111", concierge_id="bizconcierge-11111111-1111-4111-8111-111111111111",
            handoff_type="billing_statement", reference_id="invoice-1",
            payload_summary="Statement is ready for review.",
            requested_action="Reconcile the statement."
        )
        response = {"handoff_id": handoff["handoff_id"], "company_id": "99999999-9999-4999-8999-999999999999",
                    "status": "completed", "note": "Done."}
        with self.assertRaises(federation.FederationPermissionError):
            federation.validate_handoff_response(handoff, response, authenticated_business_concierge=True)

    def test_billing_and_production_handoffs_are_only_workflow_messages(self):
        for kind in ("billing_statement", "production_status", "material_forecast"):
            handoff = federation.build_handoff(
                company_id="11111111-1111-4111-8111-111111111111", concierge_id="bizconcierge-11111111-1111-4111-8111-111111111111",
                handoff_type=kind, reference_id="ref-1",
                payload_summary="Workflow handoff summary.",
                requested_action="Review and respond."
            )
            self.assertEqual(handoff["status"], "awaiting_business_concierge")
            self.assertFalse(handoff["audit"]["payment_instructions_included"])

    def test_capability_report_does_not_claim_connected_federation(self):
        report = federation.capability_report()
        self.assertEqual(report["secure_remote_transport"], "signed_connector_and_worker_source_present_but_not_live_paired")
        self.assertFalse(report["automatic_payment"])
        self.assertEqual(report["billing_ledger_and_settlement"], "not_connected")
        self.assertEqual(report["tenant_isolation"], "persisted_business_matrix_foundation_in_staged_candidate")
        self.assertEqual(report["status"], "staged_contract_tenant_and_transport_foundation_not_live")


if __name__ == "__main__":
    unittest.main()
