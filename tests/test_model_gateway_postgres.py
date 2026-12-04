"""PostgreSQL acceptance tests for member AI consent and metering."""
import unittest
import uuid
from unittest.mock import patch

import database
import member_projects
import model_gateway


@unittest.skipUnless(database.database_url(), "DATABASE_URL is not configured; run PostgreSQL integration CI")
class ModelGatewayPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with database.connection() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS member_accounts (member_id UUID PRIMARY KEY)")
        member_projects.initialize()
        model_gateway.initialize()

    def setUp(self):
        self.member_id = str(uuid.uuid4())
        with database.connection() as conn:
            conn.execute("INSERT INTO member_accounts(member_id) VALUES (%s::uuid)", (self.member_id,))
        self.project = member_projects.create_project(self.member_id, {
            "title": "AI gateway acceptance", "description": "Test consent and budget metering.",
            "category": "software",
        })

    def tearDown(self):
        with database.connection() as conn:
            conn.execute("DELETE FROM member_accounts WHERE member_id=%s::uuid", (self.member_id,))

    def test_member_consent_can_be_granted_and_revoked_for_approved_model(self):
        config = model_gateway.GatewayConfig(
            enabled=True, provider_approved=True, spend_approved=True,
            provider_id="custom_json", model_id="test-model",
            api_url="https://models.example.test/v1/complete", api_key="test-secret",
            allowed_hosts=("models.example.test",),
            daily_budget_micros=100_000_000, member_daily_budget_micros=20_000_000, max_request_micros=10_000_000,
            input_rate_micros_per_million=5_000_000,
            output_rate_micros_per_million=15_000_000,
            max_input_tokens=1000, max_output_tokens=500, timeout_seconds=10,
        )
        with patch.object(model_gateway, "load_config", return_value=config):
            self.assertFalse(model_gateway.has_consent(self.member_id))
            granted = model_gateway.record_consent(self.member_id, True)
            self.assertTrue(granted["granted"])
            self.assertTrue(model_gateway.has_consent(self.member_id))
            revoked = model_gateway.record_consent(self.member_id, False)
            self.assertFalse(revoked["granted"])
            self.assertFalse(model_gateway.has_consent(self.member_id))

    def test_daily_budget_reservation_and_settlement_are_durable(self):
        config = model_gateway.GatewayConfig(
            enabled=True, provider_approved=True, spend_approved=True,
            provider_id="custom_json", model_id="test-model",
            api_url="https://models.example.test/v1/complete", api_key="test-secret",
            allowed_hosts=("models.example.test",),
            daily_budget_micros=100_000_000, member_daily_budget_micros=20_000_000, max_request_micros=10_000_000,
            input_rate_micros_per_million=5_000_000,
            output_rate_micros_per_million=15_000_000,
            max_input_tokens=1000, max_output_tokens=500, timeout_seconds=10,
        )
        with patch.object(model_gateway, "load_config", return_value=config):
            model_gateway.record_consent(self.member_id, True)
        request_id = uuid.uuid4()
        today, reservation = model_gateway._reserve(
            self.member_id, self.project["project_id"], config, request_id
        )
        self.assertGreater(reservation, 0)
        model_gateway._settle(request_id, today, reservation, "completed", 100, 20, 800, 25)
        with database.connection() as conn:
            usage = conn.execute(
                "SELECT status, input_tokens, output_tokens, cost_micros FROM model_gateway_usage WHERE request_id=%s::uuid",
                (request_id,),
            ).fetchone()
            budget = conn.execute(
                "SELECT reserved_micros, spent_micros FROM model_gateway_daily_budget WHERE budget_date=%s",
                (today,),
            ).fetchone()
        self.assertEqual(usage["status"], "completed")
        self.assertEqual(usage["input_tokens"], 100)
        self.assertEqual(usage["output_tokens"], 20)
        self.assertEqual(usage["cost_micros"], 800)
        self.assertEqual(budget["reserved_micros"], 0)
        self.assertEqual(budget["spent_micros"], 800)
        with database.connection() as conn:
            member_budget = conn.execute(
                "SELECT reserved_micros, spent_micros FROM model_gateway_member_daily_budget WHERE member_id=%s::uuid AND budget_date=%s",
                (self.member_id, today),
            ).fetchone()
        self.assertEqual(member_budget["reserved_micros"], 0)
        self.assertEqual(member_budget["spent_micros"], 800)
        self.assertFalse(model_gateway._settle(request_id, today, reservation, "completed", 100, 20, 800, 25))


    def test_member_daily_budget_is_enforced_separately_from_global_budget(self):
        config = model_gateway.GatewayConfig(
            enabled=True, provider_approved=True, spend_approved=True,
            provider_id="custom_json", model_id="test-model",
            api_url="https://models.example.test/v1/complete", api_key="test-secret",
            allowed_hosts=("models.example.test",),
            daily_budget_micros=100_000_000, member_daily_budget_micros=1000,
            max_request_micros=10_000_000,
            input_rate_micros_per_million=5_000_000,
            output_rate_micros_per_million=15_000_000,
            max_input_tokens=1000, max_output_tokens=500, timeout_seconds=10,
        )
        with patch.object(model_gateway, "load_config", return_value=config):
            model_gateway.record_consent(self.member_id, True)
        with self.assertRaises(model_gateway.BudgetExceeded):
            model_gateway._reserve(
                self.member_id, self.project["project_id"], config, uuid.uuid4()
            )

    def test_budget_reservation_refuses_to_exceed_daily_cap(self):
        config = model_gateway.GatewayConfig(
            enabled=True, provider_approved=True, spend_approved=True,
            provider_id="custom_json", model_id="test-model",
            api_url="https://models.example.test/v1/complete", api_key="test-secret",
            allowed_hosts=("models.example.test",),
            daily_budget_micros=1000, member_daily_budget_micros=500, max_request_micros=20000,
            input_rate_micros_per_million=5_000_000,
            output_rate_micros_per_million=15_000_000,
            max_input_tokens=1000, max_output_tokens=500, timeout_seconds=10,
        )
        with patch.object(model_gateway, "load_config", return_value=config):
            model_gateway.record_consent(self.member_id, True)
        with self.assertRaises(model_gateway.BudgetExceeded):
            model_gateway._reserve(
                self.member_id, self.project["project_id"], config, uuid.uuid4()
            )


    def test_active_consent_remains_revocable_when_gateway_is_disabled(self):
        config = model_gateway.GatewayConfig(
            enabled=True, provider_approved=True, spend_approved=True,
            provider_id="custom_json", model_id="test-model",
            api_url="https://models.example.test/v1/complete", api_key="test-secret",
            allowed_hosts=("models.example.test",),
            daily_budget_micros=100_000_000, member_daily_budget_micros=20_000_000,
            max_request_micros=10_000_000,
            input_rate_micros_per_million=5_000_000,
            output_rate_micros_per_million=15_000_000,
            max_input_tokens=1000, max_output_tokens=500, timeout_seconds=10,
        )
        with patch.object(model_gateway, "load_config", return_value=config):
            model_gateway.record_consent(self.member_id, True)
            self.assertTrue(model_gateway.has_consent(self.member_id))
        disabled = model_gateway.GatewayConfig(**{**config.__dict__, "enabled": False})
        with patch.object(model_gateway, "load_config", return_value=disabled):
            self.assertFalse(model_gateway.has_consent(self.member_id))
            self.assertTrue(model_gateway.has_active_consent(self.member_id))
            model_gateway.record_consent(self.member_id, False)
            self.assertFalse(model_gateway.has_active_consent(self.member_id))


if __name__ == "__main__":
    unittest.main()
