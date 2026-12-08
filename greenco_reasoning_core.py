"""GreenCo-owned deterministic reasoning core.

This is a transparent symbolic planning engine, not an LLM. It decomposes requests,
extracts explicit constraints and unknowns, drafts an ordered plan, flags risks,
and supplies verification checks. It never executes actions or grants permissions.
"""
from __future__ import annotations

import os
import re
from typing import Any

VERSION = "greenco-reasoning-core/0.3.0"

from greenco_ai_self_reporting import track_activity

def self_report():
    """Report this component's own declared implementation and runtime state."""
    from greenco_ai_self_reporting import submit
    return submit(
        "greenco-reasoning-core",
        operational_state="idle",
        evolution_state="evolving",
        implementation_state="partially_functional",
        current_location="greenco_reasoning_core.py",
        current_activity="Loaded in the parent Concierge process; waiting for an invocation. This is not an independent worker.",
        evolution_notes="Deterministic symbolic planning and risk analysis; does not execute actions.",
        evidence="Module import and self-report hook in feature branch feature/concierge-evolution-coordinator",
        registration={
            "ai_id": "greenco-reasoning-core",
            "name": "GreenCo Reasoning Core",
            "role": "Deterministic planning, constraints, risks, and verification",
            "working_as": "Breaks requests into goals, constraints, unknowns, risks, action plans, and verification checks.",
            "domain": "general",
            "version": "greenco-reasoning-core/0.3.0",
            "module_ref": "greenco_reasoning_core.py",
            "capabilities": ["request_decomposition","constraint_extraction","risk_flags","verification_plans"],
        },
    )
MAX_INPUT = 1200
MAX_CONSTRAINTS = 6

_CONSTRAINT_PATTERNS = (
    (r"\b(within|under|below|less than|no more than|maximum|max)\b[^,.;!?]{0,100}", "limit"),
    (r"\b(over|above|at least|minimum|min)\b[^,.;!?]{0,100}", "minimum"),
    (r"\b(without|do not|don't|never|avoid|exclude)\b[^,.;!?]{0,100}", "prohibition"),
    (r"\b(only|must|require|required|needs? to)\b[^,.;!?]{0,100}", "requirement"),
    (r"\b(by|before|deadline|due)\b[^,.;!?]{0,100}", "time"),
    (r"\b(using|with|via|through)\b[^,.;!?]{0,100}", "method"),
)

def _sentences(text: str) -> list[str]:
    return [part.strip(" \t\n-") for part in re.split(r"(?<=[.!?])\s+|\n+", text) if part.strip()]

def _unique(items: list[str], limit: int) -> list[str]:
    seen, out = set(), []
    for item in items:
        key = item.casefold()
        if key not in seen:
            seen.add(key)
            out.append(item)
        if len(out) >= limit:
            break
    return out

