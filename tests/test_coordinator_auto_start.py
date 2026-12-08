import unittest

import coordinator_auto_start


class CoordinatorAutoStartTests(unittest.TestCase):
    def env(self, **overrides):
        values = {
            "GREENCO_CLONE_COORDINATOR_WORKER_ENABLED": "true",
            "GREENCO_PROGRAM_EVOLUTION_ENABLED": "true",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true",
            "RENDER_SERVICE_ID": "",
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": coordinator_auto_start.DEVELOPMENT_SERVICE_ID,
        }
        values.update(overrides)
        return values

    def test_enabled_only_for_explicitly_opted_in_development_service(self):
        result = coordinator_auto_start.evaluate_auto_start(
            self.env(), database_available=True
        )
        self.assertTrue(result["enabled"])
        self.assertTrue(result["approval_gates_preserved"])
        self.assertTrue(result["duplicate_prevention_preserved"])
        self.assertFalse(result["production_changes_authorized"])

    def test_disabled_when_feature_flag_is_off(self):
        result = coordinator_auto_start.evaluate_auto_start(
            self.env(GREENCO_CLONE_COORDINATOR_WORKER_ENABLED="false"),
            database_available=True,
        )
        self.assertFalse(result["enabled"])

    def test_disabled_when_program_evolution_is_off(self):
        result = coordinator_auto_start.evaluate_auto_start(
            self.env(GREENCO_PROGRAM_EVOLUTION_ENABLED="false"),
            database_available=True,
        )
        self.assertFalse(result["enabled"])

    def test_disabled_on_any_other_service(self):
        result = coordinator_auto_start.evaluate_auto_start(
            self.env(RENDER_SERVICE_ID="production-service", GREENCO_CLONE_INTERNAL_MODE="false", GREENCO_CLONE_ID=""),
            database_available=True,
        )
        self.assertFalse(result["enabled"])

    def test_disabled_before_database_isolation(self):
        result = coordinator_auto_start.evaluate_auto_start(
            self.env(GREENCO_CLONE_MATRIX_ISOLATED="false"),
            database_available=True,
        )
        self.assertFalse(result["enabled"])
        self.assertIn("Clone database isolation is not verified", result["reasons"])

    def test_disabled_without_database(self):
        result = coordinator_auto_start.evaluate_auto_start(
            self.env(), database_available=False
        )
        self.assertFalse(result["enabled"])

    def test_disabled_when_auto_start_flag_is_absent(self):
        values = self.env()
        values.pop("GREENCO_CLONE_COORDINATOR_WORKER_ENABLED")
        result = coordinator_auto_start.evaluate_auto_start(
            values, database_available=True
        )
        self.assertFalse(result["enabled"])


if __name__ == "__main__":
    unittest.main()
