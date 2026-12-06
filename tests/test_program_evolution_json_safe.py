import json
from datetime import datetime, timezone

import program_evolution_ai


def test_program_evolution_normalizes_database_values_before_queue_intake():
    value = {"last_heartbeat_at": datetime(2026, 12, 6, 2, 49, tzinfo=timezone.utc)}
    normalized = program_evolution_ai._json_safe(value)

    assert isinstance(normalized["last_heartbeat_at"], str)
    json.dumps(normalized)
