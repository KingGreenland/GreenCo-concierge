"""Integration & Deployment specialist: deterministic release-readiness validation only.

This adapter validates metadata and evidence references. It never executes code,
runs tests, migrates databases, changes traffic, or deploys a release.
"""
from __future__ import annotations

import hashlib
import json

AI_ID = "greenco-integration-deployment-ai"
REQUIRED_RELEASE_CHECKS = (
    "compatibility", "tests", "dependency_audit", "secret_scan",
    "migration_validation", "rollback_plan", "health_check",
)
ALLOWED_COMPONENT_FIELDS = {"component_id", "version", "interface", "capabilities", "evidence_ref"}
ALLOWED_RELEASE_FIELDS = {
    "release_id", "version", "components", "checks", "security_findings",
    "rollback_ref", "health_check_ref",
}


class IntegrationValidationError(ValueError):
    """Invalid component contract or release evidence."""


def _text(value, field, limit=240):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise IntegrationValidationError(field + " must be non-empty text of at most " + str(limit) + " characters")
    return value.strip()


def validate_component_contracts(components):
    if not isinstance(components, list) or not 1 <= len(components) <= 40:
        raise IntegrationValidationError("components must contain 1 to 40 entries")
    seen = set()
    validated = []
    for item in components:
        if not isinstance(item, dict) or set(item) - ALLOWED_COMPONENT_FIELDS:
            raise IntegrationValidationError("component contracts may contain metadata fields only")
        component_id = _text(item.get("component_id"), "component_id", 120)
        if component_id in seen:
            raise IntegrationValidationError("duplicate component_id: " + component_id)
        seen.add(component_id)
        version = _text(item.get("version"), "version", 80)
        interface = _text(item.get("interface"), "interface", 500)
        evidence_ref = _text(item.get("evidence_ref"), "evidence_ref", 500)
        capabilities = item.get("capabilities")
        if not isinstance(capabilities, list) or len(capabilities) > 40:
            raise IntegrationValidationError("capabilities must be a list of at most 40 entries")
        normalized = sorted({_text(value, "capability", 80) for value in capabilities})
        if len(normalized) != len(capabilities):
            raise IntegrationValidationError("capabilities must be unique")
        validated.append({
            "component_id": component_id, "version": version, "interface": interface,
            "capabilities": normalized, "evidence_ref": evidence_ref,
        })
    return validated


def prepare_release(manifest):
    if not isinstance(manifest, dict) or set(manifest) - ALLOWED_RELEASE_FIELDS:
        raise IntegrationValidationError("release manifest contains unsupported fields")
    required = ALLOWED_RELEASE_FIELDS
    if required - set(manifest):
        raise IntegrationValidationError("release manifest is missing required fields")
    release_id = _text(manifest["release_id"], "release_id", 120)
    version = _text(manifest["version"], "version", 80)
    components = validate_component_contracts(manifest["components"])
    checks = manifest["checks"]
    if not isinstance(checks, dict) or set(checks) != set(REQUIRED_RELEASE_CHECKS):
        raise IntegrationValidationError("all required release checks must be supplied exactly once")
    normalized_checks = {}
    for key in REQUIRED_RELEASE_CHECKS:
        item = checks[key]
        if not isinstance(item, dict) or set(item) != {"passed", "evidence_ref"}:
            raise IntegrationValidationError("each release check requires passed and evidence_ref")
        if item["passed"] is not True:
            raise IntegrationValidationError("release gate failed: " + key)
        normalized_checks[key] = {
            "passed": True,
            "evidence_ref": _text(item["evidence_ref"], key + "_evidence_ref", 500),
        }
    findings = manifest["security_findings"]
    if not isinstance(findings, list) or findings:
        raise IntegrationValidationError("unresolved security findings block release readiness")
    rollback_ref = _text(manifest["rollback_ref"], "rollback_ref", 500)
    health_ref = _text(manifest["health_check_ref"], "health_check_ref", 500)
    canonical = {
        "release_id": release_id, "version": version, "components": components,
        "checks": normalized_checks, "security_findings": [],
        "rollback_ref": rollback_ref, "health_check_ref": health_ref,
    }
    digest = hashlib.sha256(json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {
        "release_id": release_id, "version": version, "component_count": len(components),
        "checks": normalized_checks, "security_findings": [],
        "manifest_sha256": digest,
        "gate_status": "ready_for_owner_review",
        "owner_approval_required": True,
        "deployment_performed": False,
        "tests_executed_by_this_adapter": False,
        "database_migration_performed": False,
        "traffic_changed": False,
        "rollback_ref": rollback_ref, "health_check_ref": health_ref,
    }


def handle_job(job):
    payload = job.get("payload") if isinstance(job, dict) else None
    if not isinstance(payload, dict):
        raise IntegrationValidationError("work-order payload must be an object")
    operation = payload.get("operation")
    import greenco_agent_knowledge
    shared_knowledge = greenco_agent_knowledge.draw_for_agent(
        AI_ID, "Integration and deployment validation: " + str(operation), limit=5
    )
    if operation == "validate_component_contracts":
        result = validate_component_contracts(payload.get("components"))
        return {
            "verified": True, "completion_kind": "component_contract_validation",
            "components": result, "evidence_ref": "integration-contracts:" + job["work_order_id"],
            "shared_knowledge_context": shared_knowledge,
            "execution_performed": False,
        }
    if operation == "prepare_reproducible_release":
        result = prepare_release(payload.get("manifest"))
        return {
            "verified": True, "completion_kind": "release_readiness_assessment",
            "release": result, "evidence_ref": "integration-release:" + job["work_order_id"],
            "shared_knowledge_context": shared_knowledge,
            "execution_performed": False,
        }
    raise IntegrationValidationError("unsupported Integration & Deployment operation")


def self_report():
    from greenco_ai_self_reporting import submit
    return submit(
        AI_ID,
        operational_state="idle",
        evolution_state="new",
        implementation_state="partially_functional",
        current_location="integration_deployment_ai.py",
        current_activity="Integration & Deployment specialist contract loaded; awaiting approved validation work",
        evolution_notes="Validates component interface metadata and release evidence; no test execution, migration, traffic change or deployment adapter is connected.",
        evidence="Module self-report",
        registration={
            "ai_id": AI_ID,
            "name": "GreenCo Integration & Deployment AI",
            "role": "Component compatibility, release readiness, health evidence and rollback planning",
            "working_as": "Performs deterministic metadata validation and prepares evidence-backed release recommendations; production deployment remains human-approved and disconnected.",
            "domain": "engineering",
            "version": "integration-deployment-ai/0.1.0",
            "module_ref": "integration_deployment_ai.py",
            "capabilities": [
                "component_contract_validation", "release_manifest_validation",
                "dependency_audit_evidence_review", "migration_validation_evidence_review",
                "health_check_evidence_review", "rollback_plan_evidence_review",
            ],
        },
    )


if __name__ != "__main__":
    try:
        self_report()
    except Exception as exc:
        print("GreenCo Integration & Deployment AI registration unavailable: " + type(exc).__name__)
