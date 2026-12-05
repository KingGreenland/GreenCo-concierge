"""Deterministic master dispatcher. Model/provider execution is injected, never hardwired."""
from dataclasses import dataclass
from .contracts import Task, TaskResult
from .policy import Policy
from .registry import AgentRegistry

@dataclass
class MasterOrchestrator:
    registry: AgentRegistry
    policy: Policy

    def stage(self, task: Task, *, estimated_cost_usd: float = 0.0,
              explicit_approval: bool = False) -> TaskResult:
        decision = self.policy.authorize(
            risk=task.risk, scope=task.required_scope,
            estimated_cost_usd=estimated_cost_usd,
            explicit_approval=explicit_approval,
        )
        if not decision.allowed:
            return TaskResult(task.task_id, "staged" if decision.requires_human_approval else "blocked",
                              decision.reason)
        candidates = self.registry.eligible(task.domain, task.required_scope)
        if not candidates:
            return TaskResult(task.task_id, "staged", "No eligible coordinator is currently available")
        return TaskResult(task.task_id, "staged",
                          f"Authorized and staged for coordinator {candidates[0].agent_id}; execution is not automatic")

    def run_with(self, task: Task, agent_id: str, executor, *,
                 estimated_cost_usd: float = 0.0, explicit_approval: bool = False) -> TaskResult:
        decision = self.policy.authorize(
            risk=task.risk, scope=task.required_scope,
            estimated_cost_usd=estimated_cost_usd,
            explicit_approval=explicit_approval,
        )
        if not decision.allowed:
            return TaskResult(task.task_id, "staged" if decision.requires_human_approval else "blocked",
                              decision.reason)
        eligible = {a.agent_id for a in self.registry.eligible(task.domain, task.required_scope)}
        if agent_id not in eligible or not self.registry.acquire(agent_id):
            return TaskResult(task.task_id, "blocked", "Coordinator is not eligible or has reached its workload limit")
        try:
            result = executor(task)
            if not isinstance(result, TaskResult) or result.task_id != task.task_id:
                raise TypeError("Executor must return a TaskResult for the same task")
            if result.cost_usd > task.budget_limit_usd:
                return TaskResult(task.task_id, "blocked", "Reported cost exceeds task budget")
            return result
        except Exception as exc:
            return TaskResult(task.task_id, "failed", "Coordinator execution failed",
                              errors=(type(exc).__name__,))
        finally:
            self.registry.release(agent_id)
