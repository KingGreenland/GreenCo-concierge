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
    if data.get("status") != "ok" or data.get("ready") is not True:
        diagnostic = {
            "status": data.get("status"),
            "ready": data.get("ready"),
            "database_connected": data.get("database_connected"),
            "ai_registry_ready": data.get("ai_registry_ready"),
            "ai_registry_write_ready": data.get("ai_registry_write_ready"),
            "security": data.get("security"),
            "capabilities": data.get("capabilities"),
        }
        raise AssertionError(
            "Clone readiness is degraded; safe diagnostics="
            + json.dumps(diagnostic, sort_keys=True)
        )
    require(data.get("database_connected") is True, "Clone database connectivity is not verified")
    require(data.get("ai_registry_ready") is True, "Clone AI registry is not ready")
    checks.append("api_status_database_and_ai_registry_ready")

    scanner = (data.get("security") or {}).get("artifact_scanner") or {}
    require(scanner.get("reachable") is True, "Artifact malware scanner is not reachable")
    checks.append("artifact_scanner_reachable")

    status, _ = get("/api/admin/inquiries")
    require(status == 401, f"Unauthenticated admin inquiries expected HTTP 401, received {status}")
    checks.append("admin_api_unauthenticated_401")

    status, _ = get("/api/admin/connection-checker")
    require(status == 403, f"Unauthenticated Connection Checker expected HTTP 403, received {status}")
    checks.append("connection_checker_cross_origin_or_missing_origin_403")

    print(json.dumps({
        "target": BASE_URL,
        "tester": "independent_github_actions_runner",
        "mode": "read_only_external_http_smoke",
        "checks_passed": checks,
        "passed": True,
    }, sort_keys=True))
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
