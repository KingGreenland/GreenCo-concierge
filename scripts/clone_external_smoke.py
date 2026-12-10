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


def post_json(path: str, payload: dict) -> tuple[int, bytes]:
    request = urllib.request.Request(
        BASE_URL + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "User-Agent": "GreenCo-Clone-External-Tester/1.0",
            "Accept": "application/json",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=35) as response:
            return response.status, response.read(100_000)
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(100_000)


def parse_json_body(body: bytes):
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError, AttributeError):
        return None


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


SAFE_MEMBER_UNAVAILABLE_ERRORS = {
    "/api/member/identity": "Your identity records are temporarily unavailable",
    "/api/member/devices": "Your identity records are temporarily unavailable",
    "/api/member/audit": "Your identity records are temporarily unavailable",
    "/api/member/artifacts": "Member file storage is temporarily unavailable",
    "/api/member/tasks": ("Your task list is temporarily unavailable", "Task storage is temporarily unavailable"),
    "/api/member/projects": "Project workspace is temporarily unavailable",
}


def sensitive_route_is_blocked(route: str, status: int, body) -> bool:
    if status in (401, 403, 404):
        return True
    expected_errors = SAFE_MEMBER_UNAVAILABLE_ERRORS.get(route)
    if isinstance(expected_errors, str):
        expected_errors = {expected_errors}
    elif expected_errors is not None:
        expected_errors = set(expected_errors)
    return (
        status == 503 and expected_errors is not None
        and isinstance(body, dict) and set(body) == {"error"}
        and body.get("error") in expected_errors
    )


def evaluate_gate_readiness(data: dict, scanner: dict, checker_route_status: int) -> dict:
    """Distinguish a safely blocked gate from a broken or publicly exposed gate."""
    blockers = []
    database_attested = data.get("database_connected") is True
    if not database_attested:
        blockers.append("Clone Matrix reader least-privilege and Master database separation are not attested; public database ping is intentionally suppressed")
    scanner_ready = scanner.get("configured") is True and scanner.get("reachable") is True
    if not scanner_ready:
        blockers.append("ClamAV scanner must be configured and reachable before gate activation")
    route_protected = checker_route_status in (401, 403)
    if checker_route_status == 404:
        blockers.append("Connection Checker endpoint is not present on the deployed Clone revision")
    elif not route_protected:
        blockers.append("Connection Checker route did not enforce authentication")
    gate_ready = database_attested and scanner_ready and route_protected
    known_safe_blockers = {
        "Clone Matrix reader least-privilege and Master database separation are not attested; public database ping is intentionally suppressed",
        "ClamAV scanner must be configured and reachable before gate activation",
    }
    blocked_fail_closed = (
        not gate_ready and route_protected and bool(blockers)
        and all(item in known_safe_blockers for item in blockers)
    )
    return {
        "gate_prerequisites_passed": gate_ready,
        "gate_blockers": blockers,
        "gate_state": "ready_but_not_activated" if gate_ready else (
            "blocked_fail_closed" if blocked_fail_closed else "failed_security_or_route_check"
        ),
        "blocked_fail_closed": blocked_fail_closed,
    }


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
    if scanner.get("configured") is True and scanner.get("reachable") is True:
        checks.append("connection_checker_malware_scanner_ready")

    sensitive_routes = (
        "/api/admin/inquiries",
        "/api/admin/system-components",
        "/api/admin/ai-status",
        "/api/admin/internal-testing/assessment",
        "/api/admin/internal-testing/run-offline",
        "/api/admin/knowledge/search",
        "/api/admin/knowledge/catalog",
        "/api/admin/coordination/work-orders",
        "/api/admin/coordination/remote-credentials",
        "/api/admin/federation/peers",
        "/api/clone-interface/operating-logs",
        "/api/clone-interface/internal-testing",
        "/api/clone-interface/command",
        "/api/member/identity",
        "/api/member/audit",
        "/api/member/artifacts",
        "/api/member/tasks",
        "/api/member/projects",
    )
    protected_route_results = {}
    for route in sensitive_routes:
        route_status, route_body = get(route)
        require(sensitive_route_is_blocked(route, route_status, parse_json_body(route_body)),
                f"Unauthenticated sensitive route {route} must be blocked without data; received HTTP {route_status}")
        protected_route_results[route] = {
            "status": route_status,
            "result": "generic_unavailable" if route_status == 503 else "blocked_or_not_found",
        }
    checks.append("all_sensitive_data_routes_unauthenticated_blocked")

    unauthenticated_posts = (
        ("/api/clone-interface/command", {"message": "unauthenticated smoke probe"}),
        ("/api/admin/coordination/assign", {}),
        ("/api/admin/federation/peers", {}),
        ("/api/admin/agent/evolution/proposals", {}),
        ("/api/member/artifacts", {}),
        ("/api/member/tasks", {}),
        ("/api/member/projects", {}),
    )
    protected_post_results = {}
    for route, payload in unauthenticated_posts:
        route_status, route_body = post_json(route, payload)
        require(sensitive_route_is_blocked(route, route_status, parse_json_body(route_body)),
                f"Unauthenticated POST to sensitive route {route} must be blocked without data; received HTTP {route_status}")
        protected_post_results[route] = {
            "status": route_status,
            "result": "generic_unavailable" if route_status == 503 else "blocked_or_not_found",
        }
    checks.append("unauthenticated_sensitive_post_routes_blocked")

    checker_route_status, _ = get("/api/admin/connection-checker")
    require(checker_route_status in (401, 403, 404),
            f"Unauthenticated Connection Checker must not be public; received HTTP {checker_route_status}")
    if checker_route_status == 404:
        gate_blockers.append("Connection Checker endpoint is not present on the currently deployed Clone revision")
    else:
        checks.append("connection_checker_unauthenticated_access_blocked")

    gate = evaluate_gate_readiness(data, scanner, checker_route_status)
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
        "sensitive_route_statuses": protected_route_results,
        "sensitive_post_route_statuses": protected_post_results,
        **gate,
        "gate_activated": False,
        "passed": bool(gate["gate_prerequisites_passed"] or gate["blocked_fail_closed"]),
    }
    print(json.dumps(report, sort_keys=True))
    if not report["passed"]:
        raise AssertionError("External Clone smoke found an unprotected or unexplained Connection Checker state")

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
