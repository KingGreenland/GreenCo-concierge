"""In-process, privacy-preserving HTTP latency counters for the Evolver monitor."""
from __future__ import annotations

import threading
from collections import deque
from math import ceil

_LOCK = threading.Lock()
_SAMPLES = deque(maxlen=1000)


def record_request(duration_ms: float, status_code: int = 0) -> None:
    try:
        duration = max(0.0, min(float(duration_ms), 300000.0))
        status = int(status_code)
    except (TypeError, ValueError, OverflowError):
        return
    with _LOCK:
        _SAMPLES.append((duration, status))


def snapshot(minimum_samples: int = 5) -> dict:
    with _LOCK:
        rows = list(_SAMPLES)
    if not rows:
        return {"request_count": 0, "p50_ms": None, "p95_ms": None, "error_rate": None}
    durations = sorted(item[0] for item in rows)
    p50 = durations[max(0, ceil(len(durations) * 0.50) - 1)]
    p95 = durations[max(0, ceil(len(durations) * 0.95) - 1)]
    errors = sum(1 for _, status in rows if status >= 500)
    return {
        "request_count": len(rows),
        "p50_ms": round(p50, 2) if len(rows) >= minimum_samples else None,
        "p95_ms": round(p95, 2) if len(rows) >= minimum_samples else None,
        "error_rate": round(errors / len(rows), 4),
    }


def reset_for_tests() -> None:
    with _LOCK:
        _SAMPLES.clear()
