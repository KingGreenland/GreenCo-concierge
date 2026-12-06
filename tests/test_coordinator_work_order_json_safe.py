import json
from datetime import datetime, timezone

import pytest

import coordinator_work_orders


def test_adapter_result_normalizes_database_timestamps_before_completion():
    result = coordinator_work_orders._json_safe_object(
        {
            "verified": True,
            "created_at": datetime(2026, 12, 6, 2, 49, tzinfo=timezone.utc),
            "nested": {"sampled_at": datetime(2026, 12, 6, 2, 50, tzinfo=timezone.utc)},
        },
        "adapter result",
    )

    json.dumps(result)
    assert result["verified"] is True
    assert isinstance(result["created_at"], str)
    assert isinstance(result["nested"]["sampled_at"], str)


def test_adapter_result_rejects_non_object_and_oversized_values():
    with pytest.raises(coordinator_work_orders.WorkOrderError):
        coordinator_work_orders._json_safe_object([], "adapter result")

    with pytest.raises(coordinator_work_orders.WorkOrderError):
        coordinator_work_orders._json_safe_object(
            {"verified": True, "payload": "x" * (coordinator_work_orders.MAX_PAYLOAD_BYTES + 1)},
            "adapter result",
        )
