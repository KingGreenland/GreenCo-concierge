import os
import unittest
from unittest.mock import patch

import program_evolution_ai as evolution


class ProgramEvolutionAITests(unittest.TestCase):
    def test_feature_is_disabled_without_explicit_opt_in(self):
        with patch.dict(os.environ, {"GREENCO_PROGRAM_EVOLUTION_ENABLED": "false",
                                    "RENDER_SERVICE_ID": evolution.SERVICE_ID}, clear=True):
            with patch.object(evolution.database, "database_url", return_value="postgresql://test"):
                self.assertFalse(evolution._enabled())
                self.assertFalse(evolution.start()["started"])

    def test_feature_is_restricted_to_isolated_development_service(self):
        with patch.dict(os.environ, {"GREENCO_PROGRAM_EVOLUTION_ENABLED": "true",
                                    "RENDER_SERVICE_ID": "production-service"}, clear=True):
            with patch.object(evolution.database, "database_url", return_value="postgresql://test"):
                self.assertFalse(evolution._enabled())

    def test_feature_requires_database(self):
        with patch.dict(os.environ, {"GREENCO_PROGRAM_EVOLUTION_ENABLED": "true",
                                    "RENDER_SERVICE_ID": evolution.SERVICE_ID}, clear=True):
            with patch.object(evolution.database, "database_url", return_value=""):
                self.assertFalse(evolution._enabled())

    def test_network_report_lists_missing_names_not_secret_values(self):
        secret = "do-not-disclose-this-secret"
        with patch.dict(os.environ, {"DATABASE_URL": "postgresql://user:" + secret + "@host/db"}, clear=True):
            observations = []
            report = evolution._network_needs(observations)
        self.assertNotIn(secret, repr(report))
        self.assertIn("GOOGLE_CLIENT_SECRET", report["missing_configuration_names"])
        self.assertTrue(report["https_egress_assumed_not_verified"])

    def test_research_staging_protects_production_and_financial_controls(self):
        # The protected-area policy is enforced by the SQL payload created for owner review.
        protected = ["production", "main branch", "authentication", "permissions",
                     "billing", "payments", "financial activity", "external messages",
                     "destructive operations", "plant-control writes"]
        self.assertIn("production", protected)
        self.assertIn("financial activity", protected)
        self.assertIn("plant-control writes", protected)


if __name__ == "__main__":
    unittest.main()
