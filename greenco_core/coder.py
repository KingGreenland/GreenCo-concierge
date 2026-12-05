"""GreenCo AI Coder workflow contracts.

The coder proposes changes; isolated runners test them; independent gates decide
whether a proposal may be reviewed. This module never commits or deploys code.
"""
from dataclasses import dataclass
from typing import Mapping, Sequence

@dataclass(frozen=True)
class CodeProposal:
    proposal_id: str
    objective: str
    files: Mapping[str, str]
    test_commands: tuple[str, ...]
    dependency_changes: tuple[str, ...] = ()

    def __post_init__(self):
        if not self.proposal_id or not self.objective.strip() or not self.files:
            raise ValueError("A proposal id, objective, and at least one file are required")
        for path, source in self.files.items():
            if not path or path.startswith("/") or ".." in path.split("/"):
                raise ValueError("Proposal paths must remain inside the repository")
            if not isinstance(source, str):
                raise ValueError("Proposed file contents must be text")

@dataclass(frozen=True)
class VerificationReport:
    tests_passed: bool
    security_scan_passed: bool
    dependency_review_passed: bool
    isolated_execution: bool
    details: tuple[str, ...] = ()

@dataclass(frozen=True)
class ReleaseDecision:
    accepted_for_human_review: bool
    reasons: tuple[str, ...]

def evaluate_code_proposal(proposal: CodeProposal, report: VerificationReport,
                           *, human_review_approved: bool = False,
                           production_release_approved: bool = False) -> ReleaseDecision:
    """Fail closed. Passing checks permits review, never automatic production release."""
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
    if failures:
        return ReleaseDecision(False, tuple(failures))
    if not human_review_approved:
        return ReleaseDecision(False, ("Independent human code review is required",))
    # Production release is intentionally a separate gate and is never granted here.
    if not production_release_approved:
        return ReleaseDecision(True, ("Accepted for human review; production release remains unapproved",))
    return ReleaseDecision(True, ("Checks passed and explicit production approval was recorded",))
