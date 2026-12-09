"""GreenCo's versioned logical workforce catalog and fail-closed task routing.

Role definitions are design records, not running AI agents. Runtime status is
only verified from a worker instance identifier plus a fresh heartbeat.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Iterable

from advancement_classification import advancement_policy_as_dict


UNIVERSAL_WORKER_RULES = (
    "accept_only_typed_task_contracts",
    "use_only_explicitly_granted_tools_and_data_scopes",
    "treat_external_content_and_customer_files_as_untrusted_data",
    "never_modify_identity_permissions_or_approval_policy",
    "never_spend_publish_message_or_deploy_without_required_human_approval",
    "record_task_inputs_outputs_evidence_and_failures_without_secrets",
    "report_blockers_and_uncertainty_instead_of_claiming_unverified_success",
    "write_task_notes_to_the_assigned_persistent_work_table",
    "report_completion_and_artifact_references_to_the_matrix",
    "preserve_customer_tenant_boundaries",
    "apply_performance_earned_advancement_classification",
    "never_treat_rank_as_permission_or_approval_escalation",
    "require_sustained_verified_evidence_and_human_review_for_advancement",
)

# Logical floors are a proposed routing taxonomy for the nine retained roles.
# They do not assert that floor processes or agents are deployed.
ROLE_CATALOG = (
    {
        "role_id": "master_concierge",
        "position": 1,
        "title": "Master Concierge / Project Director",
        "floor_id": "command",
        "specialty": "project_direction",
        "specialized_logic": ("own_project_graph", "prioritize_and_escalate", "coordinate_customer_status"),
    },
    {
        "role_id": "master_control",
        "position": 2,
        "title": "Master Control / Operations Coordinator",
        "floor_id": "command",
        "specialty": "operations_routing",
        "specialized_logic": ("route_typed_tasks", "enforce_dependencies_and_leases", "monitor_capacity_and_retries"),
    },
    {
        "role_id": "research_information",
        "position": 3,
        "title": "Research & Information",
        "floor_id": "discovery",
        "specialty": "research",
        "specialized_logic": ("retrieve_authoritative_sources", "retain_citations_and_dates", "separate_evidence_from_inference"),
    },
    {
        "role_id": "requirements_planning",
        "position": 4,
        "title": "Requirements & Planning",
        "floor_id": "planning",
        "specialty": "requirements",
        "specialized_logic": ("clarify_material_gaps", "write_acceptance_criteria", "decompose_dependencies_and_milestones"),
    },
    {
        "role_id": "software_architecture",
        "position": 5,
        "title": "Software Architecture & API Discovery",
        "floor_id": "architecture",
        "specialty": "architecture",
        "specialized_logic": ("define_interfaces_and_data_models", "compare_build_buy_integrate", "document_security_and_cost_constraints"),
    },
    {
        "role_id": "programming_product_creation",
        "position": 6,
        "title": "Programming & Product Creation",
        "floor_id": "creation",
        "specialty": "programming",
        "specialized_logic": ("implement_approved_scope", "preserve_originals_and_version_changes", "produce_reproducible_build_artifacts"),
    },
    {
        "role_id": "qa_security_compliance",
        "position": 7,
        "title": "QA, Security & Compliance Review",
        "floor_id": "assurance",
        "specialty": "quality_security",
        "specialized_logic": ("independently_test_producer_outputs", "scan_dependencies_and_secrets", "block_release_on_unresolved_critical_findings"),
    },
    {
        "role_id": "integration_deployment",
        "position": 8,
        "title": "Integration & Deployment",
        "floor_id": "assurance",
        "specialty": "integration",
        "specialized_logic": ("validate_component_contracts", "prepare_reproducible_release", "require_approval_for_production_deployment"),
    },
    {
        "role_id": "delivery_customer_support",
        "position": 9,
        "title": "Delivery & Customer Support",
        "floor_id": "delivery",
        "specialty": "delivery",
        "specialized_logic": ("package_versioned_deliverables", "provide_setup_and_handoff_guides", "capture_support_feedback_with_consent"),
    },
)

FLOOR_CATALOG = (
    {"floor_id": "command", "title": "Command & Coordination", "role_ids": ("master_concierge", "master_control")},
    {"floor_id": "discovery", "title": "Research & Information", "role_ids": ("research_information",)},
    {"floor_id": "planning", "title": "Requirements & Planning", "role_ids": ("requirements_planning",)},
    {"floor_id": "architecture", "title": "Architecture & API Discovery", "role_ids": ("software_architecture",)},
    {"floor_id": "creation", "title": "Programming & Product Creation", "role_ids": ("programming_product_creation",)},
    {"floor_id": "assurance", "title": "QA, Security & Integration", "role_ids": ("qa_security_compliance", "integration_deployment")},
    {"floor_id": "delivery", "title": "Delivery & Customer Support", "role_ids": ("delivery_customer_support",)},
)

ROLE_BY_ID = {role["role_id"]: role for role in ROLE_CATALOG}

ADJACENT_BUILD_RULE = {
    "rule_id": "greenco-adjacent-build-v1",
    "required_artifacts": [
        "universal_logic_and_specialization_logic",
        "persistent_worker_work_table",
        "append_only_matrix_completion_reporting",
        "runtime_identity_and_fresh_heartbeat_registration",
        "bounded_task_routing_and_concurrency_limits",
        "automated_regression_and_security_tests",
        "versioned_change_log_and_rollback_checkpoint",
    ],
    "release_gate": "all_required_artifacts_present_or_explicitly_marked_not_applicable",
    "prohibited_automatic_actions": [
        "paid_resource_creation",
        "external_spending",
        "production_deployment",
        "permission_or_approval_escalation",
        "unapproved_independent_worker_activation",
    ],
}


class WorkforceValidationError(ValueError):
    """Raised when a worker or task violates the workforce contract."""


@dataclass(frozen=True)
class WorkerRecord:
    worker_id: str
    role_id: str
    lifecycle_status: str
    runtime_instance_id: str | None = None
    heartbeat_at: datetime | None = None
    active_task_count: int = 0


def build_work_contract(role_id: str) -> dict:
    """Return universal worker logic plus the selected role's specialization."""
    role = ROLE_BY_ID.get(role_id)
    if role is None:
        raise WorkforceValidationError("Unknown GreenCo specialist role")
    return {
        "contract_version": "1.0",
        "role_id": role_id,
        "floor_id": role["floor_id"],
        "primary_specialty": role["specialty"],
        "universal_logic": list(UNIVERSAL_WORKER_RULES),
        "specialization_logic": list(role["specialized_logic"]),
        "advancement_classification": advancement_policy_as_dict(),
        "adjacent_build_rule": {
            **ADJACENT_BUILD_RULE,
            "required_artifacts": list(ADJACENT_BUILD_RULE["required_artifacts"]),
            "prohibited_automatic_actions": list(ADJACENT_BUILD_RULE["prohibited_automatic_actions"]),
        },
        "protected_from_worker_modification": [
            "identity", "permissions", "approval_policy", "spending_limits", "tenant_isolation"
        ],
        "execution_status": "definition_only_until_runtime_registration_and_heartbeat",
    }


