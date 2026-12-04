"""Context-first, permission-aware concierge navigation.

This module resolves simple intents to approved site destinations. It does not
execute external actions, infer account entitlements, persist conversations, or
call a model provider. Access checks remain server-side at destination routes.
"""
from __future__ import annotations

import re

MAX_MESSAGE = 1200
MAX_TURNS = 6
MAX_TURN_CHARS = 500

ROUTES = {
    "home": {"path": "/", "label": "Community feed", "area": "tier1"},
    "programs": {"path": "/programs", "label": "Program Studio", "area": "tier1"},
    "creators": {"path": "/creator-studio", "label": "Creator Agent and Automation", "area": "tier1"},
    "vendors": {"path": "/vendor-network", "label": "Vendor and creator network", "area": "tier1"},
    "email": {"path": "/email", "label": "Email Studio", "area": "tier1"},
    "member": {"path": "/member", "label": "My Concierge and account", "area": "tier1"},
    "emergency": {"path": "/emergency-call", "label": "Safety and emergency handoff", "area": "tier1"},
    "extensions": {"path": "/extensions", "label": "Extension Manager", "area": "tier1"},
    "operations": {"path": "/business-operations", "label": "Business Operations", "area": "tier1"},
    "bidding": {"path": "/advanced-bidding", "label": "Advanced Bidding", "area": "tier1"},
    "games": {"path": "/game-creator", "label": "Game Creator", "area": "tier1"},
    "products": {"path": "/products", "label": "Products and shopping", "area": "tier1"},
    "funding": {"path": "/funding", "label": "Funding and markets", "area": "tier1"},
    "report": {"path": "/report", "label": "Report a concern", "area": "tier1"},
    "business": {"path": "/business-development", "label": "Business Development", "area": "tier2"},
}

class ConciergeCommandError(ValueError):
    pass


def _clean_text(value, field, maximum):
    if not isinstance(value, str):
        raise ConciergeCommandError(field + " must be text.")
    value = value.strip()
    if not value or len(value) > maximum:
        raise ConciergeCommandError(field + " is empty or too long.")
    return value


def _safe_context(conversation):
    if not isinstance(conversation, list):
        return []
    turns = []
    for item in conversation[-MAX_TURNS:]:
        if not isinstance(item, dict) or item.get("role") not in {"user", "assistant"}:
            continue
        content = item.get("content")
        if isinstance(content, str) and content.strip():
            turns.append({"role": item["role"], "content": content.strip()[:MAX_TURN_CHARS]})
    return turns


def _intent(message):
    text = message.casefold()
    patterns = [
        ("food", r"\b(hungry|food|eat|meal|recipe|restaurant|order food|takeout|take out)\b"),
        ("programs", r"\b(program|app|application|software|code|coding|website|build a tool|create a tool)\b"),
        ("emergency", r"\b(emergency|urgent help|call for help|emergency call)\b"),
        ("email", r"\b(email|mail studio|inbox|send an email)\b"),
        ("member", r"\b(my concierge|my account|member profile|account settings)\b"),
        ("extensions", r"\b(extension manager|extensions|plugins|add-ons)\b"),
        ("operations", r"\b(business operations|plant automation|workflow automation|cad|manufacturing workflow)\b"),
        ("bidding", r"\b(bid|bidding|auction)\b"),
        ("games", r"\b(game|gaming|game creator)\b"),
        ("vendors", r"\b(vendor|supplier|collaborat|developer network|creator network)\b"),
        ("creators", r"\b(creator agent|creator studio|automation|design a product)\b"),
        ("products", r"\b(shop|shopping|products?|buy|purchase|store|marketplace)\b"),
        ("funding", r"\b(funding|invest|investment|market|capital|finance)\b"),
        ("report", r"\b(report|complaint|scam|fraud|abuse|safety concern)\b"),
        ("business", r"\b(business development|start a business|business plan|incubat)\b"),
        ("home", r"\b(feed|community|people|connections|science|news|home)\b"),
    ]
    for intent, pattern in patterns:
        if re.search(pattern, text):
            return intent
    return "unknown"


