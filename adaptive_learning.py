"""Consent-bound adaptive learning primitives shared across GreenCo tiers.

This module is deliberately storage- and model-provider-agnostic. It does not
persist raw conversations, train a model, rank real members, or execute actions.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

ALLOWED_SCOPES = {"personal", "shared", "system"}
SENSITIVE_KEYS = {
    "health", "medical", "religion", "politics", "race", "ethnicity",
    "sexual_orientation", "sex_life", "financial_account", "password",
    "precise_location", "private_message", "conversation_text",
}
PERSONAL_CATEGORIES = {
    "interests", "skills", "communication_preferences", "accessibility_preferences",
    "content_preferences", "project_preferences", "device_preferences",
    "device_settings", "collaboration_goals", "community_preferences",
}
SHARED_CATEGORIES = {
    "language_intent_pattern", "accessibility_pattern", "device_intent_pattern",
    "navigation_usability_pattern", "non_sensitive_error_pattern",
}


@dataclass(frozen=True)
class LearningConsent:
    personal_memory: bool = False
    shared_improvement: bool = False
    profile_discovery: bool = False
    social_matching: bool = False


@dataclass(frozen=True)
class LearningCandidate:
    scope: str
    category: str
    key: str
    value: Any
    source: str
    confidence: float
    explicit: bool = False


@dataclass
class LearningDecision:
    accepted: bool
    scope: str | None
    reason: str
    candidate: LearningCandidate | None = None


def _is_sensitive(candidate: LearningCandidate) -> bool:
    tokens = {candidate.category.casefold(), candidate.key.casefold()}
    return any(any(secret in token for secret in SENSITIVE_KEYS) for token in tokens)


def evaluate_learning(candidate: LearningCandidate, consent: LearningConsent) -> LearningDecision:
    """Allow only bounded, consented, non-sensitive preference/pattern updates."""
    if candidate.scope not in ALLOWED_SCOPES:
        return LearningDecision(False, None, "unknown_scope")
    if not candidate.key.strip() or len(candidate.key) > 80:
        return LearningDecision(False, None, "invalid_key")
    if not 0.0 <= candidate.confidence <= 1.0:
        return LearningDecision(False, None, "invalid_confidence")
    if _is_sensitive(candidate):
        return LearningDecision(False, None, "sensitive_data_excluded")
    if candidate.source in {"private_message", "background_audio", "overheard_speech", "raw_conversation"}:
        return LearningDecision(False, None, "private_or_unaddressed_content_excluded")

    if candidate.scope == "personal":
        if not consent.personal_memory:
            return LearningDecision(False, None, "personal_memory_not_enabled")
        if candidate.category not in PERSONAL_CATEGORIES:
            return LearningDecision(False, None, "category_not_allowed")
        if not candidate.explicit:
            return LearningDecision(False, None, "personal_preference_requires_explicit_signal")
        return LearningDecision(True, "personal", "consented_personal_preference", candidate)

    if candidate.scope == "shared":
        if not consent.shared_improvement:
            return LearningDecision(False, None, "shared_improvement_not_enabled")
        if candidate.category not in SHARED_CATEGORIES:
            return LearningDecision(False, None, "category_not_allowed")
        if candidate.source != "derived_non_content_signal":
            return LearningDecision(False, None, "shared_learning_requires_minimized_signal")
        return LearningDecision(True, "shared", "consented_non_sensitive_pattern", candidate)

    return LearningDecision(False, None, "system_changes_require_governed_release")


def classify_social_intent(message: str, addressed_to_concierge: bool = True) -> dict:
    """Classify social-network requests without inferring sensitive traits."""
    if not isinstance(message, str) or not message.strip() or len(message) > 2000:
        return {"intent": "invalid", "confidence": 0.0, "action": "none"}
    if not addressed_to_concierge:
        return {"intent": "not_addressed_to_concierge", "confidence": 1.0, "action": "none"}

    text = message.casefold()
    rules = (
        ("find_people", ("meet people", "make friends", "find a friend", "someone to talk", "talk to someone")),
        ("discover_groups", ("find a group", "join a group", "community about", "people interested in")),
        ("collaborate", ("collaborate", "looking for a partner", "work with someone", "find a teammate")),
        ("share_content", ("post this", "share this", "publish this")),
        ("discover_jobs", ("find a job", "looking for work", "find a project", "hire someone")),
        ("discover_products", ("find a product", "shop for", "buy from a member")),
    )
    for intent, phrases in rules:
        if any(phrase in text for phrase in phrases):
            return {"intent": intent, "confidence": 0.82, "action": "prepare_authorized_workspace"}
    return {"intent": "conversation_or_unknown", "confidence": 0.45, "action": "none"}


def build_social_match_constraints(
    *, discoverable: bool, matching_opt_in: bool, interests: list[str],
    skills: list[str], goals: list[str], communication_preferences: list[str],
) -> dict:
    """Build transparent, user-controlled match filters; never a psychological score."""
    if not discoverable or not matching_opt_in:
        return {"enabled": False, "reason": "member_has_not_opted_in", "filters": {}}
    clean = lambda values: sorted({v.strip()[:80] for v in values if isinstance(v, str) and v.strip()})[:30]
    return {
        "enabled": True,
        "reason": "member_opted_in",
        "filters": {
            "shared_interests": clean(interests),
            "complementary_skills": clean(skills),
            "shared_goals": clean(goals),
            "communication_preferences": clean(communication_preferences),
        },
        "score_label": "transparent preference overlap; not a psychological assessment",
        "requires_mutual_consent_before_introduction": True,
    }


def governed_evolution_gate(*, tests_passed: bool, security_review_passed: bool,
                            privacy_review_passed: bool, rollback_verified: bool,
                            owner_approved: bool, changes_permissions_or_finance: bool = False) -> dict:
    """System-wide model/code evolution remains a separate, human-governed release."""
    checks = {
        "tests_passed": tests_passed,
        "security_review_passed": security_review_passed,
        "privacy_review_passed": privacy_review_passed,
        "rollback_verified": rollback_verified,
        "owner_approved": owner_approved,
        "no_permission_or_financial_boundary_change": not changes_permissions_or_finance,
    }
    return {"eligible": all(checks.values()), "checks": checks,
            "execution": "proposal_only" if not all(checks.values()) else "staged_release_requires_deployment_pipeline"}