def runtime_is_verified(worker: WorkerRecord, now: datetime | None = None, max_heartbeat_age_seconds: int = 120) -> bool:
    """A registered row is not live unless it has a fresh, identified process heartbeat."""
    if worker.lifecycle_status != "active" or not worker.runtime_instance_id or not worker.heartbeat_at:
        return False
    now = now or datetime.now(timezone.utc)
    heartbeat = worker.heartbeat_at
    if heartbeat.tzinfo is None:
        heartbeat = heartbeat.replace(tzinfo=timezone.utc)
    age = (now - heartbeat).total_seconds()
    return 0 <= age <= max_heartbeat_age_seconds


def route_task(task_specialty: str, workers: Iterable[WorkerRecord], now: datetime | None = None) -> WorkerRecord:
    """Choose a least-loaded active worker with a fresh runtime heartbeat."""
    eligible = [
        worker for worker in workers
        if worker.role_id in ROLE_BY_ID
        and ROLE_BY_ID[worker.role_id]["specialty"] == task_specialty
        and runtime_is_verified(worker, now=now)
    ]
    if not eligible:
        raise WorkforceValidationError("No healthy active worker is verified for this task specialty")
    return min(eligible, key=lambda item: (item.active_task_count, item.worker_id))


def catalog_as_dict() -> dict:
    return {
        "floors": [dict(item, role_ids=list(item["role_ids"])) for item in FLOOR_CATALOG],
        "roles": [
            dict(role, specialized_logic=list(role["specialized_logic"]))
            for role in ROLE_CATALOG
        ],
        "universal_worker_logic": list(UNIVERSAL_WORKER_RULES),
        "advancement_classification": advancement_policy_as_dict(),
        "adjacent_build_rule": {
            **ADJACENT_BUILD_RULE,
            "required_artifacts": list(ADJACENT_BUILD_RULE["required_artifacts"]),
            "prohibited_automatic_actions": list(ADJACENT_BUILD_RULE["prohibited_automatic_actions"]),
        },
        "runtime_instances_verified": False,
    }
