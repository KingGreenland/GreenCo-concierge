"""Independent site-level acceptance tester for the isolated GreenCo Clone.

This tester coordinates static and synthetic checks across the Clone runtime.
It never executes user-created programs, accesses external networks, writes to
the database, mutates the repository, starts a sandbox, or deploys.
"""
from __future__ import annotations

import threading
import time
import uuid
from collections import deque
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any, Callable, Mapping

READY = "ready"
BUSY = "busy"
DEGRADED = "degraded"
OFFLINE = "offline"


class SiteAcceptanceTesterError(ValueError):
    pass


class SiteAcceptanceTester:
    def __init__(self, tester_id: str = "greenco-clone-site-acceptance", history_limit: int = 50):
        if not isinstance(tester_id, str) or not tester_id.strip():
            raise SiteAcceptanceTesterError("tester_id is required")
        if isinstance(history_limit, bool) or not isinstance(history_limit, int) or history_limit < 1:
            raise SiteAcceptanceTesterError("history_limit must be a positive integer")
        self.tester_id = tester_id.strip()
        self._checks: dict[str, Callable[[Mapping[str, Any]], Any]] = {}
        self._history = deque(maxlen=history_limit)
        self._run_lock = threading.Lock()
        self._state_lock = threading.Lock()
        self._state = READY
        self._last_run = None

    @property
    def state(self) -> str:
        with self._state_lock:
            return self._state

    def register_check(self, name: str, check: Callable[[Mapping[str, Any]], Any]) -> None:
        if not isinstance(name, str) or not name.strip() or len(name) > 120:
            raise SiteAcceptanceTesterError("A bounded check name is required.")
        if not callable(check):
            raise SiteAcceptanceTesterError("check must be callable.")
        name = name.strip()
        with self._state_lock:
            if self._state == BUSY:
                raise SiteAcceptanceTesterError("Cannot change checks while the site tester is busy.")
            if name in self._checks:
                raise SiteAcceptanceTesterError("Duplicate site acceptance check.")
            self._checks[name] = check

    def set_offline(self, reason: str = "maintenance") -> None:
        with self._state_lock:
            if self._state == BUSY:
                raise SiteAcceptanceTesterError("Cannot change state while the site tester is busy.")
            self._state = OFFLINE
            self._last_run = {"state": OFFLINE, "reason": str(reason)[:120]}

    def run(self, context: Mapping[str, Any]) -> dict:
        if not isinstance(context, Mapping):
            raise SiteAcceptanceTesterError("Site acceptance context must be a mapping.")
        if not self._run_lock.acquire(blocking=False):
            return {
                "tester_id": self.tester_id, "state": BUSY, "accepted": False,
                "error": "site_acceptance_already_running",
            }
        try:
            with self._state_lock:
                if self._state == OFFLINE:
                    return {
                        "tester_id": self.tester_id, "state": OFFLINE, "accepted": False,
                        "error": "site_acceptance_tester_offline",
                    }
                self._state = BUSY
            run_id = str(uuid.uuid4())
            started_at = datetime.now(timezone.utc).isoformat()
            results = []
            for name, check in tuple(self._checks.items()):
                check_started = time.monotonic()
                print("GREENCO_SITE_ACCEPTANCE_CHECK: start " + name, flush=True)
                try:
                    outcome = check(context)
                    if isinstance(outcome, Mapping):
                        passed = outcome.get("passed") is True
                        detail = str(outcome.get("detail", "check completed"))[:300]
                        evidence = outcome.get("evidence")
                    else:
                        passed = outcome is True
                        detail = "check passed" if passed else "check did not pass"
                        evidence = None
                    status = "passed" if passed else "failed"
                    results.append({
                        "check_id": name,
                        "status": status,
                        "detail": detail,
                        "evidence": deepcopy(evidence),
                    })
                    print(
                        "GREENCO_SITE_ACCEPTANCE_CHECK: finish " + name
                        + " status=" + status
                        + " elapsed_ms=" + str(round((time.monotonic() - check_started) * 1000, 1)),
                        flush=True,
                    )
                except Exception as exc:
                    results.append({
                        "check_id": name,
                        "status": "error",
                        "detail": type(exc).__name__,
                        "evidence": None,
                    })
                    print(
                        "GREENCO_SITE_ACCEPTANCE_CHECK: finish " + name
                        + " status=error error=" + type(exc).__name__
                        + " elapsed_ms=" + str(round((time.monotonic() - check_started) * 1000, 1)),
                        flush=True,
                    )
            failed = sum(row["status"] != "passed" for row in results)
            accepted = bool(results) and failed == 0
            state = READY if accepted else DEGRADED
            report = {
                "schema_version": "greenco.site-acceptance-result.v1",
                "tester_id": self.tester_id,
                "run_id": run_id,
                "state": state,
                "accepted": accepted,
                "started_at": started_at,
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "summary": {
                    "checks_run": len(results),
                    "passed": len(results) - failed,
                    "failed": failed,
                },
                "results": results,
                "safety": {
                    "network_accessed": False,
                    "database_accessed": False,
                    "repository_mutated": False,
                    "project_code_executed": False,
                    "sandbox_started": False,
                    "deployment_performed": False,
                    "master_fallback_used": False,
                },
            }
            with self._state_lock:
                self._state = state
                self._last_run = deepcopy(report)
                self._history.append(deepcopy(report))
            return report
        finally:
            self._run_lock.release()

    def status(self) -> dict:
        with self._state_lock:
            last_run = deepcopy(self._last_run)
            return {
                "tester_id": self.tester_id,
                "state": self._state,
                "check_count": len(self._checks),
                "history_count": len(self._history),
                "last_run": last_run,
                "site_level": True,
                "service_level_tester": False,
            }

    def history(self) -> list[dict]:
        with self._state_lock:
            return deepcopy(list(self._history))


def create_site_acceptance_tester() -> SiteAcceptanceTester:
    return SiteAcceptanceTester()
