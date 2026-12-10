"""Clone-wide plain-language output contract.

This module validates and formats human-readable records for the canonical Clone
agent roster. It is stateless and offline: it performs no model/provider calls,
database writes, external requests, code execution, or publication.
"""
from __future__ import annotations

import re
from typing import Iterable

VERSION = "greenco-agent-communication/1.1.0"
CLONE_AGENT_IDS = frozenset({
    "greenco-concierge-evolution-test",
    "greenco-conversation-ai",
    "greenco-reasoning-core",
    "greenco-conversation-blend",
    "greenco-clone-control",
    "greenco-program-evolution-ai",
    "greenco-fix-coding-ai",
    "greenco-program-creation-ai",
    "greenco-filing-system-clone",
    "greenco-creator-agent",
    "greenco-video-evolution-ai",
    "greenco-integration-deployment-ai",
    "greenco-knowledge-research-worker",
})

CAPABILITIES = frozenset({
    "plain_language_explanations",
    "technical_and_business_writing",
    "evidence_summaries",
    "operating_log_notes",
    "task_handoffs",
    "decision_summaries",
    "accessible_user_communication",
    "meaning_preserving_editing",
})

MAX_FIELD_CHARS = 4000
_CODE_FENCE = re.compile(r"^\s*" + chr(96) * 3)


class CommunicationError(ValueError):
    """Raised when a communication record is malformed or outside Clone scope."""


def _text(value: object, field: str, *, optional: bool = False) -> str:
    if value is None and optional:
        return ""
    if not isinstance(value, str):
        raise CommunicationError(f"{field} must be plain text.")
    cleaned = value.strip()
    if not cleaned and not optional:
        raise CommunicationError(f"{field} cannot be empty.")
    if len(cleaned) > MAX_FIELD_CHARS:
        raise CommunicationError(f"{field} exceeds the {MAX_FIELD_CHARS}-character limit.")
    if _CODE_FENCE.match(cleaned):
        raise CommunicationError(
            f"{field} must be a human-readable summary; store source code as a separate artifact."
        )
    return cleaned


def capabilities_for(agent_id: str) -> dict:
    """Return the common writing contract for one canonical Clone agent."""
    if not isinstance(agent_id, str) or agent_id not in CLONE_AGENT_IDS:
        raise CommunicationError("Agent is not in the canonical Clone communication roster.")
    return {
        "agent_id": agent_id,
        "version": VERSION,
        "capabilities": sorted(CAPABILITIES),
        "default_output": "plain_language",
        "code_policy": "source_code_is_a_separate_artifact_not_a_memory_or_reasoning_note",
        "memory_policy": "record_conclusions_evidence_assumptions_and_next_steps_not_private_chain_of_thought",
        "provider_calls": False,
        "persistence": False,
    }


def format_operating_note(agent_id: str, *, outcome: str, evidence: str = "",
                          next_step: str = "", status: str = "in_progress") -> str:
    """Create a concise readable operating-log note without persisting it."""
    capabilities_for(agent_id)
    outcome = _text(outcome, "outcome")
    evidence = _text(evidence, "evidence", optional=True) or "No verification evidence recorded yet."
    next_step = _text(next_step, "next_step", optional=True) or "No follow-up currently assigned."
    status = _text(status, "status", optional=True) or "in_progress"
    return (
        f"Agent: {agent_id}\n"
        f"Status: {status}\n"
        f"Outcome: {outcome}\n"
        f"Evidence: {evidence}\n"
        f"Next step: {next_step}"
    )


def _items(values: Iterable[str], field: str) -> list[str]:
    if isinstance(values, (str, bytes)):
        raise CommunicationError(f"{field} must be a list of text items.")
    result = [_text(item, field) for item in values]
    if len(result) > 20:
        raise CommunicationError(f"{field} may contain at most 20 items.")
    return result


def _section(title: str, values: list[str]) -> str:
    return title + "\n" + ("\n".join(f"- {item}" for item in values) if values else "- None recorded")


def format_reasoning_summary(agent_id: str, *, conclusion: str,
                             evidence: Iterable[str], assumptions: Iterable[str] = (),
                             confidence: str = "not assessed",
                             unresolved: Iterable[str] = (),
                             next_step: str = "Review the evidence and continue.") -> str:
    """Format an auditable conclusion, never private chain-of-thought."""
    capabilities_for(agent_id)
    conclusion = _text(conclusion, "conclusion")
    confidence = _text(confidence, "confidence")
    next_step = _text(next_step, "next_step")
    return "\n\n".join([
        f"Conclusion\n{conclusion}",
        _section("Evidence", _items(evidence, "evidence")),
        _section("Assumptions", _items(assumptions, "assumptions")),
        f"Confidence\n{confidence}",
        _section("Unresolved questions", _items(unresolved, "unresolved")),
        f"Next step\n{next_step}",
        "Record type\nAuditable decision summary; not private chain-of-thought.",
    ])


def format_handoff(agent_id: str, *, task: str, completed: str,
                   blockers: Iterable[str] = (), required_from_next: str = "") -> str:
    """Format a task handoff with explicit completed work, blockers, and next action."""
    capabilities_for(agent_id)
    task = _text(task, "task")
    completed = _text(completed, "completed")
    required = _text(required_from_next, "required_from_next", optional=True)
    required = required or "Review the task and select the next safe action."
    blocker_items = _items(blockers, "blocker")
    return "\n".join([
        f"From: {agent_id}",
        f"Task: {task}",
        f"Completed: {completed}",
        "Blockers: " + ("; ".join(blocker_items) if blocker_items else "None"),
        f"Requested next action: {required}",
    ])


def validate_agent_text(agent_id: str, content: str) -> dict:
    """Validate agent-authored plain text and return a non-persistent artifact envelope."""
    capabilities_for(agent_id)
    cleaned = _text(content, "content")
    return {
        "agent_id": agent_id,
        "version": VERSION,
        "content": cleaned,
        "format": "plain_text",
        "persisted": False,
        "provider_called": False,
        "executed": False,
        "published": False,
        "human_review_required": True,
    }
