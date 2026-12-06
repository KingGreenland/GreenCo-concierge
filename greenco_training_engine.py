"""GreenCo conversation training/evaluation utilities.

Training is intentionally offline and review-gated. User conversations are not
silently harvested. Approved examples must be non-sensitive, reviewed, and
explicitly supplied by a project maintainer.
"""
from __future__ import annotations
from collections import Counter
from dataclasses import dataclass
from typing import Iterable
import greenco_conversation_ai as conversation_ai

ALLOWED_INTENTS = set(conversation_ai.RESPONSES) | {"navigation"}
MAX_EXAMPLE_CHARS = 500

@dataclass(frozen=True)
class TrainingResult:
    accepted: bool
    reason: str
    examples_total: int
    model_version: str

def validate_example(intent: str, text: str, *, reviewed: bool, non_sensitive: bool) -> str | None:
    if not reviewed:
        return "human_review_required"
    if not non_sensitive:
        return "sensitive_or_private_content_excluded"
    if intent not in ALLOWED_INTENTS:
        return "intent_not_in_allowlist"
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_EXAMPLE_CHARS:
        return "invalid_example_text"
    return None

def train_approved_examples(examples: Iterable[dict], *, maintainer_approved: bool = False) -> TrainingResult:
    if not maintainer_approved:
        return TrainingResult(False, "maintainer_approval_required",
                              conversation_ai.MODEL.trained_examples, conversation_ai.VERSION)
    clean = []
    for item in examples:
        if not isinstance(item, dict):
            continue
        reason = validate_example(item.get("intent"), item.get("text"),
                                  reviewed=item.get("reviewed") is True,
                                  non_sensitive=item.get("non_sensitive") is True)
        if reason is None:
            clean.append((item["intent"], item["text"].strip()))
    if not clean:
        return TrainingResult(False, "no_approved_examples",
                              conversation_ai.MODEL.trained_examples, conversation_ai.VERSION)
    # Build a fresh model first; swap only after a valid training pass.
    replacement = conversation_ai.NaiveBayesIntentModel().fit(
        list(conversation_ai.BASE_TRAINING_EXAMPLES) + clean
    )
    conversation_ai.MODEL = replacement
    return TrainingResult(True, "approved_examples_added_in_process",
                          replacement.trained_examples, conversation_ai.VERSION)

def evaluate_classifier(examples: Iterable[tuple[str, str]]) -> dict:
    rows = list(examples)
    if not rows:
        return {"examples": 0, "accuracy": 0.0, "per_intent": {}}
    counts, correct = Counter(), Counter()
    for expected, text in rows:
        result = conversation_ai.MODEL.classify(text)
        counts[expected] += 1
        if result.intent == expected:
            correct[expected] += 1
    total = len(rows)
    return {
        "examples": total,
        "accuracy": round(sum(correct.values()) / total, 4),
        "per_intent": {label: round(correct[label] / count, 4)
                       for label, count in sorted(counts.items())},
    }
