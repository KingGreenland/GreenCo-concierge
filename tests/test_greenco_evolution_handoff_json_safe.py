import json
from datetime import datetime, timezone

import greenco_evolution_handoff


def test_handoff_packet_normalizes_database_timestamps_for_json_work_orders():
    sampled_at = datetime(2026, 12, 6, 2, 49, tzinfo=timezone.utc)
    packet = greenco_evolution_handoff.build_handoff_packet(
        cycle_id="cycle-json-safe",
        summary={"system_performance": {"sampled_at": sampled_at}},
        observations=[
            ("medium", "monitoring", "Timestamp observed", "Database timestamp in evidence.",
             {"first_seen_at": sampled_at})
        ],
    )

    # This is the same strict serialization requirement enforced by the work-order queue.
    encoded = json.dumps(packet, sort_keys=True, separators=(",", ":"))
    assert "2026-12-06" in encoded
    assert isinstance(packet["summary"]["system_performance"]["sampled_at"], str)
    assert isinstance(packet["observations"][0]["evidence"]["first_seen_at"], str)
    assert packet["authority_granted"] is False
    assert packet["permission_changes_allowed"] is False
    assert packet["execution_performed"] is False


def test_concierge_context_keeps_normalized_advisory_data_non_authorizing():
    packet = greenco_evolution_handoff.build_handoff_packet(
        cycle_id="cycle-context",
        summary={"queue": {"observed_at": datetime(2026, 12, 6, tzinfo=timezone.utc)}},
        observations=[],
    )

    context = greenco_evolution_handoff.concierge_context(packet)
    json.dumps(context)
    assert context["authority_granted"] is False
    assert context["actions"] == []
    assert isinstance(context["summary"]["queue"]["observed_at"], str)
