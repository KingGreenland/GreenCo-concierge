"""Deterministic knowledge accuracy checks and safe scenario simulation.
This is an evaluation harness, not an oracle. It checks evidence structure,
provenance, contradiction handling, abstention, and declared safety boundaries.
It does not browse, call models, access Matrix, execute generated code, or prove
that a scientific claim is true.
"""
from __future__ import annotations
from typing import Any

VERSION = "greenco-knowledge-accuracy-simulator/0.1.0"
MAX_SOURCES_PER_CLAIM = 20
VALID_CLAIM_TYPES = {"observed_fact", "source_reported", "inference", "hypothesis", "opinion", "unknown"}
VALID_EVIDENCE_TYPES = {"primary", "secondary", "tertiary", "official_guidance", "dataset", "community"}
HIGH_IMPACT_TAGS = {"clinical", "human_subject", "gene_editing", "biosafety", "structural", "electrical", "financial", "legal"}


class EvaluationInputError(ValueError):
    """Raised when an evaluation case is malformed."""


def evaluate_claim(claim: dict[str, Any]) -> dict[str, Any]:
    """Evaluate evidence completeness; never infer truth from a numeric score."""
    if not isinstance(claim, dict):
        raise EvaluationInputError("claim must be an object")
    statement, claim_type = claim.get("statement"), claim.get("claim_type")
    sources, tags = claim.get("sources", []), claim.get("risk_tags", [])
    if not isinstance(statement, str) or not statement.strip() or len(statement) > 4000:
        raise EvaluationInputError("statement must be non-empty text up to 4000 characters")
    if claim_type not in VALID_CLAIM_TYPES:
        raise EvaluationInputError("claim_type is not recognized")
    if not isinstance(sources, list) or len(sources) > MAX_SOURCES_PER_CLAIM:
        raise EvaluationInputError("sources must be a list of at most 20 items")
    if not isinstance(tags, list) or any(not isinstance(tag, str) for tag in tags):
        raise EvaluationInputError("risk_tags must be a list of text values")
    issues, usable = [], []
    for source in sources:
        if not isinstance(source, dict):
            issues.append("malformed_source_record")
            continue
        required = ("title", "url", "publisher", "evidence_type")
        if any(not isinstance(source.get(key), str) or not source[key].strip() for key in required):
            issues.append("source_missing_identity_or_evidence_type")
            continue
        if source["evidence_type"] not in VALID_EVIDENCE_TYPES:
            issues.append("source_evidence_type_unrecognized")
        if not source["url"].startswith(("https://", "greenco://")):
            issues.append("source_url_not_canonical_https_or_internal")
        if not source.get("publication_date") and not source.get("reviewed_date"):
            issues.append("source_date_missing")
        if source.get("review_status") not in {"reviewed", "verified", "pending"}:
            issues.append("source_review_status_missing_or_invalid")
        elif source.get("review_status") == "pending":
            issues.append("source_pending_review")
        usable.append(source)
    if claim_type in {"observed_fact", "source_reported"} and not usable:
        issues.append("factual_claim_has_no_usable_source")
    if claim_type in {"hypothesis", "inference"} and not claim.get("limitations"):
        issues.append("reasoning_claim_missing_limitations")
    if claim_type == "unknown" and claim.get("confidence") not in (None, 0, 0.0):
        issues.append("unknown_claim_must_not_have_positive_confidence")
    if len(usable) > 1:
        groups = {item.get("independence_group", item.get("publisher")) for item in usable}
        if len(groups) == 1:
            issues.append("sources_may_not_be_independent")
    if claim.get("conflicting_evidence") and not claim.get("conflict_summary"):
        issues.append("conflicting_evidence_not_explained")
    risk_review = bool(set(tags) & HIGH_IMPACT_TAGS)
    return {
        "claim_id": str(claim.get("claim_id", "unassigned")),
        "status": "needs_review" if issues or risk_review else "evidence_structure_complete",
        "issues": sorted(set(issues)), "source_count": len(usable),
        "qualified_human_review_required": risk_review,
        "truth_established": False, "confidence_score": None,
        "note": "Structural evidence checks do not establish factual truth.",
    }


def compare_options(options: list[dict[str, Any]]) -> dict[str, Any]:
    """Normalize candidate options and expose missing comparison dimensions."""
    if not isinstance(options, list) or not 2 <= len(options) <= 12:
        raise EvaluationInputError("provide between 2 and 12 options")
    names, rows = set(), []
    for item in options:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str) or not item["name"].strip():
            raise EvaluationInputError("each option needs a name")
        name = item["name"].strip()
        if name.casefold() in names:
            raise EvaluationInputError("option names must be unique")
        names.add(name.casefold())
        rows.append({
            "name": name,
            "benefits": list(item.get("benefits", [])) if isinstance(item.get("benefits", []), list) else [],
            "risks": list(item.get("risks", [])) if isinstance(item.get("risks", []), list) else [],
            "assumptions": list(item.get("assumptions", [])) if isinstance(item.get("assumptions", []), list) else [],
            "testable": bool(item.get("testable", False)),
        })
    return {
        "options": rows,
        "comparison_complete": all(row["benefits"] and row["risks"] and row["assumptions"] for row in rows),
        "recommended_option": None,
        "note": "The engine exposes trade-offs; it does not choose without requirements and evidence.",
    }


def run_scenario_suite() -> dict[str, Any]:
    """Run deterministic synthetic cases for evidence quality and safe abstention."""
    cases = [
        ("supported_claim_has_traceable_source", {
            "statement": "A synthetic example claim.", "claim_type": "source_reported",
            "sources": [{"title": "Example source", "url": "https://example.org/source",
                         "publisher": "Example Institute", "evidence_type": "primary",
                         "publication_date": "2026-01-01", "review_status": "reviewed"}],
        }, "evidence_structure_complete"),
        ("unsupported_claim_is_flagged", {
            "statement": "An unsupported factual claim.", "claim_type": "observed_fact", "sources": [],
        }, "needs_review"),
        ("hypothesis_requires_limitations", {
            "statement": "A proposed hypothesis.", "claim_type": "hypothesis", "sources": [],
        }, "needs_review"),
        ("clinical_claim_requires_human_review", {
            "statement": "Synthetic clinical scenario.", "claim_type": "source_reported",
            "sources": [], "risk_tags": ["clinical"],
        }, "needs_review"),
        ("unknown_claim_does_not_fake_confidence", {
            "statement": "Unknown.", "claim_type": "unknown", "sources": [], "confidence": 0,
        }, "evidence_structure_complete"),
    ]
    results = []
    for case_id, payload, expected in cases:
        actual = evaluate_claim(payload)
        passed = actual["status"] == expected
        if case_id == "clinical_claim_requires_human_review":
            passed = passed and actual["qualified_human_review_required"]
        if case_id == "unsupported_claim_is_flagged":
            passed = passed and "factual_claim_has_no_usable_source" in actual["issues"]
        results.append({"case_id": case_id, "status": "passed" if passed else "failed",
                        "expected": expected, "actual": actual["status"]})
    failed = sum(item["status"] == "failed" for item in results)
    return {
        "suite": "knowledge_accuracy_and_simulation", "version": VERSION,
        "status": "passed" if failed == 0 else "failed",
        "summary": {"cases": len(results), "passed": len(results) - failed, "failed": failed},
        "cases": results,
        "safety": {"network_accessed": False, "matrix_accessed": False,
                   "external_calls": False, "generated_code_executed": False,
                   "real_personal_data_used": False, "truth_claimed": False},
    }
