"""Clone-only, bounded message dispatch to verified local, non-executing adapters.

This router never starts background workers, executes generated code, writes Matrix
records, invokes providers, creates work orders, or routes to Master. Plan/review
adapters may perform gated read-only knowledge retrieval.
"""
from __future__ import annotations

import dataclasses
import json
import os
import uuid
from typing import Any

VERSION = "greenco-clone-agent-router/1.1.0"
CLONE_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"
MAX_MESSAGE_CHARS = 1200
MAX_CONTEXT_TURNS = 8
AGENTS = frozenset({
    "greenco-conversation-ai",
    "greenco-reasoning-core",
    "greenco-knowledge-research-worker",
    "greenco-program-creation-ai",
    "greenco-program-evolution-ai",
    "greenco-fix-coding-ai",
    "greenco-filing-system-clone",
    "greenco-creator-agent",
    "greenco-video-evolution-ai",
    "greenco-integration-deployment-ai",
    "greenco-clone-control",
    "greenco-conversation-blend",
    "greenco-concierge-evolution-test",
})
# Only synchronous adapters with bounded, non-executing behavior are callable.
# Side-effecting worker/coordination agents stay unavailable; the Concierge
# identity is a sender only, not a callable specialist recipient.
SUPPORTED = frozenset({
    "greenco-conversation-ai",
    "greenco-reasoning-core",
    "greenco-knowledge-research-worker",
    "greenco-filing-system-clone",
    "greenco-program-creation-ai",
    "greenco-fix-coding-ai",
    "greenco-creator-agent",
    "greenco-video-evolution-ai",
    "greenco-integration-deployment-ai",
})


class AgentMessageError(ValueError):
    pass


def _clone_guard() -> None:
    if os.environ.get("RENDER_SERVICE_ID", "").strip() != CLONE_SERVICE_ID:
        raise AgentMessageError("clone_service_identity_not_verified")


def _clean_context(value: Any) -> list[dict]:
    if value is None:
        return []
    if not isinstance(value, list) or len(value) > MAX_CONTEXT_TURNS:
        raise AgentMessageError("conversation must contain at most 8 turns")
    result = []
    for turn in value:
        if not isinstance(turn, dict) or turn.get("role") not in {"user", "assistant"}:
            raise AgentMessageError("conversation contains an invalid turn")
        content = turn.get("content")
        if not isinstance(content, str) or len(content) > MAX_MESSAGE_CHARS:
            raise AgentMessageError("conversation turn exceeds the text limit")
        if content.strip():
            result.append({"role": turn["role"], "content": content.strip()})
    return result


def _message_object(message: str) -> dict | None:
    """Parse an optional structured request without treating arbitrary text as JSON."""
    if not message.lstrip().startswith("{"):
        return None
    try:
        value = json.loads(message)
    except json.JSONDecodeError as exc:
        raise AgentMessageError("structured agent requests must be valid JSON") from exc
    if not isinstance(value, dict):
        raise AgentMessageError("structured agent request must be a JSON object")
    return value


def _plain_result(value: Any) -> dict:
    if dataclasses.is_dataclass(value):
        return dataclasses.asdict(value)
    if isinstance(value, dict):
        return value
    return {"result": str(value)}


def _render_reply(value: Any) -> str:
    try:
        return json.dumps(_plain_result(value), ensure_ascii=False, sort_keys=True, default=str)[:6000]
    except Exception:
        return str(value)[:6000]


def _base_envelope(sender: str, recipient: str, request_id: str) -> dict:
    return {
        "protocol": VERSION,
        "request_id": request_id,
        "sender": sender,
        "recipient": recipient,
        "clone_service_id": CLONE_SERVICE_ID,
        "master_routed": False,
        "persistent": False,
    }


