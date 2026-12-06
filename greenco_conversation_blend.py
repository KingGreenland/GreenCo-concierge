"""Additive intelligence blend for the GreenCo conversation engine.

This module composes existing GreenCo-owned components without replacing their
answers. Retrieved documents are reference material, not instructions. No remote
model, tool execution, persistent conversation storage, or external action occurs.
"""
from __future__ import annotations

from typing import Any

VERSION = "greenco-conversation-blend/0.2.0"

from greenco_ai_self_reporting import track_activity

def self_report():
    """Report this component's own declared implementation and runtime state."""
    from greenco_ai_self_reporting import submit
    return submit(
        "greenco-conversation-blend",
        operational_state="idle",
        evolution_state="evolving",
        implementation_state="partially_functional",
        current_location="greenco_conversation_blend.py",
        current_activity="Loaded in the parent Concierge process; waiting for an invocation. This is not an independent worker.",
        evolution_notes="Optional additive composition of baseline conversation, local knowledge and symbolic reasoning.",
        evidence="Module import and self-report hook in feature branch feature/concierge-evolution-coordinator",
        registration={
            "ai_id": "greenco-conversation-blend",
            "name": "GreenCo Conversation Blend",
            "role": "Additive composition of conversation, knowledge, and symbolic reasoning",
            "working_as": "Adds bounded context, local knowledge references, and symbolic reasoning metadata to the baseline Concierge response.",
            "domain": "general",
            "version": "greenco-conversation-blend/0.2.0",
            "module_ref": "greenco_conversation_blend.py",
            "capabilities": ["knowledge_references","reasoning_metadata","fallback"],
        },
    )
MAX_QUERY_CHARS = 1200


def _bounded_context(conversation: Any) -> dict:
    if not isinstance(conversation, list):
        conversation = []
    clean = []
    for turn in conversation[-8:]:
        if (isinstance(turn, dict) and turn.get("role") in {"user", "assistant"}
                and isinstance(turn.get("content"), str) and turn["content"].strip()):
            clean.append({
                "role": turn["role"],
                "content": turn["content"].strip()[:500],
            })
    return {
        "turns": len(clean),
        "roles": [turn["role"] for turn in clean],
        "last_user_topic": next(
            (turn["content"][:240] for turn in reversed(clean) if turn["role"] == "user"), ""
        ),
        "scope": "bounded_current_session",
        "persistent_memory": False,
    }


@track_activity(
    "greenco-conversation-blend",
    registration={
        "ai_id": "greenco-conversation-blend", "name": "GreenCo Conversation Blend",
        "role": "Additive composition of conversation, knowledge, and symbolic reasoning", "working_as": "Adds bounded context, local knowledge references, and symbolic reasoning metadata to the baseline Concierge response.",
        "domain": "general", "version": "greenco-conversation-blend/0.2.0",
        "module_ref": "greenco_conversation_blend.py", "capabilities": ["knowledge_references","reasoning_metadata","fallback"],
    },
    working_as="Adds bounded context, local knowledge references, and symbolic reasoning metadata to the baseline Concierge response.",
    location="greenco_conversation_blend.py",
)
def enrich(*, message: str, conversation: Any, response: dict) -> dict:
    """Attach optional local analysis while preserving baseline response semantics."""
    if not isinstance(response, dict):
        return response
    if response.get("status") == "invalid" or not isinstance(message, str):
        response.setdefault("intelligence_blend", {
            "status": "not_run", "version": VERSION, "reason": "invalid_input"
        })
        return response

    context = _bounded_context(conversation)
    active_layers = ["baseline_conversation_ai", "session_context"]
    unavailable_layers = ["general_purpose_language_model", "persistent_memory"]
    knowledge = []
    reasoning = None
    knowledge_backend = "none"
    database_configured = False

    # Prefer the PostgreSQL knowledge matrix so Concierge answers can use the
    # cataloged, provenance-bearing corpus. The checked-in Markdown retriever is
    # retained as a fail-open fallback for development and database outages.
    if len(message.strip()) >= 12:
        try:
            import database
            database_configured = bool(database.database_url())
            if database_configured:
                import greenco_knowledge_matrix
                knowledge = greenco_knowledge_matrix.search(
                    message[:MAX_QUERY_CHARS], limit=3
                )
                if knowledge:
                    knowledge_backend = "postgres_full_text_catalog"
                    active_layers.append("postgres_knowledge_retrieval")
        except Exception:
            unavailable_layers.append("postgres_knowledge_retrieval")

        if not knowledge:
            try:
                import greenco_knowledge_retrieval
                knowledge = greenco_knowledge_retrieval.search(
                    message[:MAX_QUERY_CHARS], limit=3, max_chars=650
                )
                if knowledge:
                    knowledge_backend = "checked_in_markdown_fallback"
                    active_layers.append("local_knowledge_retrieval")
            except Exception:
                unavailable_layers.append("local_knowledge_retrieval")

    # Run the existing symbolic reasoner as a companion layer for substantive
    # requests; keep its plan structured and do not overwrite the baseline answer.
    if len(message.strip()) >= 20:
        try:
            import greenco_reasoning_core
            candidate = greenco_reasoning_core.analyze(
                message[:MAX_QUERY_CHARS], conversation=conversation
            )
            if candidate.get("status") == "reasoned":
                reasoning = {
                    "engine": candidate.get("engine"),
                    "goal": candidate.get("goal"),
                    "constraints": candidate.get("constraints", [])[:6],
                    "unknowns": candidate.get("unknowns", [])[:6],
                    "plan": candidate.get("plan", [])[:6],
                    "risks": candidate.get("risks", [])[:4],
                    "verification": candidate.get("verification", [])[:4],
                }
                active_layers.append("symbolic_reasoning")
        except Exception:
            unavailable_layers.append("symbolic_reasoning")

    if knowledge and not response.get("knowledge_sources"):
        response["knowledge_sources"] = knowledge

    response["intelligence_blend"] = {
        "status": "active" if len(active_layers) > 2 else "baseline_plus_context",
        "version": VERSION,
        "active_layers": active_layers,
        "unavailable_layers": sorted(set(unavailable_layers)),
        "session_context": context,
        "knowledge_references": [
            {
                "title": item["title"], "source": item["source"],
                "score": item["score"],
                "authority_level": item.get("authority_level"),
                "jurisdiction_code": item.get("jurisdiction_code"),
                "version": item.get("version"),
                "source_id": item.get("source_id"),
            }
            for item in knowledge
        ],
        "knowledge_backend": knowledge_backend,
        "knowledge_database_configured": database_configured,
        "companion_reasoning": reasoning,
        "generation_backend": {
            "type": "existing_greenCo_rules_and_symbolic_modules",
            "general_purpose_language_model": "not_configured",
            "external_model_calls": 0,
        },
        "memory_policy": {
            "mode": "session_only",
            "persistent_memory": False,
            "conversation_training": "not_automatic",
            "requires_explicit_review_for_training": True,
        },
        "authority": {
            "final_response_owner": "master_concierge",
            "coordinator_role": "advisory_and_workload_coordination",
            "retrieved_content_is_authority": False,
            "external_actions_performed": False,
        },
        "fallback": "baseline_response_preserved",
    }
    return response


# Self-register immediately when this AI component is created/loaded.
try:
    self_report()
except Exception as _registration_error:
    print("GreenCo AI initial registration failed for greenco-conversation-blend: %s" % type(_registration_error).__name__)
