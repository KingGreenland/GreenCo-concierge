"""GreenCo governed evolution framework.

This is an orchestration and evidence layer, not an autonomous code modifier.
Adapters may observe and test isolated candidates. This module never edits source,
changes permissions, spends money, accesses production, or deploys.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from typing import Any, Callable, Iterable

VERSION = "1.0.0"
SYSTEM_ID = re.compile(r"^[a-z][a-z0-9_-]{1,63}$")
STATUSES = {"passed", "failed", "blocked", "not_run"}
REQUIRED_GATES = ("observe", "compare", "test", "security", "rollback")
FORBIDDEN_AUTOMATION = ("deploy", "production_write", "permission_change", "spend", "external_data_export")


class EvolutionError(ValueError):
    """Invalid evolution input or unsafe operation."""


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: str
    summary: str
    evidence: tuple[str, ...] = ()

    def __post_init__(self):
        if not self.name or len(self.name) > 100:
            raise EvolutionError("Check name must contain 1 to 100 characters.")
        if self.status not in STATUSES:
            raise EvolutionError("Unsupported check status.")
        if not isinstance(self.summary, str) or not self.summary.strip() or len(self.summary) > 1000:
            raise EvolutionError("Check summary must contain 1 to 1000 characters.")
        if not isinstance(self.evidence, tuple) or len(self.evidence) > 20:
            raise EvolutionError("Evidence must be a tuple of at most 20 references.")
        for item in self.evidence:
            if not isinstance(item, str) or not item.strip() or len(item) > 500:
                raise EvolutionError("Evidence references must be non-empty text up to 500 characters.")


@dataclass(frozen=True)
class EvolutionRun:
    system_id: str
    candidate_version: str
    baseline_version: str
    checks: tuple[CheckResult, ...]
    started_at: str
    completed_at: str
    human_approval_required: bool
    production_deployment_authorized: bool = False

    def readiness(self) -> dict[str, Any]:
        by_name = {item.name: item for item in self.checks}
        missing = [name for name in REQUIRED_GATES if name not in by_name]
        failed = [name for name, item in by_name.items() if item.status != "passed"]
        ready = not missing and not failed
        return {
            "ready_for_restricted_evolution": ready,
            "ready_for_production": False,
            "missing_gates": missing,
            "non_passing_gates": failed,
            "human_approval_required": True,
            "production_deployment_authorized": False,
        }

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["checks"] = [asdict(item) for item in self.checks]
        result["readiness"] = self.readiness()
        result["framework_version"] = VERSION
        return result


def build_run(system_id: str, candidate_version: str, baseline_version: str,
              checks: Iterable[CheckResult], *, started_at: datetime | None = None,
              completed_at: datetime | None = None) -> EvolutionRun:
    if not isinstance(system_id, str) or not SYSTEM_ID.fullmatch(system_id):
        raise EvolutionError("system_id must be a lowercase identifier.")
    for value, field in ((candidate_version, "candidate_version"), (baseline_version, "baseline_version")):
        if not isinstance(value, str) or not value.strip() or len(value) > 100:
            raise EvolutionError(field + " is required and must be at most 100 characters.")
    items = tuple(checks)
    if len({item.name for item in items}) != len(items):
        raise EvolutionError("Check names must be unique.")
    if any(not isinstance(item, CheckResult) for item in items):
        raise EvolutionError("Every check must be a CheckResult.")
    start = started_at or datetime.now(timezone.utc)
    end = completed_at or datetime.now(timezone.utc)
    if end < start:
        raise EvolutionError("completed_at cannot precede started_at.")
    return EvolutionRun(system_id, candidate_version, baseline_version, items,
                        start.astimezone(timezone.utc).isoformat(),
                        end.astimezone(timezone.utc).isoformat(), True, False)


def execute_adapter(system_id: str, candidate_version: str, baseline_version: str,
                    adapter: Callable[[], Iterable[CheckResult]]) -> EvolutionRun:
    """Run a registered isolated adapter and fail closed on exceptions."""
    start = datetime.now(timezone.utc)
    try:
        checks = tuple(adapter())
        if not all(isinstance(item, CheckResult) for item in checks):
            raise EvolutionError("Adapter returned an invalid check.")
    except Exception as exc:
        checks = (CheckResult("adapter_execution", "failed",
                              "Adapter failed: " + type(exc).__name__),)
    return build_run(system_id, candidate_version, baseline_version, checks,
                     started_at=start, completed_at=datetime.now(timezone.utc))


def append_audit_record(path: str | Path, run: EvolutionRun) -> str:
    """Append a tamper-evident hash-chained JSONL record using atomic replacement."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    previous = "0" * 64
    if target.exists():
        lines = target.read_text(encoding="utf-8").splitlines()
        if lines:
            try:
                last = json.loads(lines[-1])
                previous = last["record_hash"]
                body = {k: v for k, v in last.items() if k != "record_hash"}
                expected = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
                if expected != previous:
                    raise EvolutionError("Existing audit chain integrity check failed.")
            except (KeyError, json.JSONDecodeError) as exc:
                raise EvolutionError("Existing audit ledger is malformed.") from exc
    body = {"previous_hash": previous, "run": run.to_dict()}
    digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    record = dict(body, record_hash=digest)
    existing = target.read_bytes() if target.exists() else b""
    payload = existing + (b"" if not existing or existing.endswith(b"\n") else b"\n")
    payload += json.dumps(record, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    fd, temp_name = tempfile.mkstemp(prefix=target.name + ".", dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temp_name, 0o600)
        os.replace(temp_name, target)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)
    return digest


def verify_audit_ledger(path: str | Path) -> dict[str, Any]:
    target = Path(path)
    if not target.exists():
        return {"valid": True, "records": 0, "last_hash": "0" * 64}
    previous = "0" * 64
    count = 0
    for number, line in enumerate(target.read_text(encoding="utf-8").splitlines(), 1):
        try:
            record = json.loads(line)
            digest = record.pop("record_hash")
        except (json.JSONDecodeError, KeyError) as exc:
            raise EvolutionError(f"Malformed audit record at line {number}.") from exc
        if record.get("previous_hash") != previous:
            raise EvolutionError(f"Audit chain link failed at line {number}.")
        expected = hashlib.sha256(json.dumps(record, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        if digest != expected:
            raise EvolutionError(f"Audit record integrity failed at line {number}.")
        previous = digest
        count += 1
    return {"valid": True, "records": count, "last_hash": previous}


def authorize_action(action: str, *, human_approved: bool = False) -> bool:
    """Fail closed for irreversible or privileged actions; this module never executes them."""
    if action in FORBIDDEN_AUTOMATION:
        return False
    if not human_approved:
        return False
    return action in {"create_proposal", "run_isolated_test", "retain_candidate", "rollback_candidate"}
