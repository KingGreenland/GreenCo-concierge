"""Master-coordinated Program Creator -> AI Coder execution pipeline.

The Creator prepares and screens the brief. The Master Orchestrator applies
policy and leases the Coder. A source generator is injected (the live model
gateway remains consent/cost gated); the Coder scans and verifies the artifact
through the configured disposable sandbox. No commit, deployment, or production
write is performed here.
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


class MasterProgramCreation:
    """Coordinate Creator planning, Master policy, source generation and Coder QA."""

    def __init__(self, *, orchestrator: MasterOrchestrator,
                 registry: AgentRegistry, source_generator: Callable[[Mapping[str, Any]], str],
                 sandbox_adapter):
        self.orchestrator = orchestrator
        self.registry = registry
        self.source_generator = source_generator
        self.sandbox_adapter = sandbox_adapter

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
            source = self.source_generator({
                "title": program_plan.request["title"],
                "description": staged_task.objective,
                "category": program_plan.request["category"],
                "creator_plan": creator_plan,
                "program_plan": program_plan,
            })
            if not isinstance(source, str) or not source.strip():
                raise ValueError("Source generator returned no program")
            coder_run = verify_program_source(
                source, program_plan.request["title"], self.sandbox_adapter)
            captured["source"] = source
            captured["coder_run"] = coder_run
            checks = coder_run.verification
            passed = (checks.isolated_execution and checks.tests_passed
                      and checks.security_scan_passed and checks.dependency_review_passed)
            if not checks.tests_passed or not checks.security_scan_passed or not checks.dependency_review_passed:
                return TaskResult(
                    staged_task.task_id, "failed",
                    "Program was created but one or more functional/security/dependency checks failed",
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
        )
