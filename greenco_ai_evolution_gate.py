"""Evidence gate for declaring a registered GreenCo AI evolved.

A curriculum assignment or clean syntax check alone is never enough. The gate
requires source, curriculum, domain-logic, unit, integration and regression
evidence before an agent can be marked evolved.
"""
from __future__ import annotations

REQUIRED_EVIDENCE = (
    "source_review_passed",
    "curriculum_completed",
    "domain_logic_validated",
    "unit_tests_passed",
    "integration_tests_passed",
    "regression_tests_passed",
    "security_review_passed",
    "open_critical_findings_zero",
)


def evaluate_evolution_completion(evidence: dict) -> dict:
    """Return a conservative, auditable completion decision for one AI."""
    if not isinstance(evidence, dict):
        raise TypeError("evolution evidence must be an object")
    missing = [
        key for key in REQUIRED_EVIDENCE
        if evidence.get(key) is not True
    ]
    test_counts = evidence.get("test_counts")
    if not isinstance(test_counts, dict):
        missing.append("test_counts")
    else:
        for key in ("unit", "integration", "regression"):
            value = test_counts.get(key)
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                missing.append("test_counts." + key)

    passed = not missing
    completed_checks = len(REQUIRED_EVIDENCE) - sum(
        key in missing for key in REQUIRED_EVIDENCE
    )
    if "test_counts" not in missing and not any(
        item.startswith("test_counts.") for item in missing
    ):
        completed_checks += 1
    total_checks = len(REQUIRED_EVIDENCE) + 1
    return {
        "status": "evolved" if passed else "incomplete",
        "evolved": passed,
        "completion_percent": round(100 * completed_checks / total_checks, 1),
        "required_evidence": list(REQUIRED_EVIDENCE),
        "missing_evidence": sorted(set(missing)),
        "model_weight_training_claimed": False,
        "source_changes_authorized": False,
        "deployment_authorized": False,
        "policy": (
            "Only independently recorded passing evidence can satisfy a gate. "
            "Missing evidence means incomplete, never implicitly evolved."
        ),
    }
