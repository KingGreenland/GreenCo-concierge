import json
import os
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from unittest.mock import patch

import app
import ip_guard_service
import owner_auth


class ConciergeHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # This HTTP suite mocks component stores; keep the production schema
        # preflight read-only while stubbing only its database dependency here.
        cls._schema_preflight = patch.object(
            app.database, "verify_tables_read_only",
            return_value={"ready": True, "tables_checked": [], "schema_creation": "not_performed"},
        )
        cls._schema_preflight.start()
        cls._schema_verify = patch.object(app.database, "verify_schema_read_only",
            return_value={"ready": True, "schema_creation": "not_performed"})
        cls._schema_verify.start()
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.port = cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls._schema_verify.stop()
        cls._schema_preflight.stop()
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def request(self, path, method="GET", payload=None, headers=None):
        body = json.dumps(payload) if payload is not None else None
        request_headers = dict(headers or {})
        if payload is not None:
            request_headers["Content-Type"] = "application/json"
        legacy_test_token = request_headers.pop("Authorization", "")
        test_owner_env = {
            "OWNER_EMAILS": "owner-one@example.com,owner-two@example.com",
            "OWNER_SESSION_SECRET": "test-owner-session-secret-" + ("x" * 32),
            "GOOGLE_CLIENT_ID": "test-client-id",
            "GOOGLE_CLIENT_SECRET": "test-client-secret",
            "GOOGLE_REDIRECT_URI": "https://greenco.example/auth/callback",
        }
        with patch.dict(os.environ, test_owner_env):
            if legacy_test_token in ("Bearer test-secret", "Bearer admin-secret"):
                request_headers["Cookie"] = owner_auth.SESSION_COOKIE + "=" + owner_auth.make_session("owner-one@example.com")
            connection = HTTPConnection("127.0.0.1", self.port, timeout=3)
            connection.request(method, path, body=body, headers=request_headers)
            response = connection.getresponse()
            response_body = response.read().decode("utf-8")
            response_headers = dict(response.getheaders())
            connection.close()
            return response.status, response_headers, response_body

    def test_homepage_is_served(self):
        status, headers, body = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn("GreenCo Concierge", body)
        self.assertEqual(headers.get("Content-Type"), "text/html; charset=utf-8")

    def test_homepage_discloses_platform_commission_and_product_release_gate(self):
        status, _, body = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn("5% platform commission", body)
        self.assertIn("Every new product passes review before release", body)
        self.assertIn("Separate AI security and IP reviewer", body)

    def test_products_page_discloses_commission_for_outside_vendors(self):
        status, _, body = self.request("/products")
        self.assertEqual(status, 200)
        self.assertIn("5% on qualifying sales through GreenCo", body)
        self.assertIn("outside-vendor product", body)
        self.assertIn("No charge or payout is active today", body)

    def test_business_operations_service_page_is_public_and_honest(self):
        status, _, body = self.request("/business-operations")
        self.assertEqual(status, 200)
        self.assertIn("Your business gets its own AI development department", body)
        self.assertIn("without a separate development fee for each program", body)
        self.assertIn("Internal use and selling are different paths", body)
        self.assertIn("not a claim that live AI development", body)

    def test_admin_page_is_served_without_caching(self):
        status, headers, body = self.request("/admin")
        self.assertEqual(status, 200)
        self.assertIn("Private inquiry administration", body)
        self.assertIn("no-store", headers.get("Cache-Control", ""))

    def test_privacy_and_terms_pages(self):
        for path, expected in (("/privacy", "Privacy notice"), ("/terms", "Website terms")):
            with self.subTest(path=path):
                status, _, body = self.request(path)
                self.assertEqual(status, 200)
                self.assertIn(expected, body)
                if path == "/privacy":
                    self.assertIn("365 days", body)
                    self.assertIn("remains disabled", body)
                if path == "/terms":
                    self.assertIn("intended 5% share applies per transaction", body)
                    self.assertIn("outside sales channels", body)
                    self.assertIn("intellectual-property release gate", body)

    def test_inquiry_retention_policy_is_365_days(self):
        import database
        self.assertEqual(database.INQUIRY_RETENTION_DAYS, 365)

    def test_health_and_status_are_honest_about_disabled_features(self):
        with patch.dict(os.environ, {"INTAKE_ENABLED": "false"}):
            for path in ("/health", "/api/status"):
                with self.subTest(path=path):
                    status, headers, body = self.request(path)
                    payload = json.loads(body)
                    self.assertEqual(status, 200)
                    self.assertEqual(payload["status"], "ok")
                    self.assertFalse(payload["capabilities"]["inquiry_storage"])
                    self.assertFalse(payload["capabilities"]["admin_queue"])
                    self.assertFalse(payload["capabilities"]["accounts"])
                    self.assertFalse(payload["capabilities"]["payments"])
                    # Local deterministic Concierge logic is active; external model runtime remains separately disabled.
                    self.assertTrue(payload["capabilities"]["ai_agent_runtime"])
                    self.assertFalse(payload["capabilities"]["external_model_runtime"])
                    self.assertTrue(all(value is False for value in payload["payment_methods"].values()))
                    self.assertIn("no-store", headers.get("Cache-Control", ""))

    def test_status_reports_database_connection_without_enabling_intake(self):
        with patch.dict(os.environ, {"INTAKE_ENABLED": "false", "DATABASE_URL": "postgresql://configured"}):
            with patch("app.database.ping", return_value=True) as ping:
                status, _, body = self.request("/api/status")
        payload = json.loads(body)
        self.assertEqual(status, 200)
        self.assertTrue(payload["database_connected"])
        self.assertFalse(payload["capabilities"]["inquiry_storage"])
        self.assertFalse(payload["capabilities"]["admin_queue"])
        self.assertFalse(payload["capabilities"]["transaction_billing"])
        self.assertFalse(payload["capabilities"]["provider_webhooks"])
        self.assertFalse(payload["capabilities"]["participation_registration"])
        ping.assert_called_once_with()

    def test_status_reports_database_unavailable_safely(self):
        with patch.dict(os.environ, {"INTAKE_ENABLED": "false"}):
            with patch("app.database.ping", return_value=False):
                status, _, body = self.request("/api/status")
        payload = json.loads(body)
        self.assertEqual(status, 200)
        self.assertFalse(payload["database_connected"])
        self.assertFalse(payload["capabilities"]["inquiry_storage"])

    def test_ip_status_does_not_confuse_database_with_release_gate_or_worker(self):
        with patch.dict(os.environ, {"INTAKE_ENABLED": "false", "DATABASE_URL": "postgresql://configured", "IP_GUARD_TOKEN": "configured-token"}):
            with patch("app.database.ping", return_value=True):
                status, _, body = self.request("/api/status")
        payload = json.loads(body)
        self.assertEqual(status, 200)
        self.assertTrue(payload["database_connected"])
        self.assertTrue(payload["capabilities"]["ip_clearance_database_connected"])
        self.assertFalse(payload["capabilities"]["ip_clearance_gate"])
        self.assertTrue(payload["capabilities"]["independent_ip_guard_token_configured"])
        self.assertFalse(payload["capabilities"]["independent_ip_guard_active"])

    def test_public_intake_stays_disabled_until_configured(self):
        with patch.dict(os.environ, {"INTAKE_ENABLED": "false"}):
            status, _, body = self.request(
                "/api/inquiries",
                method="POST",
                payload={"name": "Test", "email": "test@example.com", "interest": "Research", "message": "Testing"},
            )
        self.assertEqual(status, 503)
        self.assertIn("not enabled", body)

    def test_admin_api_requires_authentication(self):
        status, _, body = self.request("/api/admin/inquiries")
        self.assertEqual(status, 401)
        self.assertIn("authentication required", body)

    def test_participation_registration_page_is_served(self):
        status, _, body = self.request("/participation")
        self.assertEqual(status, 200)
        self.assertIn("Register a GreenCo-created product", body)
        self.assertIn("No billing or payout", body)
        self.assertIn("Registration currently closed", body)
        self.assertIn("disabled", body)

    def test_participation_enrollment_is_disabled_by_default(self):
        with patch.dict(os.environ, {"PARTICIPATION_INTAKE_ENABLED": "false"}):
            status, _, body = self.request(
                "/api/participation/enrollments",
                method="POST",
                payload={"full_name": "Test User"},
            )
        self.assertEqual(status, 503)
        self.assertIn("not open", body)

    def test_participation_enrollment_validates_agreements_before_storage(self):
        payload = {
            "full_name": "Test User", "email": "test@example.com",
            "country_code": "US", "product_id": "GC-PROD-001",
            "product_name": "Test Product", "sales_platform": "Storefront",
            "payment_provider": "Stripe", "transaction_currency": "USD", "payout_currency": "USD", "disclosure_acknowledged": True,
            "setup_only_acknowledged": False,
        }
        with patch.dict(os.environ, {"PARTICIPATION_INTAKE_ENABLED": "true", "DATABASE_URL": "postgresql://configured"}):
            with patch("app.rate_limited", return_value=False):
                with patch("app.database.initialize"):
                    with patch("app.database.create_participation_enrollment") as create:
                        status, _, body = self.request("/api/participation/enrollments", method="POST", payload=payload)
        self.assertEqual(status, 400)
        self.assertIn("acknowledgements", body)
        create.assert_not_called()

    def test_participation_enrollment_accepts_any_country_platform_and_currency(self):
        payload = {
            "full_name": "Test User", "email": "test@example.com",
            "country_code": "Curaçao",
            "product_id": "GC-PROD-001", "product_name": "Test Product",
            "sales_platform": "My Regional Creator Marketplace",
            "payment_provider": "Example Global Processor",
            "platform_product_ref": "catalog-xy9", "platform_price_ref": "plan-monthly",
            "transaction_currency": "BTC", "payout_currency": "USDC",
            "disclosure_acknowledged": True, "setup_only_acknowledged": True,
        }
        with patch.dict(os.environ, {"PARTICIPATION_INTAKE_ENABLED": "true", "DATABASE_URL": "postgresql://configured"}):
            with patch("app.rate_limited", return_value=False):
                with patch("app.database.initialize"):
                    with patch("app.database.create_participation_enrollment", return_value={"enrollment_ref": "GCP-TEST"}) as create:
                        status, _, body = self.request("/api/participation/enrollments", method="POST", payload=payload)
        self.assertEqual(status, 201)
        self.assertIn("GCP-TEST", body)
        stored = create.call_args.args[0]
        self.assertEqual(stored["country_code"], "Curaçao")
        self.assertEqual(stored["sales_platform"], "My Regional Creator Marketplace")
        self.assertEqual(stored["payment_provider"], "Example Global Processor")
        self.assertEqual(stored["platform_product_ref"], "catalog-xy9")
        self.assertEqual(stored["platform_price_ref"], "plan-monthly")
        self.assertEqual(stored["transaction_currency"], "BTC")
        self.assertEqual(stored["payout_currency"], "USDC")
        self.assertEqual(stored["disclosure_version"], app.PARTICIPATION_DISCLOSURE_VERSION)

    def test_participation_enrollment_defaults_payout_currency_to_sales_currency(self):
        payload = {
            "full_name": "Test User", "email": "test@example.com",
            "country_code": "US", "product_id": "GC-PROD-001",
            "product_name": "Test Product", "sales_platform": "Storefront",
            "payment_provider": "Processor", "transaction_currency": "JPY",
            "disclosure_acknowledged": True, "setup_only_acknowledged": True,
        }
        with patch.dict(os.environ, {"PARTICIPATION_INTAKE_ENABLED": "true", "DATABASE_URL": "postgresql://configured"}):
            with patch("app.rate_limited", return_value=False):
                with patch("app.database.initialize"):
                    with patch("app.database.create_participation_enrollment", return_value={"enrollment_ref": "GCP-TEST"}) as create:
                        status, _, _ = self.request("/api/participation/enrollments", method="POST", payload=payload)
        self.assertEqual(status, 201)
        stored = create.call_args.args[0]
        self.assertEqual(stored["transaction_currency"], "JPY")
        self.assertEqual(stored["payout_currency"], "JPY")

    def test_participation_enrollment_requires_transaction_currency(self):
        payload = {
            "full_name": "Test User", "email": "test@example.com",
            "country_code": "US", "product_id": "GC-PROD-001",
            "product_name": "Test Product", "sales_platform": "Storefront",
            "payment_provider": "Processor", "payout_currency": "USD",
            "disclosure_acknowledged": True, "setup_only_acknowledged": True,
        }
        with patch.dict(os.environ, {"PARTICIPATION_INTAKE_ENABLED": "true", "DATABASE_URL": "postgresql://configured"}):
            with patch("app.rate_limited", return_value=False):
                status, _, body = self.request("/api/participation/enrollments", method="POST", payload=payload)
        self.assertEqual(status, 400)
        self.assertIn("Complete all required fields", body)

    def test_participation_enrollment_rejects_missing_payment_provider(self):
        payload = {
            "full_name": "Test User", "email": "test@example.com",
            "country_code": "US", "product_id": "GC-PROD-001",
            "product_name": "Test Product", "sales_platform": "Storefront",
            "transaction_currency": "USD", "payout_currency": "USD", "disclosure_acknowledged": True,
            "setup_only_acknowledged": True,
        }
        with patch.dict(os.environ, {"PARTICIPATION_INTAKE_ENABLED": "true", "DATABASE_URL": "postgresql://configured"}):
            with patch("app.rate_limited", return_value=False):
                status, _, body = self.request("/api/participation/enrollments", method="POST", payload=payload)
        self.assertEqual(status, 400)
        self.assertIn("Complete all required fields", body)

    def test_participation_enrollment_rejects_invalid_product_reference(self):
        payload = {
            "full_name": "Test User", "email": "test@example.com",
            "country_code": "US", "product_id": "bad product / id",
            "product_name": "Test Product", "sales_platform": "Storefront",
            "payment_provider": "Processor", "transaction_currency": "USD", "payout_currency": "USD",
            "disclosure_acknowledged": True, "setup_only_acknowledged": True,
        }
        with patch.dict(os.environ, {"PARTICIPATION_INTAKE_ENABLED": "true", "DATABASE_URL": "postgresql://configured"}):
            with patch("app.rate_limited", return_value=False):
                status, _, body = self.request("/api/participation/enrollments", method="POST", payload=payload)
        self.assertEqual(status, 400)
        self.assertIn("product reference", body)

    def test_admin_page_uses_google_owner_sign_in_not_shared_token(self):
        status, _, body = self.request("/admin")
        self.assertEqual(status, 200)
        self.assertIn("Continue with Google", body)
        self.assertIn("Only the two approved GreenCo owner Google accounts", body)
        self.assertNotIn("greenco_admin_token", body)
        self.assertNotIn("Administrator token", body)

    def test_google_owner_login_starts_oidc_redirect(self):
        status, headers, _ = self.request("/auth/login")
        self.assertEqual(status, 302)
        self.assertTrue(headers.get("Location", "").startswith("https://accounts.google.com/"))
        self.assertIn("greenco_oauth_state=", headers.get("Set-Cookie", ""))
        self.assertIn("HttpOnly", headers.get("Set-Cookie", ""))

    def test_owner_auth_accepts_only_the_two_explicit_owner_emails(self):
        env = {
            "OWNER_EMAILS": "owner-one@example.com,owner-two@example.com",
            "OWNER_SESSION_SECRET": "test-owner-session-secret-" + ("x" * 32),
            "GOOGLE_CLIENT_ID": "test-client-id",
            "GOOGLE_CLIENT_SECRET": "test-client-secret",
            "GOOGLE_REDIRECT_URI": "https://greenco.example/auth/callback",
        }
        with patch.dict(os.environ, env):
            self.assertEqual(owner_auth.allowed_emails(), {
                "owner-one@example.com", "owner-two@example.com"
            })
            self.assertIsNotNone(owner_auth.session_email(
                owner_auth.SESSION_COOKIE + "=" + owner_auth.make_session("owner-one@example.com")
            ))
            with self.assertRaises(ValueError):
                owner_auth.make_session("outsider@example.com")

    def test_owner_session_rejects_tampering_and_expiration(self):
        env = {
            "OWNER_EMAILS": "owner-one@example.com,owner-two@example.com",
            "OWNER_SESSION_SECRET": "test-owner-session-secret-" + ("x" * 32),
            "GOOGLE_CLIENT_ID": "test-client-id",
            "GOOGLE_CLIENT_SECRET": "test-client-secret",
            "GOOGLE_REDIRECT_URI": "https://greenco.example/auth/callback",
        }
        with patch.dict(os.environ, env):
            token = owner_auth.make_session("owner-one@example.com", now=1000)
            self.assertIsNone(owner_auth.session_email(owner_auth.SESSION_COOKIE + "=" + token, now=1000 + owner_auth.SESSION_TTL_SECONDS))
            self.assertIsNone(owner_auth.session_email(owner_auth.SESSION_COOKIE + "=" + token + "tampered", now=1001))

    def test_legacy_admin_bearer_token_no_longer_authenticates(self):
        with patch.dict(os.environ, {"ADMIN_TOKEN": "legacy-secret"}):
            status, _, body = self.request(
                "/api/admin/auth-check", headers={"Authorization": "Bearer legacy-secret"}
            )
        self.assertEqual(status, 401)
        self.assertIn("authentication required", body)

    def test_admin_auth_check_requires_owner_session(self):
        status, _, body = self.request("/api/admin/auth-check")
        self.assertEqual(status, 401)
        self.assertIn("authentication required", body)
        with patch.dict(os.environ, {"ADMIN_TOKEN": "test-secret"}):
            status, _, body = self.request("/api/admin/auth-check", headers={"Authorization": "Bearer test-secret"})
        self.assertEqual(status, 200)
        self.assertIn("authenticated", body)

    def test_admin_can_review_existing_registrations_when_public_intake_is_closed(self):
        with patch.dict(os.environ, {"PARTICIPATION_INTAKE_ENABLED": "false", "DATABASE_URL": "postgresql://configured", "ADMIN_TOKEN": "test-secret"}):
            with patch("app.database.verify_tables_read_only"):
                with patch("app.database.list_participation_enrollments", return_value=[]) as listing:
                    status, _, body = self.request(
                        "/api/admin/participation-enrollments",
                        headers={"Authorization": "Bearer test-secret"},
                    )
        self.assertEqual(status, 200)
        self.assertIn('"enrollments": []', body)
        listing.assert_called_once_with()

    def test_gate_program_bypass_check_is_owner_scoped_and_simulation_only(self):
        class FakeGateController:
            def program_bypass_check(self, *, gate_id, program_id, function_id):
                return {
                    "gate_id": gate_id, "program_id": program_id,
                    "function_id": function_id, "decision": "HOLD",
                    "allowed_in_simulation": False,
                    "operational_authorization": False,
                    "physical_actuation_performed": False,
                }

        fake = FakeGateController()
        with (
            patch("app.is_clone_deployment", return_value=True),
            patch.object(app.Handler, "secure_transport_request", return_value=True),
            patch.object(app.Handler, "same_origin_request", return_value=True),
            patch.object(app.Handler, "authorized", return_value=True),
            patch("app.rate_limited", return_value=False),
            patch("gate_control_protocol.controller", return_value=fake),
        ):
            status, _, body = self.request(
                "/api/clone-interface/gates", method="POST",
                payload={
                    "action": "program_bypass_check",
                    "gate_id": "GATE-0001",
                    "program_id": "fixture-program",
                    "function_id": "fixture-function",
                },
                headers={"Origin": "https://greenco.example"},
            )
        self.assertEqual(status, 202)
        result = json.loads(body)
        self.assertEqual(result["decision"], "HOLD")
        self.assertFalse(result["operational_authorization"])
        self.assertFalse(result["physical_actuation_performed"])

    def test_secure_transport_rejects_raw_forwarded_proto_and_requires_signed_local_proxy(self):
        import trusted_proxy_headers
        from unittest.mock import patch

        request = type("Request", (), {})()
        request.client_address = ("127.0.0.1", 43210)
        request.command = "GET"
        request.path = "/gate-control"
        request.connection = object()
        request.headers = {"X-Forwarded-Proto": "https"}
        secret = "fixture-proxy-secret-material-at-least-32-bytes"
        with patch.dict(os.environ, {"GREENCO_PROXY_SHARED_SECRET": secret}):
            self.assertFalse(app.Handler.secure_transport_request(request))
            request.headers = trusted_proxy_headers.build_trusted_forward_headers(
                inbound_headers={"X-Forwarded-Proto": "https"},
                peer_ip="203.0.113.8", method="GET", path="/gate-control",
                trusted_proxy_cidrs="203.0.113.0/24", secret=secret,
            )
            self.assertTrue(app.Handler.secure_transport_request(request))
            request.path = "/admin"
            self.assertFalse(app.Handler.secure_transport_request(request))

    def test_participation_admin_endpoint_requires_authentication(self):
        status, _, body = self.request("/api/admin/participation-enrollments")
        self.assertEqual(status, 401)
        self.assertIn("authentication required", body)

    def test_participation_review_status_requires_admin_and_valid_status(self):
        with patch.dict(os.environ, {"PARTICIPATION_INTAKE_ENABLED": "false", "DATABASE_URL": "postgresql://configured", "ADMIN_TOKEN": "test-secret"}):
            with patch("app.database.initialize"):
                with patch("app.database.update_participation_enrollment_status", return_value={"id": 7, "status": "reviewing"}) as update:
                    status, _, body = self.request(
                        "/api/admin/participation-enrollments/7",
                        method="PATCH",
                        payload={"status": "reviewing"},
                        headers={"Authorization": "Bearer test-secret"},
                    )
        self.assertEqual(status, 200)
        self.assertIn("reviewing", body)
        update.assert_called_once_with(7, "reviewing")

    def test_participation_review_rejects_invalid_status(self):
        with patch.dict(os.environ, {"PARTICIPATION_INTAKE_ENABLED": "true", "DATABASE_URL": "postgresql://configured", "ADMIN_TOKEN": "test-secret"}):
            status, _, body = self.request(
                "/api/admin/participation-enrollments/7",
                method="PATCH",
                payload={"status": "paid"},
                headers={"Authorization": "Bearer test-secret"},
            )
        self.assertEqual(status, 400)
        self.assertIn("Invalid participation status", body)

    def test_admin_product_registry_requires_authentication(self):
        status, _, body = self.request("/api/admin/participation-products")
        self.assertEqual(status, 401)
        self.assertIn("authentication required", body)

    def test_admin_transaction_ledger_requires_authentication(self):
        status, _, body = self.request("/api/admin/participation-transactions")
        self.assertEqual(status, 401)
        self.assertIn("authentication required", body)

    def test_admin_adjustment_ledger_requires_authentication(self):
        status, _, body = self.request("/api/admin/participation-adjustments")
        self.assertEqual(status, 401)
        self.assertIn("authentication required", body)

    def test_product_review_updates_only_verification_and_provider_coverage(self):
        with patch.dict(os.environ, {"DATABASE_URL": "postgresql://configured", "ADMIN_TOKEN": "test-secret"}):
            with patch("app.database.initialize"):
                with patch("app.database.update_participation_product_review", return_value={"product_id": "GC-001", "product_verification_status": "verified", "provider_coverage_status": "supported", "agreement_status": "not_accepted"}) as update:
                    status, _, body = self.request(
                        "/api/admin/participation-products/GC-001",
                        method="PATCH",
                        payload={"product_verification_status": "verified", "provider_coverage_status": "supported", "review_note": "Provider checked"},
                        headers={"Authorization": "Bearer test-secret"},
                    )
        self.assertEqual(status, 200)
        self.assertIn("not_accepted", body)
        update.assert_called_once_with("GC-001", "verified", "supported", "Provider checked")

    def test_admin_page_includes_signed_agreement_evidence_panel(self):
        status, _, body = self.request("/admin")
        self.assertEqual(status, 200)
        self.assertIn("Signed product agreement records", body)
        self.assertIn("Record signed agreement", body)
        self.assertIn("External signed document reference", body)

    def test_admin_agreement_list_requires_authentication(self):
        status, _, body = self.request("/api/admin/participation-agreements")
        self.assertEqual(status, 401)
        self.assertIn("authentication required", body)

    def test_admin_agreement_record_requires_authentication(self):
        status, _, body = self.request(
            "/api/admin/participation-agreements",
            method="POST",
            payload={"product_id": "GC-001"},
        )
        self.assertEqual(status, 401)
        self.assertIn("authentication required", body)

    def test_admin_agreement_record_validates_final_terms_hash(self):
        payload = {
            "product_id": "GC-001", "version": "v1",
            "terms_sha256": "not-a-hash", "accepted_by_email": "customer@example.com",
            "acceptance_method": "External e-sign", "acceptance_evidence_ref": "doc-123",
            "accepted_at": "2026-01-01T00:00:00Z", "effective_at": "2026-01-01T00:00:00Z",
        }
        with patch.dict(os.environ, {"DATABASE_URL": "postgresql://configured", "ADMIN_TOKEN": "test-secret"}):
            with patch("app.database.initialize"):
                with patch("app.database.record_external_participation_agreement", side_effect=ValueError("The final agreement SHA-256 must be 64 hexadecimal characters")) as record:
                    status, _, body = self.request(
                        "/api/admin/participation-agreements", method="POST", payload=payload,
                        headers={"Authorization": "Bearer test-secret"},
                    )
        self.assertEqual(status, 400)
        self.assertIn("SHA-256", body)
        record.assert_called_once()

    def test_admin_provider_mapping_requires_authentication(self):
        status, _, body = self.request(
            "/api/admin/participation-products/GC-001/provider-mapping",
            method="PATCH",
            payload={"provider_account_ref": "acct-1", "provider_product_ref": "prod-1"},
        )
        self.assertEqual(status, 401)
        self.assertIn("authentication required", body)

    def test_admin_provider_mapping_requires_both_exact_references(self):
        with patch.dict(os.environ, {"DATABASE_URL": "postgresql://configured", "ADMIN_TOKEN": "test-secret"}):
            with patch("app.database.initialize"):
                with patch("app.database.update_participation_provider_mapping", side_effect=ValueError("Provider merchant/account and product references are required")) as update:
                    status, _, body = self.request(
                        "/api/admin/participation-products/GC-001/provider-mapping",
                        method="PATCH",
                        payload={"provider_account_ref": "", "provider_product_ref": ""},
                        headers={"Authorization": "Bearer test-secret"},
                    )
        self.assertEqual(status, 400)
        self.assertIn("merchant/account and product", body)
        update.assert_called_once()

    def test_product_review_rejects_invalid_status(self):
        with patch.dict(os.environ, {"DATABASE_URL": "postgresql://configured", "ADMIN_TOKEN": "test-secret"}):
            status, _, body = self.request(
                "/api/admin/participation-products/GC-001",
                method="PATCH",
                payload={"product_verification_status": "paid", "provider_coverage_status": "supported"},
                headers={"Authorization": "Bearer test-secret"},
            )
        self.assertEqual(status, 400)
        self.assertIn("Invalid product or provider review status", body)

    def test_participation_page_is_provider_neutral_and_closed_until_approved(self):
        status, _, body = self.request("/participation")
        self.assertEqual(status, 200)
        for field in ('country_code', 'sales_platform', 'payment_provider', 'transaction_currency', 'payout_currency'):
            self.assertIn('id="' + field + '"', body)
        self.assertIn("any country or territory", body.lower())
        self.assertIn("any currency or asset code", body.lower())
        self.assertIn('type="submit" disabled', body)
        self.assertIn("No billing or payout starts", body)

    def test_ip_clearance_console_requires_owner_authentication(self):
        status, _, _ = self.request("/ip-clearance")
        self.assertEqual(status, 401)
        status, headers, body = self.request("/ip-clearance", headers={"Authorization": "Bearer test-secret"})
        self.assertEqual(status, 200)
        self.assertIn("Independent Security & IP Clearance", body)
        self.assertIn("noindex,nofollow", body)
        self.assertIn("Production gate", body)

    def test_ip_clearance_admin_api_requires_authentication(self):
        status, _, body = self.request("/api/admin/ip-clearance")
        self.assertEqual(status, 401)
        self.assertIn("authentication required", body)

    def test_independent_ip_review_endpoint_requires_separate_authentication(self):
        with patch.dict(os.environ, {"ADMIN_TOKEN": "admin-secret", "IP_GUARD_TOKEN": "guard-secret"}):
            status, _, body = self.request(
                "/api/internal/ip-guard/review",
                method="POST",
                payload={"product_id": "GC-IP-1", "independent_review_status": "passed", "independent_review_ref": "review-1"},
                headers={"Authorization": "Bearer admin-secret"},
            )
        self.assertEqual(status, 401)
        self.assertIn("Independent IP reviewer authentication required", body)

    def test_independent_review_status_is_a_separate_guard_only_field(self):
        import database
        self.assertEqual(database.IP_CLEARANCE_FIELDS["independent_review_status"], {"pending", "blocked", "passed"})

    def test_admin_cannot_set_independent_review_status(self):
        import database
        with self.assertRaisesRegex(ValueError, "separately authenticated"):
            database.update_ip_clearance_case(
                "GC-IP-1",
                {"independent_review_status": "passed"},
                actor_type="administrator",
            )

    def test_independent_ip_guard_precheck_blocks_incomplete_case(self):
        case = {
            "protection_route": "pending",
            "patent_search_status": "pending",
            "protection_package_presented": False,
            "rights_status": "pending",
            "rights_evidence_ref": None,
            "ownership_verified": False,
            "confidentiality_reviewed": False,
            "public_disclosure_reviewed": False,
            "freedom_to_operate_status": "pending",
            "counsel_review_ref": None,
            "implementation_verified": False,
            "owner_approval": False,
        }
        self.assertFalse(ip_guard_service.complete_for_model(case))

    def test_independent_ip_guard_precheck_accepts_complete_evidence_for_model_review(self):
        case = {
            "product_id": "GC-TEST-1",
            "product_name": "Synthetic Test Product",
            "jurisdictions": "US",
            "protection_route": "patent_application",
            "patent_search_status": "completed",
            "protection_package_presented": True,
            "rights_status": "filed",
            "rights_evidence_ref": "application-reference",
            "ownership_verified": True,
            "confidentiality_reviewed": True,
            "public_disclosure_reviewed": True,
            "freedom_to_operate_status": "reviewed",
            "counsel_review_ref": "counsel-reference",
            "implementation_verified": True,
            "owner_approval": True,
        }
        self.assertTrue(ip_guard_service.complete_for_model(case))

    def test_ip_gate_blocks_missing_or_incomplete_clearance(self):
        import database
        case = {
            "protection_route": "pending",
            "patent_search_status": "pending",
            "protection_package_presented": False,
            "rights_status": "pending",
            "rights_evidence_ref": None,
            "ownership_verified": False,
            "confidentiality_reviewed": False,
            "public_disclosure_reviewed": False,
            "freedom_to_operate_status": "pending",
            "counsel_review_ref": None,
            "implementation_verified": False,
            "independent_review_status": "pending",
            "independent_review_ref": None,
            "owner_approval": False,
        }
        decision = database._ip_clearance_decision(case)
        self.assertFalse(decision["allowed"])
        self.assertEqual(decision["decision_status"], "blocked")
        self.assertGreater(len(decision["reasons"]), 5)

    def test_ip_gate_clears_only_when_all_evidence_and_approvals_exist(self):
        import database
        case = {
            "protection_route": "patent_application",
            "patent_search_status": "completed",
            "protection_package_presented": True,
            "rights_status": "filed",
            "rights_evidence_ref": "PATENT-APPLICATION-REF",
            "ownership_verified": True,
            "confidentiality_reviewed": True,
            "public_disclosure_reviewed": True,
            "freedom_to_operate_status": "reviewed",
            "counsel_review_ref": "COUNSEL-REVIEW-REF",
            "implementation_verified": True,
            "independent_review_status": "passed",
            "independent_review_ref": "INDEPENDENT-REVIEW-REF",
            "owner_approval": True,
        }
        decision = database._ip_clearance_decision(case)
        self.assertTrue(decision["allowed"])
        self.assertEqual(decision["decision_status"], "cleared")
        self.assertEqual(decision["reasons"], [])

    def test_unknown_route_returns_404(self):
        status, _, body = self.request("/not-a-real-page")
        self.assertEqual(status, 404)
        self.assertEqual(body, "Page not found")

    def test_security_headers_are_present(self):
        status, headers, _ = self.request("/")
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(headers.get("X-Frame-Options"), "DENY")
        self.assertIn("default-src 'self'", headers.get("Content-Security-Policy", ""))
        self.assertIn("geolocation=()", headers.get("Permissions-Policy", ""))


if __name__ == "__main__":
    unittest.main()
