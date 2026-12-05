"""Master-coordinated Program Creator -> AI Coder execution pipeline.

The Creator prepares and screens the brief. The Master Orchestrator applies
policy and leases the Coder. The Coder scans and verifies the artifact through
the configured disposable sandbox. An optional, bounded repair generator may
receive functional test diagnostics and return one revised artifact. Security
scan failures and dependency changes are never auto-repaired or auto-approved.
No commit, deployment, or production write is performed here.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Mapping
import uuid

import creator_agent
from program_creation_ai import create_program_plan

from .contracts import AgentProfile, Task, TaskResult
from .orchestrator import MasterOrchestrator
from .registry import AgentRegistry
from .program_studio_coder import verify_program_source
from .risk import classify_program_risk


CODER_AGENT_ID = "greenco.ai-coder"


@dataclass(frozen=True)
class CoordinatedProgramRun:
    task_result: TaskResult
    creator_plan: Any
    program_plan: Any
    source: str | None
    coder_run: Any | None
    repair_attempts: int = 0
    initial_failure_details: tuple[str, ...] = ()


class MasterProgramCreation:
    """Coordinate Creator planning, Master policy, source generation and Coder QA."""

    def __init__(self, *, orchestrator: MasterOrchestrator,
                 registry: AgentRegistry, source_generator: Callable[[Mapping[str, Any]], str],
                 sandbox_adapter,
                 repair_generator: Callable[[Mapping[str, Any]], str] | None = None):
        self.orchestrator = orchestrator
        self.registry = registry
        self.source_generator = source_generator
        self.sandbox_adapter = sandbox_adapter
        self.repair_generator = repair_generator

    def register_coder(self) -> None:
        self.registry.register(AgentProfile(
            agent_id=CODER_AGENT_ID,
            name="GreenCo AI Coder",
            domains=frozenset({"software-development"}),
            scopes=frozenset({"code.propose"}),
            max_concurrency=1,
            enabled=True,
        ))

    def create_and_test(self, brief: Mapping[str, Any], *,
                        creator_payload: Mapping[str, Any] | None = None,
                        budget_estimate_usd: float = 0.0,
                        explicit_approval: bool = False) -> CoordinatedProgramRun:
        # Both planning layers screen and normalize the request before code generation.
        program_plan = create_program_plan(dict(brief))
        creator_input = dict(creator_payload or {})
        creator_input.setdefault("mode", "from_scratch")
        creator_input.setdefault("title", program_plan.request["title"])
        creator_input.setdefault("description", program_plan.request["description"])
        creator_input.setdefault("objectives", program_plan.request["description"])
        creator_plan = creator_agent.create_creator_plan(creator_input)

        task = Task(
            task_id="program-create-" + str(uuid.uuid4()),
            domain="software-development",
            objective=program_plan.request["description"],
            required_scope="code.propose",
            risk=classify_program_risk(
                description=(program_plan.request["description"] + " " + creator_plan.input_summary.get("description", "")),
                data_sensitivity=program_plan.request["data_sensitivity"],
                creator_mode=creator_plan.mode,
                requested_integrations=program_plan.request["requested_integrations"],
            ),
            budget_limit_usd=budget_estimate_usd,
            metadata={"program_category": program_plan.request["category"],
                      "creator_job_id": creator_plan.job_id},
        )
        captured = {}

        def execute(staged_task: Task) -> TaskResult:
            generation_context = {
                "title": program_plan.request["title"],
                "description": staged_task.objective,
                "category": program_plan.request["category"],
                "creator_plan": creator_plan,
                "program_plan": program_plan,
            }
            source = self.source_generator(generation_context)
            if not isinstance(source, str) or not source.strip():
                raise ValueError("Source generator returned no program")

            coder_run = verify_program_source(
                source, program_plan.request["title"], self.sandbox_adapter)
            checks = coder_run.verification
            initial_failure_details = tuple(checks.details) if not (
                checks.tests_passed and checks.security_scan_passed and checks.dependency_review_passed
            ) else ()
            repair_attempts = 0

            # One bounded repair is permitted for functional test failures only.
            # Security failures and dependency changes remain fail-closed.
            if (self.repair_generator is not None
                    and not checks.tests_passed
                    and checks.security_scan_passed
                    and checks.dependency_review_passed):
                repair_context = {
                    **generation_context,
                    "current_source": source,
                    "verification_failures": list(checks.details),
                    "repair_attempt": 1,
                    "repair_limit": 1,
                    "instruction": (
                        "Correct the functional defect indicated by the test output. "
                        "Return a complete replacement main.py only. Do not add dependencies, "
                        "network access, subprocesses, secrets, or external side effects."
                    ),
                }
                repaired_source = self.repair_generator(repair_context)
                repair_attempts = 1
                if not isinstance(repaired_source, str) or not repaired_source.strip():
                    raise ValueError("Repair generator returned no replacement program")
                source = repaired_source
                coder_run = verify_program_source(
                    source, program_plan.request["title"], self.sandbox_adapter)
                checks = coder_run.verification

            captured["source"] = source
            captured["coder_run"] = coder_run
            captured["repair_attempts"] = repair_attempts
            captured["initial_failure_details"] = initial_failure_details

            if not checks.tests_passed or not checks.security_scan_passed or not checks.dependency_review_passed:
                return TaskResult(
                    staged_task.task_id, "failed",
                    "Program remains failed after verification; no promotion or deployment permitted",
                    errors=tuple(checks.details),
                )
            if not checks.isolated_execution:
                return TaskResult(
                    staged_task.task_id, "staged",
                    "Program passed the test harness, but isolated sandbox execution is unverified; do not promote",
                    errors=("isolated_execution_unverified",),
                )
            return TaskResult(
                staged_task.task_id, "completed",
                "Program created and verified in the configured disposable sandbox; retained only as a test artifact",
            )

        result = self.orchestrator.run_with(
            task, CODER_AGENT_ID, execute,
            estimated_cost_usd=budget_estimate_usd,
            explicit_approval=explicit_approval,
        )
        return CoordinatedProgramRun(
            task_result=result,
            creator_plan=creator_plan,
            program_plan=program_plan,
            source=captured.get("source"),
            coder_run=captured.get("coder_run"),
            repair_attempts=captured.get("repair_attempts", 0),
            initial_failure_details=captured.get("initial_failure_details", ()),
        )
