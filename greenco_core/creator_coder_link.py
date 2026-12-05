"""Bridge between the Program Creator coordinator and GreenCo AI Coder.

The creator stages a software task; this bridge enforces the master policy and
agent workload lease, then returns a reviewable Coder result. It never writes
to a repository or performs a release.
"""
from dataclasses import dataclass
from typing import Any, Mapping

from .coder_service import AICoder
from .contracts import AgentProfile, Task, TaskResult
from .orchestrator import MasterOrchestrator
from .registry import AgentRegistry


CODER_AGENT_ID = "greenco.ai-coder"


@dataclass(frozen=True)
class CreatorExecution:
    task_result: TaskResult
    coder_run: Any | None = None


class ProgramCreatorCoderLink:
    """Register and invoke the Coder through the Master Orchestrator."""

    def __init__(self, *, orchestrator: MasterOrchestrator,
                 registry: AgentRegistry, coder: AICoder):
        self.orchestrator = orchestrator
        self.registry = registry
        self.coder = coder

    def register(self) -> None:
        """Register once; callers should treat duplicate registration as config error."""
        self.registry.register(AgentProfile(
            agent_id=CODER_AGENT_ID,
            name="GreenCo AI Coder",
            domains=frozenset({"software-development"}),
            scopes=frozenset({"code.propose"}),
            max_concurrency=1,
            enabled=True,
        ))

    def execute(self, task: Task, *,
                repository_context: Mapping[str, Any] | None = None,
                budget_estimate_usd: float = 0.0) -> CreatorExecution:
        if task.domain != "software-development" or task.required_scope != "code.propose":
            return CreatorExecution(TaskResult(
                task.task_id, "blocked",
                "Program Creator handoff must use software-development/code.propose scope"))

        captured = {}

        def run_coder(staged_task: Task) -> TaskResult:
            result = self.coder.build(
                objective=staged_task.objective,
                repository_context=repository_context or {},
                budget_estimate_usd=budget_estimate_usd,
            )
            captured["run"] = result
            checks_ok = (
                result.verification.isolated_execution
                and result.verification.tests_passed
                and result.verification.security_scan_passed
                and result.verification.dependency_review_passed
            )
            if not checks_ok:
                return TaskResult(
                    staged_task.task_id, "failed",
                    "Coder produced a proposal but verification did not pass; see attached run",
                    errors=tuple(result.decision.reasons),
                )
            return TaskResult(
                staged_task.task_id, "completed",
                "Test program executed in the configured sandbox; proposal is ready for independent human review",
            )

        task_result = self.orchestrator.run_with(
            task, CODER_AGENT_ID, run_coder,
            estimated_cost_usd=budget_estimate_usd,
        )
        return CreatorExecution(task_result, captured.get("run"))
