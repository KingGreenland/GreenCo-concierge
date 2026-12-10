"""Clone-only, in-process message dispatch between Concierge and allowlisted agents.

Messages are bounded, synchronous, non-persistent envelopes. No Master routing,
database writes, provider calls, code execution, or external actions are performed.
"""
from __future__ import annotations

import re
import uuid
from typing import Any

VERSION = "greenco-clone-agent-router/1.0.0"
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
SUPPORTED = frozenset({
    "greenco-conversation-ai",
    "greenco-reasoning-core",
    "greenco-knowledge-research-worker",
})


class AgentMessageError(ValueError):
    pass


def _clone_guard() -> None:
    import os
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


def dispatch_message(*, sender: str, recipient: str, message: str,
                     conversation: Any = None) -> dict:
    """Deliver one request to one supported local agent and return its correlated reply."""
    _clone_guard()
    if sender != "greenco-concierge-evolution-test":
        raise AgentMessageError("sender_not_authorized")
    if recipient not in AGENTS:
        raise AgentMessageError("recipient_not_in_clone_roster")
    if not isinstance(message, str) or not message.strip() or len(message) > MAX_MESSAGE_CHARS:
        raise AgentMessageError("message_must_contain_1_to_1200_characters")
    context = _clean_context(conversation)
    request_id = str(uuid.uuid4())
    base = {
        "protocol": VERSION,
        "request_id": request_id,
        "sender": sender,
        "recipient": recipient,
        "clone_service_id": CLONE_SERVICE_ID,
        "master_routed": False,
        "persistent": False,
    }
    if recipient not in SUPPORTED:
        return {
            **base, "status": "unavailable",
            "reply": "This agent is registered in the Clone roster, but it does not yet expose a verified callable message adapter. No message was delivered.",
            "delivery": "not_delivered",
        }
    if recipient == "greenco-conversation-ai":
        import greenco_conversation_ai
        result = greenco_conversation_ai.respond(message, conversation=context, current_path="/")
        reply = result.get("message") if isinstance(result, dict) else None
        if not isinstance(reply, str) or not reply.strip():
            reply = str(result)[:4000]
        detail = {"agent_result": result}
    elif recipient == "greenco-reasoning-core":
        import greenco_reasoning_core
        result = greenco_reasoning_core.analyze(message, conversation=context)
        reply = result.get("message", "The reasoning core returned no readable summary.")
        detail = {"agent_result": result}
    else:
        import greenco_knowledge_retrieval
        matches = greenco_knowledge_retrieval.search(message, limit=5, max_chars=700)
        reply = ("The Librarian found these matching references:\n" +
                 "\n".join(f"- {item.get('title', 'Untitled')} ({item.get('source', 'source unavailable')})"
                           for item in matches)) if matches else "The Librarian found no matching indexed references."
        detail = {"knowledge_sources": matches}
    return {
        **base, "status": "delivered", "delivery": "local_adapter_invoked",
        "reply": reply[:6000], **detail,
    }
