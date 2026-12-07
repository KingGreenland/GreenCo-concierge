"""Run GreenCo's monthly system-wide regression and maintenance discovery."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(command):
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    return {"command": command, "returncode": result.returncode,
            "stdout": result.stdout[-12000:], "stderr": result.stderr[-12000:]}


def main():
    checks = {}
    checks["compile"] = run([sys.executable, "-m", "compileall", "-q", "."])
    checks["unit_tests"] = run([sys.executable, "-m", "unittest", "discover", "-v"])
    # Dependency discovery is read-only. Dependabot creates reviewed update PRs.
    checks["outdated_dependencies"] = run([
        sys.executable, "-m", "pip", "list", "--outdated", "--format=json"
    ])
    checks["dependency_audit"] = run([
        sys.executable, "-m", "pip", "audit", "-r", "requirements.txt"
    ]) if Path("requirements.txt").exists() else {
        "returncode": 0, "stdout": "requirements.txt not present", "stderr": ""
    }
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scope": ["all Python modules", "unit/regression tests", "dependency freshness",
                  "known dependency vulnerabilities", "GitHub Actions monthly update PRs"],
        "checks": checks,
        "automatic_actions": [
            "run full compile and regression suite",
            "discover outdated dependencies",
            "audit known dependency vulnerabilities",
            "publish a maintenance report artifact"
        ],
        "changes_policy": "Dependency and workflow updates are proposed as pull requests; no automatic production deployment or paid activation.",
        "success": all(item.get("returncode", 1) == 0 for item in checks.values())
    }
    out = ROOT / "maintenance-reports" / "monthly-latest.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"report": str(out.relative_to(ROOT)), "success": report["success"]}))
    return 0 if report["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
