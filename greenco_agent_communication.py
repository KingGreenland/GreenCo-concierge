"""Clone-wide writing and human-language communication contract.

This module supplies readable, auditable text structures to the 11 Clone-owned
agents. It is deliberately stateless: durable memory and database writes remain
owned by the verified Clone Matrix adapter, not this helper.
"""
from __future__ import annotations

import re
from typing import Iterable

VERSION = "greenco-agent-communication/1.0.0"

CLONE_AGENT_IDS = frozenset({
    "greenco-concierge-evolution-test",
    "greenco-conversation-ai",
    "greenco-reasoning-core",
    "greenco-conversation-blend",
    "greenco-program-evolution-ai",
    "greenco-fix-coding-ai",
    "greenco-program-creation-ai",
    "greenco-librarian",
    "greenco-creator-agent",
    "greenco-video-evolution-ai",
    "greenco-integration-deployment-ai",
})

CAPABILITIES = frozenset({
    "plain_language_explanations",
    "technical_and_business_writing",
    "human_language_localization",
    "evidence_summaries",
    "operating_log_notes",
    "task_handoffs",
    "decision_summaries",
    "accessible_user_communication",
})

MAX_FIELD_CHARS = 4000
_CODE_FENCE = re.compile(r"^\s*```")


class CommunicationError(ValueError):
    """Raised when a communication record is malformed or out of Clone scope."""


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
            f"{field} must be a human-readable summary; place source code in a separate code artifact."
        )
    return cleaned


def capabilities_for(agent_id: str) -> dict:
    """Return the shared writing/language capability contract for a Clone agent."""
    if agent_id not in CLONE_AGENT_IDS:
        raise CommunicationError("Agent is not in the approved Clone communication roster.")
    return {
        "agent_id": agent_id,
        "version": VERSION,
        "capabilities": sorted(CAPABILITIES),
        "default_output": "plain_language",
        "code_policy": "code_is_a_separate_deliverable_not_a_memory_or_reasoning_note",
        "memory_policy": "store_decision_summaries_evidence_assumptions_and_next_steps_not_private_chain_of_thought",
    }


def format_operating_note(agent_id: str, *, outcome: str, evidence: str,
                          next_step: str, status: str = "in_progress") -> str:
    """Create a concise readable operating-log entry."""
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


def format_reasoning_summary(agent_id: str, *, conclusion: str,
                              evidence: Iterable[str], assumptions: Iterable[str] = (),
                              confidence: str = "not assessed",
                              unresolved: Iterable[str] = (),
                              next_step: str = "Review the evidence and continue.") -> str:
    """Store an auditable conclusion summary, never private chain-of-thought."""
    capabilities_for(agent_id)
    conclusion = _text(conclusion, "conclusion")
    confidence = _text(confidence, "confidence")
    next_step = _text(next_step, "next_step")
    def items(values: Iterable[str], field: str) -> list[str]:
        if isinstance(values, (str, bytes)):
            raise CommunicationError(f"{field} must be a list of text items.")
        result = [_text(item, field) for item in values]
        if len(result) > 20:
            raise CommunicationError(f"{field} may contain at most 20 items.")
        return result
    evidence_items = items(evidence, "evidence")
    assumption_items = items(assumptions, "assumptions")
    unresolved_items = items(unresolved, "unresolved")
    def section(title: str, values: list[str]) -> str:
        return title + "\n" + ("\n".join(f"- {item}" for item in values) if values else "- None recorded")
    return "\n\n".join([
        f"Conclusion\n{conclusion}",
        section("Evidence", evidence_items),
        section("Assumptions", assumption_items),
        f"Confidence\n{confidence}",
        section("Unresolved questions", unresolved_items),
        f"Next step\n{next_step}",
        "Record type\nAuditable decision summary; not private chain-of-thought.",
    ])


def format_handoff(agent_id: str, *, task: str, completed: str,
                   blockers: Iterable[str] = (), required_from_next: str = "") -> str:
    """Write a plain-language handoff with explicit blockers and ownership."""
    capabilities_for(agent_id)
    task = _text(task, "task")
    completed = _text(completed, "completed")
    required = _text(required_from_next, "required_from_next", optional=True) or "Review the task and select the next safe action."
    blocker_items = []
    if isinstance(blockers, (str, bytes)):
        raise CommunicationError("blockers must be a list of text items.")
    for item in blockers:
        blocker_items.append(_text(item, "blocker"))
    if len(blocker_items) > 20:
        raise CommunicationError("blockers may contain at most 20 items.")
    return "\n".join([
        f"From: {agent_id}",
        f"Task: {task}",
        f"Completed: {completed}",
        "Blockers: " + ("; ".join(blocker_items) if blocker_items else "None"),
        f"Requested next action: {required}",
    ])
