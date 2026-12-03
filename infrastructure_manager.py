"""Cost-guarded, provider-neutral capacity recommendations.

This module is intentionally advisory only. It never provisions, resizes,
routes traffic, changes DNS, or spends money. A separate approved executor
must be implemented and authorized before any infrastructure action occurs.
"""
from dataclasses import dataclass
from math import ceil
from typing import FrozenSet


@dataclass(frozen=True)
class ScalingPolicy:
    min_instances: int
    max_instances: int
    cpu_target_percent: float
    memory_target_percent: float
    monthly_budget_usd: float
    hourly_instance_cost_usd: float
    approved_providers: FrozenSet[str]
    cooldown_seconds: int = 300


@dataclass(frozen=True)
class CapacitySnapshot:
    provider: str
    current_instances: int
    cpu_percent: float
    memory_percent: float
    seconds_since_last_change: int = 0


@dataclass(frozen=True)
class CapacityDecision:
    action: str
    recommended_instances: int
    reason: str
    estimated_monthly_cost_usd: float
    within_budget: bool
    execution_authorized: bool = False


def _validate(policy: ScalingPolicy, snapshot: CapacitySnapshot) -> None:
    if policy.min_instances < 1 or policy.max_instances < policy.min_instances:
        raise ValueError("Invalid minimum/maximum instance bounds")
    if not 1 <= policy.cpu_target_percent <= 90:
        raise ValueError("CPU target must be between 1 and 90 percent")
    if not 1 <= policy.memory_target_percent <= 90:
        raise ValueError("Memory target must be between 1 and 90 percent")
    if policy.monthly_budget_usd <= 0 or policy.hourly_instance_cost_usd < 0:
        raise ValueError("Budget must be positive and hourly cost cannot be negative")
    if snapshot.current_instances < 1:
        raise ValueError("At least one instance must be running")
    if not 0 <= snapshot.cpu_percent <= 100 or not 0 <= snapshot.memory_percent <= 100:
        raise ValueError("Utilization must be between 0 and 100 percent")
    if snapshot.seconds_since_last_change < 0:
        raise ValueError("Cooldown age cannot be negative")


def evaluate_capacity(policy: ScalingPolicy, snapshot: CapacitySnapshot) -> CapacityDecision:
    """Return a safe recommendation; never execute it."""
    _validate(policy, snapshot)
    current = snapshot.current_instances
    projected_current = policy.hourly_instance_cost_usd * current * 730
    if snapshot.provider not in policy.approved_providers:
        return CapacityDecision("hold", current, "Provider is not on the approved list",
                                projected_current, projected_current <= policy.monthly_budget_usd)

    if snapshot.seconds_since_last_change < policy.cooldown_seconds:
        return CapacityDecision("hold", current, "Scaling cooldown is active",
                                projected_current, projected_current <= policy.monthly_budget_usd)

    cpu_pressure = snapshot.cpu_percent / policy.cpu_target_percent
    memory_pressure = snapshot.memory_percent / policy.memory_target_percent
    pressure = max(cpu_pressure, memory_pressure)

    if pressure > 1.10:
        desired = min(policy.max_instances, max(current + 1, ceil(current * pressure)))
        action = "scale_out" if desired > current else "hold"
        reason = "CPU or memory is above the scale-out threshold"
    elif pressure < 0.50 and current > policy.min_instances:
        desired = max(policy.min_instances, current - 1)
        action = "scale_in"
        reason = "CPU and memory are both well below target"
    else:
        desired = current
        action = "hold"
        reason = "Utilization is within the configured operating band"

    projected = policy.hourly_instance_cost_usd * desired * 730
    within_budget = projected <= policy.monthly_budget_usd
    if action == "scale_out" and not within_budget:
        return CapacityDecision("hold", current,
                                "Scale-out blocked by the approved monthly budget",
                                projected_current, projected_current <= policy.monthly_budget_usd)
    return CapacityDecision(action, desired, reason, projected, within_budget)


def decision_as_dict(decision: CapacityDecision) -> dict:
    """JSON-safe representation for a future authenticated admin endpoint."""
    return {
        "action": decision.action,
        "recommended_instances": decision.recommended_instances,
        "reason": decision.reason,
        "estimated_monthly_cost_usd": round(decision.estimated_monthly_cost_usd, 2),
        "within_budget": decision.within_budget,
        "execution_authorized": False,
    }