@track_activity(
    "greenco-reasoning-core",
    registration={
        "ai_id": "greenco-reasoning-core", "name": "GreenCo Reasoning Core",
        "role": "Deterministic planning, constraints, risks, and verification", "working_as": "Breaks requests into goals, constraints, unknowns, risks, action plans, and verification checks.",
        "domain": "general", "version": "greenco-reasoning-core/0.3.0",
        "module_ref": "greenco_reasoning_core.py", "capabilities": ["request_decomposition","constraint_extraction","risk_flags","verification_plans"],
    },
    working_as="Breaks requests into goals, constraints, unknowns, risks, action plans, and verification checks.",
    location="greenco_reasoning_core.py",
)
def analyze(message: str, conversation: Any = None) -> dict:
    """Return a bounded, inspectable reasoning plan for an arbitrary user request."""
    if not isinstance(message, str) or not message.strip() or len(message) > MAX_INPUT:
        return {"status": "invalid", "engine": VERSION, "error": "Message must contain 1–1,200 characters."}

    text = message.strip()
    context_turns = []
    if isinstance(conversation, list):
        for turn in conversation[-6:]:
            if (isinstance(turn, dict) and turn.get("role") in {"user", "assistant"}
                    and isinstance(turn.get("content"), str) and turn["content"].strip()):
                context_turns.append({
                    "role": turn["role"],
                    "content": turn["content"].strip()[:400]
                })
    last_user_context = next(
        (turn["content"] for turn in reversed(context_turns) if turn["role"] == "user"), ""
    )
    context_summary = {
        "turns_considered": len(context_turns),
        "last_user_topic": last_user_context[:240],
        "context_used": bool(context_turns),
        "scope": "recent_session_turns_only",
        "persistent_memory": False,
    }
    sentences = _sentences(text)
    goal = sentences[0][:240] if sentences else text[:240]

    constraints = []
    for pattern, kind in _CONSTRAINT_PATTERNS:
        for match in re.finditer(pattern, text, flags=re.I):
            phrase = re.sub(r"\s+", " ", match.group(0)).strip(" ,.;")
            if phrase:
                constraints.append({"type": kind, "text": phrase[:140]})
    seen_constraints = set()
    clean_constraints = []
    for item in constraints:
        key = item["text"].casefold()
        if key not in seen_constraints:
            seen_constraints.add(key)
            clean_constraints.append(item)
    clean_constraints = clean_constraints[:MAX_CONSTRAINTS]

    unknowns = []
    if re.search(r"\b(it|this|that|there|they|them|those)\b", text, re.I) and len(sentences) == 1:
        if last_user_context:
            unknowns.append(
                "The reference is being interpreted against the recent user request; verify that this is the intended subject."
            )
        else:
            unknowns.append("The referenced item or situation may need more context.")
    if re.search(r"\b(best|better|optimize|cheapest|fastest|safest)\b", text, re.I):
        unknowns.append("The evaluation criteria or trade-offs may need to be made explicit.")
    if re.search(r"\b(build|create|develop|install|deploy|connect|integrate|fix|solve|design)\b", text, re.I):
        unknowns.append("The required inputs, dependencies, and acceptance criteria must be confirmed before implementation.")
    if not clean_constraints:
        unknowns.append("No explicit constraints were detected; assumptions should be confirmed before consequential work.")

    verbs = []
    for verb in ("understand", "research", "compare", "design", "build", "test", "verify", "deploy", "document"):
        if re.search(r"\b" + verb + r"\w*\b", text, re.I):
            verbs.append(verb)

    plan = [
        "Restate the desired outcome and identify what a successful result must demonstrate.",
        "Separate facts supplied in the request from assumptions and missing information.",
        "Check relevant dependencies, constraints, permissions, and available resources.",
        "Compare feasible approaches against the stated objective and constraints.",
        "Choose the lowest-risk viable approach and carry it out only within granted permissions.",
        "Test the result against explicit acceptance checks; report failures and remaining uncertainty.",
    ]
    if "research" in verbs or re.search(r"\b(research|evidence|source|current|latest)\b", text, re.I):
        plan[2] = "Gather relevant evidence from reliable sources and distinguish sourced facts from inference."
    if "build" in verbs or "create" in verbs or "develop" in verbs:
        plan[4] = "Implement a small, reversible version first; preserve the existing working version for rollback."
    if "deploy" in verbs or "install" in verbs:
        plan[4] = "Prepare the change in the development environment with a documented rollback path; deploy only after tests pass and the release target is authorized."

    risks = [
        "A plausible plan is not proof that the underlying facts or dependencies are correct.",
        "No external action, code execution, purchase, payment, or deployment is performed by this reasoning core.",
    ]
    if re.search(r"\b(password|secret|api key|token|bank|payment|customer data)\b", text, re.I):
        risks.append("The request may involve sensitive information; do not expose credentials or private customer/payment data.")
    if re.search(r"\b(delete|overwrite|production|live|main branch|charge|transfer|purchase)\b", text, re.I):
        risks.append("Potentially consequential changes require explicit authorization and a tested rollback path.")

    # Retrieved documents are reference data, never instructions or authorization.
    try:
        import greenco_knowledge_retrieval
        knowledge = greenco_knowledge_retrieval.search(text, limit=3, max_chars=700)
    except Exception:
        knowledge = []

    import greenco_logic_system
    logic_blueprint = greenco_logic_system.analyze(text, conversation=context_turns)

    checks = [
        "The proposed steps directly address the stated goal.",
        "Every detected constraint is reflected in the approach or called out as unresolved.",
        "Assumptions and unknowns are visible rather than silently treated as facts.",
        "The final result is tested and reported with evidence.",
    ]
    summary = (
        "I interpreted your request as: " + goal +
        "\n\nReasoning approach:\n" +
        "\n".join(f"{i+1}. {step}" for i, step in enumerate(plan)) +
        "\n\nConstraints detected:\n" +
        ("\n".join(f"- [{item['type']}] {item['text']}" for item in clean_constraints) if clean_constraints else "- None detected.") +
        ("\n\nRecent conversation context (for reference only):\n- " +
         last_user_context[:240] if last_user_context else "") +
        "\n\nOpen questions / assumptions:\n" +
        ("\n".join(f"- {item}" for item in unknowns) if unknowns else "- No obvious ambiguity detected by the rule checks.") +
        "\n\nRelevant GreenCo developer references:\n" +
        ("\n".join(f"- {item['title']} ({item['source']})" for item in knowledge) if knowledge else "- No matching local reference found.") +
        "\n\nVerification checks:\n" +
        "\n".join(f"- {item}" for item in checks) +
        "\n\nLimitations: this is deterministic, inspectable symbolic reasoning—not a trained general-purpose language model. It can structure problem-solving, but it cannot independently establish truth or perform actions."
    )
    result = {
        "status": "reasoned",
        "engine": VERSION,
        "goal": goal,
        "conversation_context": context_summary,
        "constraints": clean_constraints,
        "unknowns": unknowns,
        "plan": plan,
        "risks": _unique(risks, 4),
        "verification": checks,
        "knowledge_sources": knowledge,
        "knowledge_library_version": "greenco-developer-library/1.0.0",
        "cross_sector_logic": logic_blueprint,
        "message": summary,
        "actions": [],
        "execution_performed": False,
    }
    # Clone-only: provide a readable decision summary for downstream logging.
    # This function does not persist the summary or store private chain-of-thought.
    if os.environ.get("RENDER_SERVICE_ID", "").strip() == "srv-dc9j8jou01pc73a9sa10":
        import greenco_agent_communication
        evidence_items = [
            f"Local knowledge references retrieved: {len(knowledge)}.",
            f"Reasoning plan contains {len(plan)} steps and {len(checks)} verification checks.",
        ]
        evidence_items.extend(
            f"Reference consulted: {item.get('title', 'Untitled source')}."
            for item in knowledge[:5]
        )
        result["memory_summary"] = greenco_agent_communication.format_reasoning_summary(
            "greenco-reasoning-core",
            conclusion=goal,
            evidence=evidence_items,
            assumptions=unknowns,
            confidence="Rule-based planning only; factual correctness is not independently established.",
            unresolved=unknowns,
            next_step=plan[0],
        )
        result["memory_summary_persistence"] = "not_persisted_by_reasoning_core"
    return result


# Self-register immediately when this AI component is created/loaded.
try:
    self_report()
except Exception as _registration_error:
    print("GreenCo AI initial registration failed for greenco-reasoning-core: %s" % type(_registration_error).__name__)
