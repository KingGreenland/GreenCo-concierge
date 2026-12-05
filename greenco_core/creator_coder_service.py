"""Program Creator → AI Coder → Concierge Render Sandbox integration."""
from dataclasses import dataclass
from typing import Any, Mapping

import creator_agent
from program_creation_ai import create_program_plan

from .coder_service import AICoder, CoderRun
from .contracts import AgentProfile, Task, TaskResult
from .orchestrator import MasterOrchestrator
from .registry import AgentRegistry
from .risk import classify_program_risk


CODER_AGENT_ID = "greenco.ai-coder"


@dataclass(frozen=True)
class CreatorCoderResult:
    creator_plan: Any
    program_plan: Any
    task_result: TaskResult
    coder_run: CoderRun | None


class ProgramCreatorCoderService:
    """Use the existing Creator planning layers, then route code work via Master."""

    def __init__(self, *, coder: AICoder, orchestrator: MasterOrchestrator,
                 registry: AgentRegistry):
        self.coder = coder
        self.orchestrator = orchestrator
        self.registry = registry

    def register(self):
        self.registry.register(AgentProfile(
            agent_id=CODER_AGENT_ID,
            name="GreenCo AI Coder",
            domains=frozenset({"software-development"}),
            scopes=frozenset({"code.propose"}),
            max_concurrency=1,
            enabled=True,
        ))

    def create_and_test(self, payload: Mapping[str, Any], *,
                        budget_estimate_usd: float = 0.0,
                        explicit_approval: bool = False) -> CreatorCoderResult:
        if not isinstance(payload, Mapping):
            raise ValueError("Creator request must be a mapping")
        creator_payload = {
            "mode": "from_scratch",
            "title": payload.get("title", "GreenCo test program"),
            "description": payload.get("description", ""),
            "objectives": payload.get("objectives", ""),
        }
        creator_plan = creator_agent.create_creator_plan(creator_payload)
        program_payload = {
            "title": creator_payload["title"],
            "description": creator_payload["description"],
            "data_sensitivity": payload.get("data_sensitivity", "unknown"),
            "languages": ["Python"],
        }
        program_plan = create_program_plan(program_payload)
        if program_plan.request["data_sensitivity"] != "public":
            raise PermissionError("AI Coder provider context must be public and non-sensitive")
        if payload.get("provider_processing_approved") is not True:
            raise PermissionError("Explicit approval for model-provider processing is required")
        if payload.get("model_usage_cost_approved") is not True and budget_estimate_usd > 0:
            raise PermissionError("Explicit approval for model usage cost is required")

        task = Task(
            task_id=creator_plan.job_id,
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
            metadata={"creator_mode": creator_plan.mode},
        )
        captured = {}

        def run_coder(staged_task):
            result = self.coder.build(
                objective=staged_task.objective,
                repository_context={
                    "creator_plan": {
                        "title": creator_plan.title,
                        "mode": creator_plan.mode,
                        "phases": list(creator_plan.phases),
                        "approvals": list(creator_plan.required_approvals),
                    },
                    "program_plan": {
                        "category": program_plan.request["category"],
                        "languages": list(program_plan.request["languages"]),
                        "constraints": list(program_plan.request["constraints"]),
                    },
                    "output_contract": {
                        "single_file": "main.py",
                        "test_command": "python main.py",
                        "no_dependencies": True,
                    },
                },
                budget_estimate_usd=budget_estimate_usd,
            )
            captured["run"] = result
            checks_passed = (
                result.verification.tests_passed
                and result.verification.security_scan_passed
                and result.verification.dependency_review_passed
            )
            if not checks_passed:
                return TaskResult(
                    staged_task.task_id, "failed",
                    "Generated program did not pass every functional/security/dependency check",
                    errors=tuple(result.decision.reasons),
                )
            if not result.verification.isolated_execution:
                return TaskResult(
                    staged_task.task_id, "staged",
                    "Program passed the test harness, but isolated sandbox execution is unverified; do not promote",
                    errors=("isolated_execution_unverified",),
                )
            return TaskResult(
                staged_task.task_id, "completed",
                "Program generated and verified in the configured disposable sandbox; independent human review remains required",
            )

        task_result = self.orchestrator.run_with(
            task, CODER_AGENT_ID, run_coder,
            estimated_cost_usd=budget_estimate_usd,
            explicit_approval=explicit_approval,
        )
        return CreatorCoderResult(
            creator_plan, program_plan, task_result, captured.get("run")
        )