def resolve_command(message, *, current_path="/", conversation=None, permitted_areas=None):
    """Return one minimal clarification or a validated in-site navigation action."""
    message = _clean_text(message, "message", MAX_MESSAGE)
    if not isinstance(current_path, str) or not current_path.startswith("/") or current_path.startswith("//"):
        current_path = "/"
    turns = _safe_context(conversation)
    # Current wording takes priority. Prior context is used only for short follow-ups,
    # so an old topic cannot override a new request.
    intent = _intent(message)
    follow_up = len(message.split()) <= 8 and bool(re.search(
        r"\b(it|that|this|there|same|continue|go ahead|do that|yes|please)\b",
        message.casefold(),
    ))
    if intent == "unknown" and follow_up:
        prior_user = next((t["content"] for t in reversed(turns) if t["role"] == "user"), "")
        if prior_user:
            intent = _intent(prior_user)
    if intent == "food":
        return {
            "status": "clarification",
            "message": "I can help with a recipe, cooking with what you have, or finding a place to order from. Which would you prefer?",
            "question_count": 1,
            "actions": [],
            "context_used": bool(turns),
        }
    if intent == "unknown":
        return {
            "status": "clarification",
            "message": "What would you like to accomplish? I can take you to the right area and help from there.",
            "question_count": 1,
            "actions": [],
            "context_used": bool(turns),
        }
    target = ROUTES[intent]
    # A client-supplied list is never treated as proof of entitlement.
    # Tier 2 destination independently fails closed in app.py.
    if target["area"] == "tier2":
        return {
            "status": "restricted",
            "message": "Business Development is a protected workspace and is not open until its separate sign-in and security controls are operational.",
            "question_count": 0,
            "actions": [],
            "destination": target["path"],
        }
    return {
        "status": "navigate",
        "message": "I'll take you to " + target["label"] + " and keep helping from there.",
        "question_count": 0,
        "actions": [{"type": "navigate", "path": target["path"], "label": target["label"]}],
        "context_used": bool(turns),
    }


def personalize_result(result, preferences):
    """Apply member-selected communication preferences to supported navigation replies."""
    if not isinstance(result, dict) or not isinstance(preferences, dict) or not preferences:
        return result
    conversation = preferences.get("conversation", {})
    work_style = preferences.get("work_style", {})
    interests = preferences.get("interests", {})
    goals = preferences.get("goals", {})
    if not isinstance(conversation, dict):
        conversation = {}
    if not isinstance(work_style, dict):
        work_style = {}
    if not isinstance(interests, dict):
        interests = {}
    if not isinstance(goals, dict):
        goals = {}
    message = result.get("message")
    if not isinstance(message, str) or not message:
        return result
    tone = conversation.get("tone")
    detail = conversation.get("detail_level")
    fmt = conversation.get("format")
    if tone == "warm":
        message = "Absolutely — " + message
    elif tone == "encouraging":
        message = "You've got this. " + message
    elif tone == "professional":
        message = "Certainly. " + message
    if fmt == "step_by_step" and result.get("status") == "navigate":
        label = (result.get("actions") or [{}])[0].get("label", "the requested area")
        message = "1. Open " + label + ". 2. Continue with your request there."
    elif fmt == "bullets" and result.get("status") == "navigate":
        label = (result.get("actions") or [{}])[0].get("label", "the requested area")
        message = "• Open " + label + "\\n• Continue with your request there."
    if detail == "detailed" and result.get("status") == "navigate":
        message += " Your saved preference is for more detailed guidance; the current navigation preview can only provide these basic directions."
    result["message"] = message
    result["personalization"] = {
        "applied": True,
        "tone": tone or "default",
        "detail_level": detail or "default",
        "format": fmt or "default",
        "planning_style": work_style.get("planning_style", "default"),
        "initiative": work_style.get("initiative", "default"),
        "feedback_style": work_style.get("feedback_style", "default"),
        "humor": conversation.get("humor", "default"),
        "interests": interests.get("topics", []),
        "active_goals": goals.get("active_goals", []),
        "engine_scope": "navigation_response_presentation_only",
    }
    return result
