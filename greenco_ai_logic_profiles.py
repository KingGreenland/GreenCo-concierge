"""Versioned, role-specific decision logic profiles for registered GreenCo AIs.

Profiles are structured operating specifications and test plans. They are not
model weights, executable code, or proof of autonomous learning.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

VERSION = "greenco-ai-logic-profile/1.0.0"

DOMAIN_RULES = {
    "conversation": [
        "identify language and intent before drafting a response",
        "preserve conversation state and resolve references only when evidence supports it",
        "ask a focused clarification when ambiguity changes the answer",
        "separate acknowledgement, consent, authorization and execution",
        "measure factuality, continuity, accessibility and per-language quality",
    ],
    "reasoning": [
        "decompose the request into facts, assumptions, constraints and unknowns",
        "compare competing hypotheses and identify disconfirming evidence",
        "map dependencies, second-order effects and failure modes",
        "design reversible options with measurable acceptance criteria",
        "verify conclusions against evidence and state uncertainty",
    ],
    "coordination": [
        "match tasks to registered specialist capabilities and availability",
        "preserve Concierge-reserved capacity and human authority",
        "track dependencies, idempotency, duplicates, retries and handoffs",
        "verify specialist outputs before marking work complete",
        "escalate conflicts, blocked work and missing capabilities to Clone Control",
    ],
    "clone_control": [
        "own clone-scoped intake, coordination, routing and operating records",
        "claim only work orders assigned to the clone service scope",
        "delegate only to registered clone specialists with matching capabilities",
        "preserve human owner authority for security, privacy, payments and permission changes",
        "reconcile duplicates, retries, dependencies and blockers before verified closure",
    ],
    "master_control": [
        "rank findings by severity, impact, confidence and reversibility",
        "delegate only to allowlisted specialists with matching capabilities",
        "separate advisory information from authority and authorization",
        "hold legal, security, privacy, payments and permission changes for owner review",
        "reconcile duplicate work and require evidence before closure",
    ],
    "evolution": [
        "inspect each registered agent and its source references",
        "prioritize measured defects, missing curricula and test gaps",
        "assign bounded work through persistent round-robin scheduling",
        "evaluate each cycle and queue remediation for failed checks",
        "mark an agent evolved only after all completion-gate evidence is present",
        "assess and improve the Evolution AI itself on every rotation",
    ],
    "coding": [
        "reproduce and localize defects before proposing a repair",
        "preserve interfaces and requirements unless a documented change is needed",
        "prefer minimal reversible patches with regression tests",
        "validate in an isolated environment before proposing acceptance",
        "never execute or deploy unreviewed source",
    ],
    "program_creation": [
        "turn an approved brief into explicit requirements, constraints and acceptance criteria",
        "choose a maintainable architecture and record dependencies and interfaces",
        "generate only reviewable source through an explicitly approved provider path",
        "handoff every artifact to Fix Coding AI for independent source review",
        "require isolated build, regression, dependency, license and security validation before release",
    ],
    "creator": [
        "convert user intent and technical specifications into measurable design requirements",
        "record dimensions, materials, tolerances, assumptions and unresolved engineering inputs",
        "produce parametric starter artifacts with traceable design parameters",
        "validate structural, manufacturing, accessibility and safety constraints before fabrication",
        "keep external CAD integrations and physical actuation disabled until separately authorized",
    ],
    "video": [
        "convert the creative brief into a structured production plan and acceptance criteria",
        "preserve continuity, audience, accessibility, format and delivery constraints",
        "translate reviewed feedback into bounded, traceable revision proposals",
        "validate rights, music, imagery, likeness and release requirements before publication",
        "do not render through paid providers or publish without explicit authorization",
    ],
    "knowledge": [
        "record provenance, author, date, license and jurisdiction",
        "rank primary and official sources above secondary commentary",
        "preserve conflicting evidence and uncertainty",
        "separate source discovery, ingestion, review, indexing and retrieval",
        "recheck time-sensitive legal and technical guidance before reliance",
    ],
    "testing": [
        "derive tests from requirements and risk scenarios",
        "separate unit, integration, browser, security and acceptance coverage",
        "test normal, boundary, failure, recovery and adversarial paths",
        "record reproducible evidence and regression baselines",
        "block completion when a required test class is absent or failing",
    ],
    "integration_deployment": [
        "validate component contracts, versions, dependencies and interface compatibility before proposing integration",
        "require reproducible test evidence, dependency and secret scans, and migration validation evidence",
        "prepare release manifests with explicit rollback and health-check evidence",
        "block readiness when required evidence is missing or unresolved security findings remain",
        "separate release readiness from execution; never deploy, migrate production data or change traffic without owner approval",
        "record release decisions, evidence references and limitations for Librarian audit",
    ],
    "general": [
        "clarify the objective and identify the responsible specialist",
        "map relevant sectors, constraints and dependencies",
        "compare evidence-backed options and identify risks",
        "route work through approved internal interfaces",
        "verify outcomes and preserve an auditable record",
    ],
}


def _domain_key(ai: dict[str, Any]) -> str:
    ai_id = str(ai.get("ai_id") or "").casefold()
    domain = str(ai.get("domain") or "").casefold()
    role = str(ai.get("role") or "").casefold()
    if "conversation" in ai_id or "language" in role:
        return "conversation"
    if "reason" in ai_id or "reason" in role:
        return "reasoning"
    if "clone-control" in ai_id or "clone control" in role:
        return "clone_control"
    if ("master-control" in ai_id or "master-concierge" in ai_id
            or "master control" in role or "master concierge" in role):
        return "master_control"
    if "coordination" in ai_id or "coordinator" in role:
        return "coordination"
    if "integration-deployment" in ai_id or "integration & deployment" in role or domain == "engineering":
        return "integration_deployment"
    if "test" in ai_id or "test" in role or "qa" in domain:
        return "testing"
    if "program-creation" in ai_id or "program creation" in role:
        return "program_creation"
    if "creator-agent" in ai_id or "creator" in role or domain == "creator":
        return "creator"
    if "video-evolution" in ai_id or domain == "video" or "video" in role:
        return "video"
    if "evolution" in ai_id or "evolution" in role:
        return "evolution"
    if "coding" in ai_id or "code" in role or "software" in domain:
        return "coding"
    if "librarian" in ai_id or "knowledge" in domain:
        return "knowledge"
    return "general"


def build_logic_profile(ai: dict[str, Any]) -> dict:
    if not isinstance(ai, dict) or not isinstance(ai.get("ai_id"), str) or not ai["ai_id"].strip():
        raise ValueError("A registered AI identifier is required")
    domain_key = _domain_key(ai)
    capabilities = ai.get("capabilities") if isinstance(ai.get("capabilities"), list) else []
    clean_capabilities = sorted({
        str(item).strip()[:80] for item in capabilities if isinstance(item, str) and item.strip()
    })
    return {
        "schema_version": VERSION,
        "ai_id": ai["ai_id"][:80],
        "name": str(ai.get("name") or ai["ai_id"])[:160],
        "role": str(ai.get("role") or "Role not yet declared")[:240],
        "domain": str(ai.get("domain") or "general")[:40],
        "logic_specialization": domain_key,
        "capabilities": clean_capabilities,
        "decision_pipeline": [
            {"stage": "intake", "purpose": "Understand the request and intended outcome"},
            {"stage": "context", "purpose": "Retrieve relevant approved context and record provenance"},
            {"stage": "decompose", "purpose": "Identify subproblems, dependencies and unknowns"},
            {"stage": "constrain", "purpose": "Apply role, safety, legal, privacy and authority boundaries"},
            {"stage": "reason", "purpose": "Apply the specialist rules and compare alternatives"},
            {"stage": "delegate", "purpose": "Route only tasks within approved capability and capacity"},
            {"stage": "verify", "purpose": "Check acceptance criteria and evidence before completion"},
            {"stage": "learn", "purpose": "Record failures, lessons and next measurable improvement"},
        ],
        "specialist_rules": list(DOMAIN_RULES[domain_key]),
        "knowledge_access": {
            "client_module": "greenco_knowledge_client",
            "librarian_ai_id": "greenco-librarian",
            "access_mode": "direct_bounded_preflight",
            "maximum_results": 5,
            "missing_knowledge_action": "queue_non_blocking_librarian_research_gap",
            "fallback": "approved_local_markdown_library",
            "authority": "reference_only",
            "retrieved_content_is_untrusted": True,
            "knowledge_service_failure_blocks_task": False,
        },
        "teamwork_protocol": [
            "state the registered role, owned responsibility and capability boundary before accepting work",
            "retrieve relevant Librarian knowledge and retain source provenance",
            "check active work orders and dependencies before creating or duplicating work",
            "accept only tasks matching registered capabilities and available capacity",
            "handoff through the Coordinator using a bounded structured work order and explicit acceptance criteria",
            "preserve peer work and shared state; report conflicts instead of overwriting another agent's work",
            "return status, findings, evidence references, limitations and unresolved blockers to the Coordinator",
            "record failures and lessons as reviewable proposals; never self-grant authority or silently alter production",
        ],
        "handoff_contract": {
            "required_fields": [
                "work_order_id", "requesting_ai_id", "assigned_ai_id", "objective",
                "scope", "constraints", "dependencies", "required_capabilities",
                "expected_outputs", "acceptance_criteria", "evidence_refs", "status",
            ],
            "duplicate_control": "idempotency_key_and_active_work_order_check",
            "completion_rule": "verified_evidence_and_acceptance_criteria",
        },
        "test_focus": [
            "role-specific correctness",
            "capability and authority boundaries",
            "normal, edge, failure and recovery scenarios",
            "handoff and duplicate-work behavior",
            "evidence quality and uncertainty reporting",
        ],
        "lifecycle_state": "draft_needs_validation",
        "model_weight_training": False,
        "source_code_modified": False,
        "execution_authorized": False,
        "deployment_authorized": False,
    }


def persist_logic_profile(ai: dict[str, Any]) -> dict:
    """Store or update one profile in PostgreSQL without changing agent source."""
    import database

    profile = build_logic_profile(ai)
    database.initialize_once()
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS greenco_ai_logic_profiles (
                ai_id VARCHAR(80) PRIMARY KEY,
                schema_version VARCHAR(80) NOT NULL,
                logic_specialization VARCHAR(40) NOT NULL,
                profile JSONB NOT NULL,
                profile_sha256 VARCHAR(64) NOT NULL,
                lifecycle_state VARCHAR(40) NOT NULL DEFAULT 'draft_needs_validation',
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("""
            INSERT INTO greenco_ai_logic_profiles
                (ai_id, schema_version, logic_specialization, profile, profile_sha256, lifecycle_state)
            VALUES (%s, %s, %s, %s::jsonb, %s, %s)
            ON CONFLICT (ai_id) DO UPDATE SET
                schema_version=EXCLUDED.schema_version,
                logic_specialization=EXCLUDED.logic_specialization,
                profile=EXCLUDED.profile,
                lifecycle_state=CASE
                    WHEN greenco_ai_logic_profiles.profile_sha256=EXCLUDED.profile_sha256
                    THEN greenco_ai_logic_profiles.lifecycle_state
                    ELSE 'draft_needs_validation'
                END,
                profile_sha256=EXCLUDED.profile_sha256,
                updated_at=NOW()
        """, (
            profile["ai_id"], VERSION, profile["logic_specialization"],
            json.dumps(profile),
            hashlib.sha256(json.dumps(profile, sort_keys=True).encode("utf-8")).hexdigest(),
            profile["lifecycle_state"],
        ))
    return {
        "status": "profile_stored",
        "ai_id": profile["ai_id"],
        "logic_specialization": profile["logic_specialization"],
        "schema_version": VERSION,
        "lifecycle_state": profile["lifecycle_state"],
        "validated": False,
        "source_code_modified": False,
    }
