"""Run GreenCo's monthly full-system maintenance and upgrade discovery."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def summarize_test_output(stdout: str, stderr: str) -> dict:
    """Retain every failed test identifier even when verbose output is truncated."""
    combined = (stdout or "") + "\n" + (stderr or "")
    lines = combined.splitlines()
    failures = [
        line.strip()[:500] for line in lines
        if re.match(r"^(FAIL|ERROR):\s", line.strip())
    ]
    ran = next((line.strip() for line in reversed(lines)
                if re.match(r"^Ran \d+ tests? in ", line.strip())), None)
    summary = next((line.strip() for line in reversed(lines)
                    if re.match(r"^(OK|FAILED)\b", line.strip())), None)
    return {"failed_test_cases": failures, "ran_summary": ran, "result_summary": summary}


def build_test_environment(base_env: dict[str, str], *, database_enabled: bool) -> dict[str, str]:
    """Separate pure unit tests from DB integration tests using only disposable CI data."""
    env = dict(base_env)
    # Never let a local test suite inherit managed Matrix/asset-rights credentials.
    for key in list(env):
        if key.startswith(("GREENCO_CLONE_MATRIX_", "GREENCO_CLONE_ASSET_RIGHTS_")):
            env.pop(key, None)
    env.pop("RENDER_SERVICE_NAME", None)
    if not database_enabled:
        for key in (
            "DATABASE_URL", "RENDER_SERVICE_ID", "COMPLAINT_DATA_ENCRYPTION_KEY", "GREENCO_CLONE_DB_ISOLATED",
            "GREENCO_CLONE_DATABASE_NAME", "GREENCO_CLONE_DATABASE_HOST",
            "GREENCO_CLONE_INTERNAL_TEST_OWNER_APPROVED",
        ):
            env.pop(key, None)
    return env


def run(command, *, env=None):
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, env=env)
    summary = summarize_test_output(result.stdout, result.stderr)
    return {"command": command, "returncode": result.returncode,
            "stdout": result.stdout[-12000:], "stderr": result.stderr[-12000:],
            **summary}


def main():
    from greenco_agent_tester import SERVICE_TESTER_PROFILES, create_agent_tester
    from greenco_system_maintenance import (
        build_monthly_maintenance_report, install_tester_overlay,
    )
    from internal_test_system import build_system_assessment

    checks = {}
    checks["compile"] = run([sys.executable, "-m", "compileall", "-q", "."])
    # Keep ordinary unit tests independent of database and Render identity.
    # Run PostgreSQL integration tests separately with only the synthetic Clone
    # identity and this workflow's disposable local PostgreSQL URL. The helper
    # always strips Matrix and customer-rights credentials from both environments.
    unit_test_env = build_test_environment(os.environ, database_enabled=False)
    checks["unit_tests"] = run(
        [sys.executable, "-m", "unittest", "discover", "-v"],
        env=unit_test_env,
    )
    postgres_test_env = build_test_environment(os.environ, database_enabled=True)
    # A fresh throwaway Fernet key is generated for this job only; it is never
    # written to source, artifacts, Render, or the managed Matrix.
    from cryptography.fernet import Fernet
    postgres_test_env["COMPLAINT_DATA_ENCRYPTION_KEY"] = Fernet.generate_key().decode("ascii")
    checks["postgres_integration_tests"] = run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "*_postgres.py", "-v"],
        env=postgres_test_env,
    )
    checks["dependency_consistency"] = run([sys.executable, "-m", "pip", "check"])
    checks["outdated_dependencies"] = run([
        sys.executable, "-m", "pip", "list", "--outdated", "--format=json"
    ])
    checks["dependency_audit"] = run([
        sys.executable, "-m", "pip_audit", "-r", "requirements.txt"
    ]) if Path("requirements.txt").exists() else {
        "returncode": 0, "stdout": "requirements.txt not present", "stderr": ""
    }

    # Exercise the current overlay against every registered service-level AI profile.
    testers = [create_agent_tester(ai_id) for ai_id in SERVICE_TESTER_PROFILES]
    tester_runs = []
    for tester in testers:
        overlay = install_tester_overlay(tester)
        report = tester.run()
        tester_runs.append({
            "ai_id": tester.ai_id,
            "overlay": overlay,
            "test_state": report["state"],
            "passed": report["passed"],
            "failed": report["failed"],
        })
    checks["tester_overlay"] = {
        "returncode": 0 if all(row["test_state"] == "ready"
                               and not row["overlay"].get("upgrade_pending")
                               for row in tester_runs) else 1,
        "tester_count": len(tester_runs),
        "testers": tester_runs,
    }

    assessment = build_system_assessment(ROOT)
    checks["source_inventory"] = {
        "status": assessment["overall_status"],
        "source_module_count": assessment["source_module_count"],
        "unclassified_source_modules": assessment["unclassified_source_modules"],
        "registry_errors": assessment["inventory"]["registry_errors"],
        "coverage_complete": assessment["source_inventory_complete"],
    }

    overlay_report = build_monthly_maintenance_report()
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scope": [
            "all registered Python service modules",
            "all registered service-level AI tester profiles",
            "full unit/regression suite and Python compilation",
            "dependency consistency, freshness and known vulnerabilities",
            "source inventory and unclassified coverage gaps",
            "monthly Dependabot discovery for Python and GitHub Actions",
        ],
        "checks": checks,
        "tester_overlay_report": overlay_report,
        "automatic_actions": [
            "run full compile and regression suite",
            "check every registered service AI tester profile",
            "discover outdated Python dependencies",
            "audit known dependency vulnerabilities",
            "identify source modules without explicit test-domain mapping",
            "publish a maintenance report artifact",
        ],
        "changes_policy": (
            "Source, dependency and workflow upgrades are proposed as reviewed pull requests; "
            "no automatic production deployment, secret changes, network policy changes or paid activation."
        ),
        "success": (
            all(
                item.get("returncode", 0) == 0
                for key, item in checks.items()
                if isinstance(item, dict) and "returncode" in item
            )
            and overlay_report["tester_parity"]
            and checks["source_inventory"]["coverage_complete"]
            and not checks["source_inventory"]["registry_errors"]
        ),
        "production_deploy_authorized": False,
        "paid_services_authorized": False,
    }
    out = ROOT / "maintenance-reports" / "monthly-latest.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "report": str(out.relative_to(ROOT)),
        "success": report["success"],
        "tester_count": len(tester_runs),
        "source_coverage_complete": assessment["source_inventory_complete"],
    }))
    return 0 if report["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