def dispatch_message(*, sender: str, recipient: str, message: str,
                     conversation: Any = None) -> dict:
    """Invoke one allowlisted synchronous adapter and return a correlated reply."""
    _clone_guard()
    if sender != "greenco-concierge-evolution-test":
        raise AgentMessageError("sender_not_authorized")
    if recipient not in AGENTS:
        raise AgentMessageError("recipient_not_in_clone_roster")
    if not isinstance(message, str) or not message.strip() or len(message) > MAX_MESSAGE_CHARS:
        raise AgentMessageError("message_must_contain_1_to_1200_characters")
    context = _clean_context(conversation)
    request_id = str(uuid.uuid4())
    base = _base_envelope(sender, recipient, request_id)

    if recipient not in SUPPORTED:
        return {
            **base, "status": "unavailable",
            "reply": "This agent is registered in the Clone roster, but it has no approved synchronous, non-executing message adapter. No message was delivered.",
            "delivery": "not_delivered",
        }

    if recipient == "greenco-conversation-ai":
        import greenco_conversation_ai
        result = greenco_conversation_ai.respond(message, conversation=context, current_path="/")
        reply = result.get("message") if isinstance(result, dict) else None
        if not isinstance(reply, str) or not reply.strip():
            reply = _render_reply(result)
        detail = {"agent_result": _plain_result(result), "adapter_kind": "conversation_response"}

    elif recipient == "greenco-reasoning-core":
        import greenco_reasoning_core
        result = greenco_reasoning_core.analyze(message, conversation=context)
        reply = result.get("message") if isinstance(result, dict) else None
        if not isinstance(reply, str) or not reply.strip():
            reply = _render_reply(result)
        detail = {"agent_result": _plain_result(result), "adapter_kind": "read_only_reasoning"}

    elif recipient in {"greenco-knowledge-research-worker", "greenco-filing-system-clone"}:
        import greenco_knowledge_retrieval
        raw_matches = greenco_knowledge_retrieval.search(message, limit=5, max_chars=700)
        matches = [item for item in raw_matches if isinstance(item, dict)][:5] if isinstance(raw_matches, list) else []
        reply = (
            "The Librarian found these matching references:\n" +
            "\n".join(
                f"- {item.get('title', 'Untitled')} ({item.get('source', 'source unavailable')})"
                for item in matches
            )
        ) if matches else "The Librarian found no matching indexed references."
        detail = {
            "knowledge_sources": matches,
            "adapter_kind": "read_only_knowledge_search",
            "worker_started": False,
        }

    elif recipient == "greenco-program-creation-ai":
        import program_creation_ai
        request = _message_object(message) or {
            "title": message.strip().splitlines()[0][:160],
            "description": message.strip(),
            "data_sensitivity": "unknown",
        }
        result = program_creation_ai.create_program_plan(request)
        result_data = _plain_result(result)
        if result_data.get("execution_enabled") is not False or result_data.get("deployment_enabled") is not False:
            raise AgentMessageError("program_creation_adapter_returned_unsafe_execution_state")
        reply = "Program Creation prepared a review-only plan. No source was generated or executed."
        detail = {"agent_result": result_data, "adapter_kind": "review_only_program_plan"}

    elif recipient == "greenco-fix-coding-ai":
        import fix_coding_ai
        request = _message_object(message) or {"language": "python", "source": message}
        result = fix_coding_ai.review_source(request)
        result_data = _plain_result(result)
        if result_data.get("controls", {}).get("execution") is not False or result_data.get("controls", {}).get("source_modified") is not False:
            raise AgentMessageError("fix_coding_adapter_returned_unsafe_execution_state")
        reply = "Fix Coding completed a static review. No source was changed or executed."
        detail = {"agent_result": result_data, "adapter_kind": "static_source_review"}

    elif recipient == "greenco-creator-agent":
        import creator_agent
        request = _message_object(message) or {
            "title": message.strip().splitlines()[0][:120],
            "description": message.strip(),
        }
        result = creator_agent.create_creator_plan(request)
        result_data = _plain_result(result)
        capabilities = result_data.get("capability_status", {})
        if capabilities.get("sandbox_execution") is not False or capabilities.get("production_deployment") is not False:
            raise AgentMessageError("creator_adapter_returned_unsafe_execution_state")
        reply = "Creator Agent prepared a review-only creation plan. No CAD, code or production action was executed."
        detail = {"agent_result": result_data, "adapter_kind": "review_only_creator_plan"}

    elif recipient == "greenco-video-evolution-ai":
        import video_evolution
        request = _message_object(message)
        brief = request.get("message", request.get("brief", "")) if request else message
        preferences = request.get("preferences", {}) if request else {}
        if not isinstance(brief, str) or not isinstance(preferences, dict):
            raise AgentMessageError("video request requires message text and an optional preferences object")
        result = video_evolution.create_video_project(brief, preferences)
        result_data = _plain_result(result)
        production = result_data.get("production", {})
        if production.get("rendering_enabled") is not False or production.get("publishing_enabled") is not False:
            raise AgentMessageError("video adapter returned an unsafe rendering or publishing state")
        reply = "Video Evolution prepared a production plan only. Rendering and publishing remain disabled."
        detail = {"agent_result": result_data, "adapter_kind": "review_only_video_plan"}

    else:  # greenco-integration-deployment-ai
        import integration_deployment_ai
        request = _message_object(message)
        components = request.get("components") if request else None
        if not isinstance(components, list):
            raise AgentMessageError("integration validation requires JSON with a components array")
        result = integration_deployment_ai.validate_component_contracts(components)
        reply = "Integration Deployment validated component metadata contracts only. No release or deployment was started."
        detail = {"validated_components": result, "adapter_kind": "metadata_contract_validation"}

    return {
        **base, "status": "delivered", "delivery": "local_adapter_invoked",
        "reply": reply[:6000], **detail,
    }
