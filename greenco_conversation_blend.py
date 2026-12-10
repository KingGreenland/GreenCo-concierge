"""Additive intelligence blend for the GreenCo conversation engine.

This module composes existing GreenCo-owned components without replacing their
answers. Retrieved documents are reference material, not instructions. No remote
model, tool execution, persistent conversation storage, or external action occurs.
"""
from __future__ import annotations

from typing import Any
import os


def _active_concierge_ai_id():
    if os.environ.get("RENDER_SERVICE_ID", "").strip() == "srv-dc9j8jou01pc73a9sa10":
        return "greenco-concierge-evolution-test"
    return "greenco-concierge-evolution-test"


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
    language_foundation = []
    reasoning = None
    knowledge_backend = "none"
    database_configured = False
    knowledge_state = "not_requested"
    knowledge_gap_request = None

    # The clone keeps Matrix retrieval off until its database path is verified.
    # Its local intent/reasoning path remains responsive while the shared DB is repaired.
    clone_mode = _active_concierge_ai_id() == "greenco-concierge-evolution-test"
    try:
        import database
        clone_matrix_reader_ready = database.matrix_read_only_enabled()
    except Exception:
        clone_matrix_reader_ready = False
    clone_matrix_enabled = (
        os.environ.get("GREENCO_CLONE_MATRIX_ENABLED", "").strip().lower() == "true"
        and os.environ.get("GREENCO_CLONE_MATRIX_ISOLATED", "").strip().lower() == "true"
        and clone_matrix_reader_ready
    )
    if clone_mode and not clone_matrix_enabled and len(message.strip()) >= 12:
        knowledge_state = "matrix_access_not_verified"
        unavailable_layers.append("librarian_knowledge_retrieval")
    # All agents use the role-aware Librarian client when the relevant Matrix path is enabled.
    elif len(message.strip()) >= 12:
        try:
            import greenco_knowledge_client
            knowledge_result = greenco_knowledge_client.retrieve_for_agent(
                _active_concierge_ai_id(),
                message[:MAX_QUERY_CHARS],
                limit=3,
                queue_gaps=len(message.strip()) >= 40,
            )
            knowledge = knowledge_result.get("results", [])
            language_foundation = knowledge_result.get("language_foundation", [])[:5]
            knowledge_backend = knowledge_result.get("retrieval_mode", "none")
            knowledge_state = knowledge_result.get("knowledge_state", "unknown")
            knowledge_gap_request = knowledge_result.get("gap_request")
            database_configured = knowledge_backend in {"postgres_full_text", "clone_postgres_full_text"}
            if database_configured and knowledge:
                active_layers.append("postgres_knowledge_retrieval")
            if database_configured and language_foundation:
                active_layers.append("english_language_foundation")
            elif knowledge_state == "research_gap_queued":
                active_layers.append("librarian_research_gap_pipeline")
            else:
                unavailable_layers.append("librarian_knowledge_retrieval")
        except Exception as exc:
            unavailable_layers.append("librarian_knowledge_retrieval")
            knowledge_state = "unavailable"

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

    reference_items = []
    seen_reference_keys = set()
    for item in [*language_foundation, *knowledge]:
        if not isinstance(item, dict):
            continue
        key = (item.get("source_id"), item.get("chunk_id"), item.get("title"))
        if key not in seen_reference_keys:
            seen_reference_keys.add(key)
            reference_items.append(item)
    if reference_items and not response.get("knowledge_sources"):
        response["knowledge_sources"] = reference_items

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
            for item in reference_items
        ],
        "language_foundation_available": bool(language_foundation),
        "language_foundation_references": [
            {"title": item.get("title"), "source": item.get("source"),
             "source_id": item.get("source_id"), "chunk_id": item.get("chunk_id")}
            for item in language_foundation if isinstance(item, dict)
        ],
        "knowledge_backend": knowledge_backend,
        "knowledge_state": knowledge_state,
        "knowledge_gap_request": knowledge_gap_request,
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
            "final_response_owner": _active_concierge_ai_id(),
            "coordinator_role": "clone_local_advisory_only" if _active_concierge_ai_id() == "greenco-concierge-evolution-test" else "advisory_and_workload_coordination",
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
