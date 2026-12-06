"""Governed resource planning for GreenCo's adaptive workspace architecture.

This module produces plans only. It does not create cloud resources, spend money,
change permissions, expose endpoints, or deploy production changes.
"""
from dataclasses import dataclass, field
from typing import Optional, Sequence


@dataclass(frozen=True)
class ResourceNeed:
    request_id: str
    kind: str
    purpose: str
    required_capacity: float = 1.0
    estimated_monthly_cost_usd: float = 0.0
    provider: str = "internal"
    tenant_id: str = "greenco"
    data_classification: str = "internal"
    isolation_required: bool = True
    external_exposure: bool = False
    production: bool = False
    destructive: bool = False


@dataclass(frozen=True)
class ResourceRecord:
    resource_id: str
    kind: str
    purpose: str
    capacity: float
    used_capacity: float = 0.0
    status: str = "active"
    provider: str = "internal"
    tenant_id: str = "greenco"
    isolated: bool = True
    monthly_cost_usd: float = 0.0


@dataclass(frozen=True)
class ProvisioningPolicy:
    monthly_cost_auto_approval_usd: float = 0.0
    approved_providers: frozenset = field(default_factory=lambda: frozenset({"internal"}))
    allowed_auto_kinds: frozenset = field(default_factory=lambda: frozenset({
        "workspace", "task_queue", "temporary_test_environment"
    }))
    allow_auto_production_changes: bool = False
    allow_auto_external_exposure: bool = False
    allow_auto_destructive_actions: bool = False


@dataclass(frozen=True)
class ProvisioningPlan:
    request_id: str
    action: str
    selected_resource_id: Optional[str]
    approval_required: bool
    approval_reasons: tuple
    reason: str
    estimated_monthly_cost_usd: float
    execution_authorized: bool = False


def _validate(need: ResourceNeed) -> None:
    if not need.request_id.strip() or not need.kind.strip() or not need.purpose.strip():
        raise ValueError("request_id, kind, and purpose are required")
    if need.required_capacity <= 0 or need.estimated_monthly_cost_usd < 0:
        raise ValueError("capacity must be positive and cost cannot be negative")
    if need.data_classification not in {"public", "internal", "confidential", "restricted"}:
        raise ValueError("unsupported data classification")


def plan_resource(
    need: ResourceNeed,
    inventory: Sequence[ResourceRecord],
    policy: ProvisioningPolicy,
    prior_request_ids: Sequence[str] = (),
) -> ProvisioningPlan:
    """Choose reuse, safe logical creation, or approval-gated proposal."""
    _validate(need)

    if need.request_id in prior_request_ids:
        return ProvisioningPlan(
            need.request_id, "duplicate", None, False, (),
            "This request ID has already been recorded; no second resource is proposed.",
            0.0,
        )

    candidates = [
        item for item in inventory
        if item.status == "active"
        and item.kind == need.kind
        and item.provider == need.provider
        and item.tenant_id == need.tenant_id
        and (not need.isolation_required or item.isolated)
        and (item.capacity - item.used_capacity) >= need.required_capacity
    ]
    if candidates:
        chosen = sorted(candidates, key=lambda item: (item.monthly_cost_usd, item.resource_id))[0]
        return ProvisioningPlan(
            need.request_id, "reuse", chosen.resource_id, False, (),
            "A compatible active resource has sufficient capacity and isolation.",
            0.0,
        )

    gates = []
    if need.provider not in policy.approved_providers:
        gates.append("provider_not_approved")
    if need.estimated_monthly_cost_usd > policy.monthly_cost_auto_approval_usd:
        gates.append("spending_approval")
    if need.kind not in policy.allowed_auto_kinds:
        gates.append("resource_type_review")
    if need.data_classification in {"confidential", "restricted"} and not need.isolation_required:
        gates.append("data_isolation_review")
    if need.production and not policy.allow_auto_production_changes:
        gates.append("production_change_approval")
    if need.external_exposure and not policy.allow_auto_external_exposure:
        gates.append("external_exposure_approval")
    if need.destructive and not policy.allow_auto_destructive_actions:
        gates.append("destructive_action_approval")

    if gates:
        return ProvisioningPlan(
            need.request_id, "propose", None, True, tuple(gates),
            "No reusable resource fits; a new resource is proposed but gated for review.",
            need.estimated_monthly_cost_usd,
        )

    return ProvisioningPlan(
        need.request_id, "create_logical", None, False, (),
        "No reusable resource fits; a zero-cost, non-production logical resource may be created.",
        0.0,
    )


def plan_as_dict(plan: ProvisioningPlan) -> dict:
    return {
        "request_id": plan.request_id,
        "action": plan.action,
        "selected_resource_id": plan.selected_resource_id,
        "approval_required": plan.approval_required,
        "approval_reasons": list(plan.approval_reasons),
        "reason": plan.reason,
        "estimated_monthly_cost_usd": round(plan.estimated_monthly_cost_usd, 2),
        "execution_authorized": False,
    }
