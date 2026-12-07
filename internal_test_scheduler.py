"""Clone-local scheduler for GreenCo's non-privileged internal test suite.

The scheduler runs only when explicitly enabled by the Concierge bootstrap.
It performs offline static, synthetic, and fake-adapter integration checks and persists each outcome to the
shared ledger. It does not run network, database acceptance, or sandbox tests.
"""
from __future__ import annotations

import os
import threading
import time
from pathlib import Path

import internal_test_system

_SCHEDULER_LOCK = threading.Lock()
_STARTED = False
_STOP = threading.Event()


def run_scheduled_suite(repository_root, *, actor_id: str = "greenco-test-scheduler") -> dict:
    """Run the offline suite and require durable ledger evidence for a pass."""
    root = Path(repository_root).resolve()
    result = internal_test_system.run_offline_suite(root)
    try:
        import internal_test_ledger
        failed_tests = [item.get("test_id") for item in result.get("tests", [])
                        if item.get("status") == "failed"]
        result["failure_report"] = {
            "failed_test_ids": failed_tests,
            "automatic_retest": "scheduled_once" if failed_tests else "not_required",
        }
        record = internal_test_ledger.record_test_run(
            actor_id=actor_id,
            status=result["status"],
            summary="GreenCo scheduled offline static, synthetic, and integration-simulation suite",
            code_revision=os.environ.get("RENDER_GIT_COMMIT"),
            environment_id=os.environ.get("RENDER_SERVICE_ID") or "local",
            profile=result["suite"],
            details={
                "summary": result["summary"],
                "failure_report": result["failure_report"],
                "safety": result.get("safety", {}),
            },
        )
        result["ledger_status"] = "persisted"
        result["ledger"] = record
    except Exception as exc:
        result["status"] = "inconclusive"
        result["ledger_status"] = "unavailable"
        result["ledger_error_type"] = type(exc).__name__
    return result


def run_capacity_smoke(*, owner_approved: bool,
                    service_id: str | None = None,
                    service_name: str | None = None,
                    port: int | None = None) -> dict:
    """Run a five-request loopback-only health/capacity smoke test."""
    import internal_test_capacity
    result = internal_test_capacity.run_local_capacity_smoke(
        owner_approved=owner_approved, service_id=service_id,
        service_name=service_name, port=port,
    )
    try:
        import internal_test_ledger
        record = internal_test_ledger.record_test_run(
            actor_id="greenco-admin", status=result["status"],
            summary="GreenCo bounded loopback health/capacity smoke test",
            code_revision=os.environ.get("RENDER_GIT_COMMIT"),
            environment_id=service_id or service_name or "unknown",
            profile="capacity_smoke", details=result,
            initialize_schema=False,
        )
        result["ledger_status"] = "persisted"
        result["ledger"] = record
    except Exception as exc:
        result["status"] = "inconclusive"
        result["ledger_status"] = "unavailable"
        result["ledger_error_type"] = type(exc).__name__
    return result


def run_database_read_only_acceptance(*, owner_approved: bool,
                                    service_id: str | None = None,
                                    service_name: str | None = None) -> dict:
    """Run SELECT-only clone DB checks and log only to an already-existing ledger."""
    import internal_test_database
    result = internal_test_database.run_read_only_acceptance(
        owner_approved=owner_approved, service_id=service_id,
        service_name=service_name,
    )
    try:
        import internal_test_ledger
        record = internal_test_ledger.record_test_run(
            actor_id="greenco-admin", status=result["status"],
            summary="GreenCo clone read-only PostgreSQL acceptance",
            code_revision=os.environ.get("RENDER_GIT_COMMIT"),
            environment_id=service_id or service_name or "unknown",
            profile="database_read_only", details=result,
            initialize_schema=False,
        )
        result["ledger_status"] = "persisted"
        result["ledger"] = record
    except Exception as exc:
        result["status"] = "inconclusive"
        result["ledger_status"] = "unavailable"
        result["ledger_error_type"] = type(exc).__name__
    return result


