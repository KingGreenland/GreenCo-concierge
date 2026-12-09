"""Independent, read-only external smoke checks for the isolated Render Clone."""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

BASE_URL = os.environ.get(
    "GREENCO_CLONE_BASE_URL",
    "https://greenco-concierge-evolution-test.onrender.com",
).rstrip("/")


def get(path: str) -> tuple[int, bytes]:
    request = urllib.request.Request(
        BASE_URL + path,
        headers={"User-Agent": "GreenCo-Clone-External-Tester/1.0", "Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=35) as response:
            return response.status, response.read(1_000_000)
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(100_000)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    checks = []

    status, body = get("/")
    require(status == 200, f"Clone homepage expected HTTP 200, received {status}")
    checks.append("homepage_http_200")

    status, body = get("/api/status")
    try:
        data = json.loads(body)
    except Exception:
        data = {"body_preview": body[:500].decode("utf-8", errors="replace")}
    if status != 200:
        diagnostic = {
            "status": data.get("status"),
            "ready": data.get("ready"),
            "database_connected": data.get("database_connected"),
            "ai_registry_ready": data.get("ai_registry_ready"),
            "service": data.get("service"),
            "version": data.get("version"),
            "security": data.get("security"),
        }
        raise AssertionError(
            f"read-only status endpoint expected HTTP 200, received {status}; "
            f"safe readiness diagnostics={json.dumps(diagnostic, sort_keys=True)}"
        )
    capabilities = data.get("capabilities") or {}
    require(data.get("ready") is True, "Clone local application readiness flag is not true")
    require(capabilities.get("local_conversation_engine") is True,
            "Clone local conversation engine is not available")
    # Clone database ping is intentionally suppressed until the isolated DB
    # identity gate is attested; do not misclassify that safety control as downtime.
    checks.append("api_status_local_clone_ready")
    checks.append("local_conversation_engine_available")

    scanner = (data.get("security") or {}).get("artifact_scanner") or {}
    gate_ready = scanner.get("configured") is True and scanner.get("reachable") is True
    if gate_ready:
        checks.append("connection_checker_malware_scanner_ready")
    else:
        gate_blockers = ["ClamAV scanner must be configured and reachable before gate activation"]

    status, _ = get("/api/admin/inquiries")
    require(status == 401, f"Unauthenticated admin inquiries expected HTTP 401, received {status}")
    checks.append("admin_api_unauthenticated_401")

    checker_route_status, _ = get("/api/admin/connection-checker")
    require(checker_route_status in (401, 403, 404),
            f"Unauthenticated Connection Checker must not be public; received HTTP {checker_route_status}")
    if checker_route_status == 404:
        gate_blockers.append("Connection Checker endpoint is not present on the currently deployed Clone revision")
    else:
        checks.append("connection_checker_unauthenticated_access_blocked")

    report = {
        "target": BASE_URL,
        "tester": "independent_github_actions_runner",
        "mode": "read_only_external_http_smoke",
        "core_external_checks_passed": checks,
        "clone_status_label": data.get("status"),
        "clone_ready": data.get("ready"),
        "database_connected": data.get("database_connected"),
        "database_ping_policy": "suppressed_for_clone_until_database_isolation_is_attested",
        "connection_checker_route_status": checker_route_status,
        "gate_prerequisites_passed": gate_ready and checker_route_status in (401, 403),
        "gate_blockers": (gate_blockers if not gate_ready else []) + (
            ["Connection Checker route is not deployed"] if checker_route_status == 404 else []
        ),
    }
    print(json.dumps(report, sort_keys=True))
    if not gate_ready or checker_route_status == 404:
        raise AssertionError("External Clone liveness checks passed, but Connection Checker gate prerequisites are not ready")

    return 0
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(json.dumps({
            "target": BASE_URL,
            "tester": "independent_github_actions_runner",
            "passed": False,
            "error_type": type(exc).__name__,
            "error": str(exc),
        }, sort_keys=True), file=sys.stderr)
        raise
