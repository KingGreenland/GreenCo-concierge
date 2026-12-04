"""Consent-first conversational flow for human connection discovery.

This module collects only preferences volunteered in the current conversation.
It does not score personality, infer health status, access precise location,
inspect private messages, contact members, or claim that a directory exists.
"""
from __future__ import annotations

import re

MAX_MESSAGE = 1200
MAX_TURNS = 6
MAX_TURN_CHARS = 500

CONNECTION_TERMS = re.compile(
    r"\b(lonely|loneliness|friend|friends|someone to talk|talk to someone|"
    r"meet people|make friends|companionship|people like me|people with similar "
    r"interests|connect with people|social connection)\b",
    re.IGNORECASE,
)

def is_connection_request(message: str) -> bool:
    return isinstance(message, str) and bool(CONNECTION_TERMS.search(message[:MAX_MESSAGE]))


def _history(conversation):
    if not isinstance(conversation, list):
        return []
    safe = []
    for turn in conversation[-MAX_TURNS:]:
        if not isinstance(turn, dict) or turn.get("role") not in {"user", "assistant"}:
            continue
        value = turn.get("content")
        if isinstance(value, str) and value.strip():
            safe.append({"role": turn["role"], "content": value.strip()[:MAX_TURN_CHARS]})
    return safe


def resolve_connection_flow(message: str, conversation=None):
    """Guide one small preference step at a time; never fabricate matches."""
    if not isinstance(message, str) or not message.strip() or len(message) > MAX_MESSAGE:
        raise ValueError("Please enter a short message.")
    turns = _history(conversation)
    prior_user = [t["content"].casefold() for t in turns if t["role"] == "user"]
    all_user = " ".join(prior_user + [message.casefold()])

    # The first response is a permission-based offer, not a diagnosis or label.
    if not any(re.search(r"\b(friendship|conversation|collaboration|shared interests|"
                         r"someone to talk|meet people)\b", x) for x in prior_user):
        return {
            "status": "connection_offer",
            "message": (
                "I can help you look for real people and communities on GreenCo. "
                "Would you prefer a friendly conversation, people with shared interests, "
                "or people to collaborate with? You can also say you'd rather not."
            ),
            "question_count": 1,
            "actions": [],
            "privacy": "Nothing is sent to another member. You choose whether to continue."
        }

    # Location is always user-directed and optional. No GPS or exact address is requested.
    location_choice = None
    if re.search(r"\b(online only|online|anywhere|no location|location doesn't matter)\b", all_user):
        location_choice = "online"
    elif re.search(r"\b(nearby|local|in my area|close to me|same area)\b", all_user):
        location_choice = "local"
    elif re.search(r"\b(either|both|online or local|wherever)\b", all_user):
        location_choice = "either"

    if location_choice is None:
        return {
            "status": "connection_preference",
            "message": (
                "Should I keep suggestions online, focus on a place or region you choose, "
                "or include both? Location is optional; please don't share an exact address."
            ),
            "question_count": 1,
            "actions": [],
            "location_options": ["online", "local", "either", "skip"]
        }

    # Interests are supplied by the member, never inferred from private conversations.
    interests = [t["content"] for t in turns if t["role"] == "user"][-3:]
    return {
        "status": "connection_directory_unavailable",
        "message": (
            "Thanks. I have your preference as " + location_choice + ". "
            "The member directory and mutual-consent introduction system are not active yet, "
            "so I can't honestly show or invent matches today. Your next step can be the "
            "GreenCo community area while we build verified member profiles, opt-in discovery, "
            "and mutual acceptance. You can guide the interests and area you want to share."
        ),
        "question_count": 0,
        "actions": [{"type": "navigate", "path": "/", "label": "GreenCo community"}],
        "connection_preferences": {
            "location_scope": location_choice,
            "interests_volunteered": interests,
            "exact_location_requested": False,
            "member_contacted": False,
            "match_claimed": False
        },
        "privacy": (
            "No exact location, private-message analysis, psychological profile, or automatic "
            "contact is used. Real introductions will require both members to opt in."
        )
    }
