"""GreenCo AI Coder: planning contracts, proposal validation, and release gates.

This module never writes to the repository, commits, or deploys. It returns a
reviewable patch proposal. Execution is delegated to an isolated sandbox.
"""
from dataclasses import dataclass
from typing import Mapping
import re

_ALLOWED_RISK = {"low", "medium", "high", "critical"}
_FORBIDDEN_PARTS = {".git", ".env", ".ssh", "__pycache__", ".venv", "venv"}
_FORBIDDEN_NAMES = {".env", "id_rsa", "id_ed25519", "secrets.json", "credentials.json"}

@dataclass(frozen=True)
class CodeProposal:
    proposal_id: str
    objective: str
    files: Mapping[str, str]
    test_commands: tuple[str, ...]
    dependency_changes: tuple[str, ...] = ()
    rationale: str = ""
    risk: str = "low"

    def __post_init__(self):
        if not self.proposal_id or not self.objective.strip() or not self.files:
            raise ValueError("A proposal id, objective, and at least one file are required")
        if self.risk not in _ALLOWED_RISK:
            raise ValueError("Unsupported proposal risk")
        if not self.test_commands:
            raise ValueError("At least one repeatable test command is required")
        for path, source in self.files.items():
            validate_proposal_path(path)
            if not isinstance(source, str):
                raise ValueError("Proposed file contents must be text")
            if len(source.encode("utf-8")) > 500_000:
                raise ValueError("A proposed file exceeds the 500 KB limit")

def validate_proposal_path(path: str) -> str:
    if not isinstance(path, str) or not path or "\\" in path or path.startswith("/"):
        raise ValueError("Proposal paths must be relative POSIX paths")
    parts = path.split("/")
    if any(p in {"", ".", ".."} or p in _FORBIDDEN_PARTS for p in parts):
        raise ValueError("Proposal path is unsafe")
    if parts[-1] in _FORBIDDEN_NAMES or re.match(r"^\.env(?:\.|$)", parts[-1]):
        raise ValueError("Proposal cannot modify secret or credential files")
    if not re.fullmatch(r"[A-Za-z0-9._/@+-]+", path):
        raise ValueError("Proposal path contains unsupported characters")
    return path

@dataclass(frozen=True)
class VerificationReport:
    tests_passed: bool
    security_scan_passed: bool
    dependency_review_passed: bool
    isolated_execution: bool
    details: tuple[str, ...] = ()
    test_exit_codes: tuple[int, ...] = ()
    security_exit_code: int | None = None
    dependency_exit_code: int | None = None

@dataclass(frozen=True)
class ReleaseDecision:
    accepted_for_human_review: bool
    reasons: tuple[str, ...]

def evaluate_code_proposal(proposal: CodeProposal, report: VerificationReport,
                           *, human_review_approved: bool = False,
                           production_release_approved: bool = False) -> ReleaseDecision:
    """Fail closed. Passing checks permits review, never grants deployment."""
    failures = []
    if not report.isolated_execution:
        failures.append("Code was not executed in an isolated environment")
    if not report.tests_passed:
        failures.append("Required tests did not pass")
    if not report.security_scan_passed:
        failures.append("Security scan did not pass")
    if not report.dependency_review_passed:
        failures.append("Dependency/license review did not pass")
    if not proposal.test_commands:
        failures.append("No repeatable test commands were supplied")
    if report.test_exit_codes and any(code != 0 for code in report.test_exit_codes):
        failures.append("One or more test commands returned a non-zero exit code")
    if failures:
        return ReleaseDecision(False, tuple(failures))
    if not human_review_approved:
        return ReleaseDecision(False, ("Independent human code review is required",))
    if not production_release_approved:
        return ReleaseDecision(True, ("Accepted for human review; production release remains unapproved",))
    return ReleaseDecision(True, ("Checks passed and explicit production approval was recorded",))
