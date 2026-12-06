"""Stable Find Me profiles for the 15 registered GreenCo AI identities.

Capabilities here are descriptive discovery metadata only; they never grant
runtime permissions. The caller must supply authenticated service identity,
tenant scope and an owner-approved channel identifier.
"""
from __future__ import annotations

from find_me.directory import register_agent

PROFILES = {
    "greenco-master-concierge": ("GreenCo Master Concierge", "Master Concierge", "greenco_master_concierge.py", ["intake", "orchestration", "customer_delivery"]),
    "greenco-concierge-evolution-test": ("GreenCo Concierge Evolution Test", "Concierge Evolution / QA", "greenco_concierge_evolution_test.py", ["testing", "evolution_validation", "release_review"]),
    "greenco-conversation-ai": ("GreenCo Conversation AI", "Conversation AI", "greenco_conversation_ai.py", ["intent_interpretation", "conversation_response"]),
    "greenco-reasoning-core": ("GreenCo Reasoning Core", "Reasoning Core", "greenco_reasoning_core.py", ["analysis", "planning", "verification"]),
    "greenco-conversation-blend": ("GreenCo Conversation Blend", "Conversation Blend", "greenco_conversation_blend.py", ["evidence_synthesis", "context_enrichment"]),
    "greenco-coordination-ai": ("GreenCo Coordination AI", "Coordination AI", "coordinator_work_orders.py", ["work_order_planning", "handoff_coordination"]),
    "greenco-master-control": ("GreenCo Master Control", "Master Control", "greenco_master_control.py", ["governance_review", "approval_routing"]),
    "greenco-program-evolution-ai": ("GreenCo Program Evolution AI", "Program Evolution AI", "program_evolution_ai.py", ["runtime_observation", "improvement_proposals"]),
    "greenco-fix-coding-ai": ("GreenCo Fix Coding AI", "Fix Coding AI", "fix_coding_ai.py", ["code_review", "defect_diagnosis"]),
    "greenco-program-creation-ai": ("GreenCo Program Creation AI", "Program Creation AI", "program_creation_ai.py", ["program_planning", "source_generation"]),
    "greenco-librarian": ("GreenCo AI Librarian", "Librarian", "librarian_orchestrator.py", ["knowledge_retrieval", "filing", "provenance"]),
    "greenco-creator-agent": ("GreenCo Creator Agent", "Creator Agent", "creator_agent.py", ["product_design", "specialist_package_creation"]),
    "greenco-business-operations-ai": ("GreenCo Business Operations AI", "Business Operations AI", "business_operations.py", ["business_process_design", "compliance_research", "accounting_controls", "operations_reporting"]),
    "greenco-game-creation-ai": ("GreenCo Game Creation AI", "Game Creation AI", "game_creation.py", ["game_design", "game_architecture", "game_validation", "publishing_readiness"]),
    "greenco-video-evolution-ai": ("GreenCo Video Evolution AI", "Video Evolution AI", "video_worker_client.py", ["video_job_dispatch", "media_workflow"]),
}


def register_known_agent(*, ai_id: str, service_id: str, tenant_scope: str,
                         approved_channel_id: str) -> dict:
    """Register one known AI identity after the runtime authenticates its service."""
    if ai_id not in PROFILES:
        raise ValueError("Unknown GreenCo AI identity; no Find Me profile is registered.")
    name, role, module_ref, capabilities = PROFILES[ai_id]
    return register_agent(
        ai_id=ai_id,
        display_name=name,
        role_name=role,
        module_ref=module_ref,
        service_id=service_id,
        tenant_scope=tenant_scope,
        approved_channel_id=approved_channel_id,
        declared_capabilities=capabilities,
    )
