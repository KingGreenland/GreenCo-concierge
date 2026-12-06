import json
import unittest
from datetime import datetime, timezone

import program_evolution_ai


class ProgramEvolutionJsonSafetyTests(unittest.TestCase):
    def test_program_evolution_normalizes_database_values_before_queue_intake(self):
        value = {"last_heartbeat_at": datetime(2026, 12, 6, 2, 49, tzinfo=timezone.utc)}
        normalized = program_evolution_ai._json_safe(value)

        self.assertIsInstance(normalized["last_heartbeat_at"], str)
        json.dumps(normalized)


if __name__ == "__main__":
    unittest.main()
