"""GreenCo system evolution matrix: explicit adapters and fail-closed evidence.

This module coordinates only allowlisted local test suites. It does not modify source,
perform Git operations, access production, deploy, spend, or grant permissions.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import importlib.util
import io
from pathlib import Path
import unittest
from typing import Iterable

from greenco_evolution import CheckResult, EvolutionRun, build_run

ROOT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class SystemAdapter:
    system_id: str
    description: str
    source_paths: tuple[str, ...]
    test_modules: tuple[str, ...]
    security_modules: tuple[str, ...]


# Allowlist only: no user-provided module names or shell commands are executed.
SYSTEM_ADAPTERS = {
    "concierge_core": SystemAdapter(
        "concierge_core", "Core Concierge and recovery",
        ("app.py", "concierge_evolution.py", "concierge_recovery.py"),
        ("tests.test_app", "tests.test_concierge_evolution",
         "tests.test_concierge_recovery", "tests.test_concierge_api"),
        ("tests.test_access_boundary", "tests.test_evolution_governance"),
    ),
    "identity_access": SystemAdapter(
        "identity_access", "Identity, authorization and tenant boundaries",
        ("member_accounts.py", "member_identity.py", "access_control.py"),
        ("tests.test_member_accounts", "tests.test_member_identity",
         "tests.test_member_api_contract"),
        ("tests.test_access_boundary", "tests.test_member_projects_validation"),
    ),
    "federation_matrix": SystemAdapter(
        "federation_matrix", "Business federation and central matrix",
        ("business_concierge_federation.py", "central_federation_worker.py",
         "secure_concierge_transport.py"),
        ("tests.test_business_concierge_federation",
         "tests.test_central_federation_worker",
         "tests.test_secure_concierge_transport"),
        ("tests.test_access_boundary", "tests.test_evolution_governance"),
    ),
    "media_creator": SystemAdapter(
        "media_creator", "Media and creator systems",
        ("wildlife_video_v2.py", "program_creation_ai.py", "creator_agent.py"),
        ("tests.test_video_renderer", "tests.test_video_quality",
         "tests.test_program_creation_ai", "tests.test_creator_agent"),
        ("tests.test_evolution_governance", "tests.test_access_boundary"),
    ),
}


def _load_suite(module_names: Iterable[str]) -> unittest.TestSuite:
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for name in module_names:
        spec = importlib.util.find_spec(name)
        if spec is None:
            raise ImportError(f"Required test module is missing: {name}")
        suite.addTests(loader.loadTestsFromName(name))
    return suite


def _run_suite(module_names: tuple[str, ...]) -> tuple[bool, str]:
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(_load_suite(module_names))
    summary = stream.getvalue()[-6000:]
    if result.testsRun == 0:
        return False, "No tests were discovered."
    return result.wasSuccessful(), summary


def _source_fingerprint(adapter: SystemAdapter) -> tuple[bool, str, tuple[str, ...]]:
    digest = hashlib.sha256()
    present = []
    missing = []
    for relative in adapter.source_paths:
        path = ROOT / relative
        if not path.is_file():
            missing.append(relative)
            continue
        present.append(relative)
        digest.update(relative.encode())
        digest.update(path.read_bytes())
    return bool(present) and not missing, digest.hexdigest(), tuple(missing)


def run_system(system_id: str, *, baseline_version: str, candidate_version: str,
               rollback_evidence: str | None = None,
               isolated_branch: bool = False) -> EvolutionRun:
    """Run allowlisted subsystem suites and report five explicit readiness gates.

    Rollback is considered passed only when the caller supplies a baseline reference,
    a concrete rollback evidence reference, and confirms isolated-branch execution.
    This is evidence validation, not an actual Git rollback.
    """
    adapter = SYSTEM_ADAPTERS.get(system_id)
    if adapter is None:
        raise ValueError("Unknown or unregistered GreenCo system.")

    observed, fingerprint, missing = _source_fingerprint(adapter)
    checks = [CheckResult(
        "observe", "passed" if observed else "failed",
        f"Source fingerprint {fingerprint}; missing paths: {list(missing)}",
        tuple(adapter.source_paths),
    )]

    comparison_ok = bool(baseline_version.strip() and candidate_version.strip()
                         and baseline_version != candidate_version)
    checks.append(CheckResult(
        "compare", "passed" if comparison_ok else "blocked",
        "Baseline and candidate identifiers are distinct; candidate source fingerprint recorded."
        if comparison_ok else "A distinct baseline and candidate version are required.",
        (f"candidate_sha256:{fingerprint}",),
    ))

    test_ok, test_summary = _run_suite(adapter.test_modules)
    checks.append(CheckResult(
        "test", "passed" if test_ok else "failed",
        test_summary or "Subsystem test suite completed.",
        adapter.test_modules,
    ))

    security_ok, security_summary = _run_suite(adapter.security_modules)
    checks.append(CheckResult(
        "security", "passed" if security_ok else "failed",
        security_summary or "Security boundary suite completed.",
        adapter.security_modules,
    ))

    rollback_ok = bool(rollback_evidence and rollback_evidence.strip()
                       and isolated_branch and baseline_version.strip())
    checks.append(CheckResult(
        "rollback", "passed" if rollback_ok else "blocked",
        "Rollback evidence reference and isolated-branch assertion supplied; no rollback was executed."
        if rollback_ok else "Rollback remains blocked: provide a baseline reference, rollback evidence, and isolated-branch execution.",
        (rollback_evidence,) if rollback_ok else (),
    ))

    return build_run(system_id, candidate_version, baseline_version, checks)