def run_network_probe(host: str, port: int, *, owner_approved: bool,
                     service_id: str | None = None,
                     service_name: str | None = None) -> dict:
    """Run one explicitly allowlisted private TCP probe and persist its evidence."""
    import internal_test_network
    targets = [item.strip() for item in os.environ.get("GREENCO_INTERNAL_TEST_TARGETS", "").split(",") if item.strip()]
    ports = []
    for item in os.environ.get("GREENCO_INTERNAL_TEST_PORTS", "").split(","):
        try:
            value = int(item.strip())
        except (TypeError, ValueError):
            continue
        if 1 <= value <= 65535:
            ports.append(value)
    environment_verified = (
        service_id == internal_test_network.CLONE_SERVICE_ID
        if service_id else service_name == "greenco-concierge-evolution-test"
    )
    result = internal_test_network.probe_explicit_target(
        host, port, owner_approved=owner_approved,
        environment_verified=environment_verified,
        allowed_targets=targets, allowed_ports=ports,
        timeout=1.5,
    )
    try:
        import internal_test_ledger
        record = internal_test_ledger.record_test_run(
            actor_id="greenco-admin", status=result["status"],
            summary="GreenCo explicit-target private network diagnostic",
            code_revision=os.environ.get("RENDER_GIT_COMMIT"),
            environment_id=service_id or service_name or "unknown",
            profile="network_probe", details=result,
            initialize_schema=False,
        )
        result["ledger_status"] = "persisted"
        result["ledger"] = record
    except Exception as exc:
        result["status"] = "inconclusive"
        result["ledger_status"] = "unavailable"
        result["ledger_error_type"] = type(exc).__name__
    return result


def run_with_single_retest(repository_root) -> dict:
    """Record a first run and, only on a verified failure, one bounded retest."""
    first = run_scheduled_suite(repository_root)
    attempts = [first]
    if first.get("status") == "failed" and first.get("ledger_status") == "persisted":
        second = run_scheduled_suite(
            repository_root, actor_id="greenco-test-retest",
        )
        attempts.append(second)
    return {
        "status": attempts[-1].get("status", "inconclusive"),
        "attempt_count": len(attempts),
        "attempts": attempts,
        "initial_failure_preserved": bool(first.get("status") == "failed"),
    }


def _scheduler_loop(repository_root: str, interval_seconds: int, initial_delay_seconds: int):
    if _STOP.wait(initial_delay_seconds):
        return
    while not _STOP.is_set():
        try:
            report = run_with_single_retest(repository_root)
            final_attempt = report["attempts"][-1]
            print(
                "GreenCo internal test scheduler: status=%s attempts=%s ledger=%s tests=%s"
                % (
                    report.get("status", "inconclusive"),
                    report.get("attempt_count", 1),
                    final_attempt.get("ledger_status", "unknown"),
                    (final_attempt.get("summary") or {}).get("tests_run", 0),
                ),
                flush=True,
            )
        except Exception as exc:
            print("GreenCo internal test scheduler failed: " + type(exc).__name__, flush=True)
        if _STOP.wait(interval_seconds):
            return


def start_background_scheduler(repository_root, *, interval_seconds: int = 21600,
                               initial_delay_seconds: int = 30) -> dict:
    """Start at most one bounded scheduler thread in the current process."""
    global _STARTED
    if isinstance(interval_seconds, bool) or not isinstance(interval_seconds, int):
        raise ValueError("interval_seconds must be an integer")
    if not 300 <= interval_seconds <= 86400:
        raise ValueError("interval_seconds must be between 300 and 86400")
    if isinstance(initial_delay_seconds, bool) or not isinstance(initial_delay_seconds, int):
        raise ValueError("initial_delay_seconds must be an integer")
    if not 0 <= initial_delay_seconds <= 3600:
        raise ValueError("initial_delay_seconds must be between 0 and 3600")
    root = str(Path(repository_root).resolve())
    with _SCHEDULER_LOCK:
        if _STARTED:
            return {"started": False, "status": "already_running",
                    "interval_seconds": interval_seconds}
        _STARTED = True
        thread = threading.Thread(
            target=_scheduler_loop,
            args=(root, interval_seconds, initial_delay_seconds),
            name="greenco-internal-test-scheduler",
            daemon=True,
        )
        thread.start()
    return {
        "started": True,
        "status": "scheduled",
        "interval_seconds": interval_seconds,
        "initial_delay_seconds": initial_delay_seconds,
        "profiles": ["static", "synthetic", "integration_simulation"],
        "network_accessed": False,
        "database_queries_performed": False,
        "matrix_changed": False,
    }


def stop_background_scheduler() -> bool:
    """Signal the process-local scheduler to stop; does not affect other services."""
    _STOP.set()
    return True
