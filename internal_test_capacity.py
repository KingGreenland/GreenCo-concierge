"""Bounded local health/capacity smoke test for the isolated evolution-test clone."""
from __future__ import annotations

import http.client
import os
import resource
import time

CLONE_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"
MAX_REQUESTS = 5
REQUEST_TIMEOUT_SECONDS = 1.5
MAX_RESPONSE_SECONDS = 1.5
MAX_TOTAL_SECONDS = 8.0


def run_local_capacity_smoke(*, owner_approved: bool,
                             service_id: str | None = None,
                             service_name: str | None = None,
                             port: int | None = None,
                             connection_factory=None,
                             clock=None,
                             usage_provider=None) -> dict:
    """Send at most five sequential GET /_internal/bootstrap-health requests to loopback only."""
    environment_verified = (
        service_id == CLONE_SERVICE_ID
        if service_id else service_name == "greenco-concierge-evolution-test"
    )
    if not owner_approved or not environment_verified:
        return {"status": "blocked", "reason": "owner_and_clone_gates_required",
                "requests_sent": 0, "external_network": False}
    if port is None:
        try:
            port = int(os.environ.get("PORT", "10000"))
        except (TypeError, ValueError):
            port = 0
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        return {"status": "blocked", "reason": "invalid_local_port",
                "requests_sent": 0, "external_network": False}

    connection_factory = connection_factory or http.client.HTTPConnection
    clock = clock or time.perf_counter
    usage_provider = usage_provider or resource.getrusage
    started = clock()
    usage_before = usage_provider(resource.RUSAGE_SELF)
    cpu_before = usage_before.ru_utime + usage_before.ru_stime
    latencies = []
    statuses = []
    attempts = 0
    errors = []

    for _ in range(MAX_REQUESTS):
        if clock() - started >= MAX_TOTAL_SECONDS:
            errors.append("total_time_budget_exceeded")
            break
        connection = None
        try:
            connection = connection_factory("127.0.0.1", port, timeout=REQUEST_TIMEOUT_SECONDS)
            request_started = clock()
            attempts += 1
            connection.request("GET", "/_internal/bootstrap-health", headers={"Connection": "close"})
            response = connection.getresponse()
            response.read(4096)
            elapsed = max(0.0, clock() - request_started)
            latencies.append(round(elapsed, 4))
            statuses.append(int(response.status))
            if response.status != 200:
                errors.append("health_endpoint_non_200")
                break
            if elapsed > MAX_RESPONSE_SECONDS:
                errors.append("health_endpoint_slow")
                break
        except Exception as exc:
            errors.append(type(exc).__name__)
            break
        finally:
            if connection is not None:
                try:
                    connection.close()
                except Exception:
                    pass

    elapsed_total = max(0.0, clock() - started)
    usage_after = usage_provider(resource.RUSAGE_SELF)
    cpu_after = usage_after.ru_utime + usage_after.ru_stime
    passed = (
        len(statuses) == MAX_REQUESTS
        and all(status == 200 for status in statuses)
        and not errors
        and elapsed_total <= MAX_TOTAL_SECONDS
    )
    return {
        "status": "passed" if passed else "failed",
        "reason": "bounded_loopback_health_smoke_completed" if passed else (errors[0] if errors else "incomplete_probe"),
        "target": "127.0.0.1",
        "port": port,
        "path": "/_internal/bootstrap-health",
        "requests_sent": attempts,
        "responses": statuses,
        "latencies_seconds": latencies,
        "total_elapsed_seconds": round(elapsed_total, 4),
        "cpu_seconds": round(max(0.0, cpu_after - cpu_before), 4),
        "peak_rss_kb": int(getattr(usage_after, "ru_maxrss", 0)),
        "external_network": False,
        "loopback_only": True,
        "payload_sent": False,
        "diagnostic_data_writes": False,
        "errors": errors,
    }
