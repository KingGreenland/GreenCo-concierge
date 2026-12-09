"""Evidence-led component review and evolution planning.

Research is supplied through an injected adapter; this module has no network
access by default. It validates provenance, freshness, corroboration and
compatibility, then emits a reviewable proposal. It never edits, executes,
installs, or deploys a program.
"""
from __future__ import annotations

from datetime import date
from urllib.parse import urlparse
from typing import Any, Callable

SYSTEM_VERSION = "greenco-component-evolution-review/0.1.0"
CONTROL_DOMAINS = (
    "security", "reliability", "compatibility", "maintainability",
    "performance", "accessibility", "observability", "privacy",
    "cost_efficiency",
)
AUTHORITY_WEIGHTS = {
    "government_standard": 1.00,
    "government_advisory": 0.98,
    "recognized_standard": 0.96,
    "peer_reviewed_research": 0.92,
    "maintainer_documentation": 0.86,
    "independent_audit": 0.84,
    "vendor_documentation": 0.72,
    "community_discussion": 0.48,
}

# Trust roots are code-reviewed configuration, not values supplied by a research
# result or an AI proposal. Extend only after independently verifying publisher
# ownership and domain control. Subdomains inherit their registered publisher.
TRUSTED_SOURCE_REGISTRY = {
    "nist.gov": {
        "publisher": "National Institute of Standards and Technology",
        "authorities": ("government_standard", "government_advisory"),
    },
    "cisa.gov": {
        "publisher": "Cybersecurity and Infrastructure Security Agency",
        "authorities": ("government_standard", "government_advisory"),
    },
    "owaspsamm.org": {
        "publisher": "OWASP Foundation",
        "authorities": ("recognized_standard",),
    },
    "ietf.org": {
        "publisher": "Internet Engineering Task Force",
        "authorities": ("recognized_standard",),
    },
    "w3.org": {
        "publisher": "World Wide Web Consortium",
        "authorities": ("recognized_standard",),
    },
    "python.org": {
        "publisher": "Python Software Foundation",
        "authorities": ("maintainer_documentation",),
    },
}
EVIDENCE_STATUSES = ("final", "draft", "advisory", "withdrawn", "superseded")
MAX_EVIDENCE_ITEMS = 100
MAX_CANDIDATES = 50
FRESHNESS_WINDOW_DAYS = 365


class EvolutionReviewError(ValueError):
    """Raised when research evidence or an evolution proposal is malformed."""


def _date(value: Any, field: str) -> date:
    if not isinstance(value, str):
        raise EvolutionReviewError(f"{field} must be an ISO-8601 date.")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise EvolutionReviewError(f"{field} must be an ISO-8601 date.") from exc


def build_research_queries(component_name: str, purpose: str,
                           controls: tuple[str, ...] = CONTROL_DOMAINS) -> list[str]:
    """Create focused search prompts for an external, permissioned research adapter."""
    if not isinstance(component_name, str) or not component_name.strip():
        raise EvolutionReviewError("A component name is required.")
    if not isinstance(purpose, str) or not purpose.strip():
        raise EvolutionReviewError("A component purpose is required.")
    if not controls or any(item not in CONTROL_DOMAINS for item in controls):
        raise EvolutionReviewError("Research controls contain an unknown domain.")
    return [
        f'"{component_name.strip()}" {purpose.strip()} current best practices {control} '
        'official standard guidance release notes'
        for control in controls
    ]


def build_librarian_research_request(profile: dict) -> dict:
    """Prepare a component-specific research intake for the existing Librarian."""
    component = _validate_profile(profile)
    subjects = [
        component["name"],
        component["purpose"],
        " ".join((component["name"], "security reliability compatibility performance")),
        " ".join((component["name"], "official standards maintainer documentation release notes")),
    ]
    objective = (
        "Research the current operating standard for this exact program function. "
        "Prioritize official standards bodies, government guidance, maintainers, "
        "and independently corroborated primary sources. Capture canonical URL, "
        "publisher, title, publication/revision date, current status, jurisdiction, "
        "rights/terms, relevant section, and counter-evidence. Search results are "
        "leads only; do not index or treat claims as verified until source review."
    )
    return {
        "objective": objective,
        "subjects": list(dict.fromkeys(subjects)),
        "requested_by": "greenco-component-evolution-review",
        "source": "specialist_module",
        "requires_approval": False,
        "component_id": component["component_id"],
        "component_version": component["current_version"],
    }


def queue_librarian_research(profile: dict, submit_request: Callable[..., dict]) -> dict:
    """Queue the prepared request through Librarian; this does not perform web search."""
    if not callable(submit_request):
        raise EvolutionReviewError("A trusted Librarian submit_request adapter is required.")
    request = build_librarian_research_request(profile)
    queued = submit_request(
        objective=request["objective"],
        subjects=request["subjects"],
        requested_by=request["requested_by"],
        source=request["source"],
        requires_approval=request["requires_approval"],
    )
    if not isinstance(queued, dict):
        raise EvolutionReviewError("The Librarian adapter returned an invalid queue receipt.")
    receipt_id = queued.get("work_order_id") or queued.get("request_id")
    receipt_status = queued.get("status")
    if (not isinstance(receipt_id, str) or not receipt_id.strip()
            or receipt_status not in ("queued", "accepted")):
        raise EvolutionReviewError(
            "The Librarian queue receipt must include a request ID and queued/accepted status."
        )
    return {
        "component_id": request["component_id"],
        "component_version": request["component_version"],
        "librarian_request": queued,
        "search_performed": False,
        "evidence_verified": False,
        "next_stage": "librarian_research_adapter_or_human_source_review",
    }


def _validate_evidence(evidence: list[dict], as_of: date) -> list[dict]:
    if not isinstance(evidence, list) or len(evidence) > MAX_EVIDENCE_ITEMS:
        raise EvolutionReviewError("Evidence must be a list of at most 100 sources.")
    validated = []
    seen = set()
    for item in evidence:
        if not isinstance(item, dict):
            raise EvolutionReviewError("Each evidence item must be an object.")
        source_id = item.get("source_id")
        title = item.get("title")
        url = item.get("url")
        publisher = item.get("publisher")
        control = item.get("control")
        authority = item.get("authority")
        claim = item.get("claim")
        if not isinstance(source_id, str) or not source_id.strip():
            raise EvolutionReviewError("Evidence source IDs must be unique and non-empty.")
        source_id = source_id.strip()
        if source_id in seen:
            raise EvolutionReviewError("Evidence source IDs must be unique and non-empty.")
        if not all(isinstance(v, str) and v.strip() for v in
                   (title, url, publisher, control, authority, claim)):
            raise EvolutionReviewError("Evidence is missing required provenance or claim fields.")
        if any(len(v) > 8000 for v in (title, url, publisher, claim)):
            raise EvolutionReviewError("Evidence text fields exceed the 8,000-character safety limit.")
        if any(ch.isspace() for ch in url):
            raise EvolutionReviewError("Evidence URLs cannot contain whitespace.")
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise EvolutionReviewError("Evidence URLs must be secure HTTPS URLs.")
        host = parsed.hostname.lower().rstrip(".")
        trusted_domain = next(
            (domain for domain in TRUSTED_SOURCE_REGISTRY
             if host == domain or host.endswith("." + domain)),
            None,
        )
        if trusted_domain is None:
            raise EvolutionReviewError(
                "Evidence publisher domain is not in the reviewed trust registry."
            )
        trust_record = TRUSTED_SOURCE_REGISTRY[trusted_domain]
        if publisher.strip().casefold() != trust_record["publisher"].casefold():
            raise EvolutionReviewError(
                "Evidence publisher name does not match the registered domain owner."
            )
        if authority not in AUTHORITY_WEIGHTS or authority not in trust_record["authorities"]:
            raise EvolutionReviewError(
                "Evidence authority class is not authorized for this publisher."
            )
        status = item.get("status", "final")
        if status not in EVIDENCE_STATUSES:
            raise EvolutionReviewError("Evidence status must be final, draft, advisory, withdrawn, or superseded.")
        if control not in CONTROL_DOMAINS:
            raise EvolutionReviewError("Evidence references an unknown control domain.")
        published = _date(item.get("published_at"), "published_at")
        retrieved = _date(item.get("retrieved_at"), "retrieved_at")
        if published > as_of or retrieved > as_of or published > retrieved:
            raise EvolutionReviewError("Evidence dates are inconsistent with the review date.")
        publication_age_days = (as_of - published).days
        retrieval_age_days = (as_of - retrieved).days
        # A standard can remain current for years. Freshness therefore measures
        # how recently the source was checked, while publication age is retained
        # as context and withdrawn/superseded status controls currency.
        freshness = max(0.0, 1.0 - retrieval_age_days / FRESHNESS_WINDOW_DAYS)
        status_weight = 0.0 if status in ("withdrawn", "superseded") else (0.5 if status == "draft" else 1.0)
        weight = AUTHORITY_WEIGHTS[authority] * freshness * status_weight
        validated.append({
            "source_id": source_id,
            "title": title.strip(),
            "url": url,
            "publisher": publisher.strip(),
            "domain": trusted_domain,
            "control": control,
            "status": status,
            "authority": authority,
            "claim": claim.strip(),
            "published_at": published.isoformat(),
            "retrieved_at": retrieved.isoformat(),
            "publication_age_days": publication_age_days,
            "retrieval_age_days": retrieval_age_days,
            "freshness_score": round(freshness, 3),
            "authority_weight": AUTHORITY_WEIGHTS[authority],
            "evidence_weight": round(weight, 3),
        })
        seen.add(source_id)
    return validated


def _validate_profile(profile: dict) -> dict:
    if not isinstance(profile, dict):
        raise EvolutionReviewError("Component profile must be an object.")
    for key in ("component_id", "name", "purpose", "current_version"):
        if not isinstance(profile.get(key), str) or not profile[key].strip():
            raise EvolutionReviewError(f"Component profile requires {key}.")
    metrics = profile.get("current_metrics", {})
    if not isinstance(metrics, dict):
        raise EvolutionReviewError("current_metrics must be an object.")
    clean_metrics = {}
    for domain, score in metrics.items():
        if domain not in CONTROL_DOMAINS or isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 100:
            raise EvolutionReviewError("Current metrics must be numeric scores from 0 to 100.")
        clean_metrics[domain] = float(score)
    return {**profile, "current_metrics": clean_metrics}


def _evolution_candidates(candidates: list[dict], source_ids: set[str]) -> list[dict]:
    if not isinstance(candidates, list) or len(candidates) > MAX_CANDIDATES:
        raise EvolutionReviewError("Evolution candidates must be a list of at most 50.")
    accepted = []
    seen_candidate_ids = set()
    for candidate in candidates:
        if not isinstance(candidate, dict):
            raise EvolutionReviewError("Each evolution candidate must be an object.")
        required = ("candidate_id", "description", "control", "expected_uplift",
                    "estimated_risk", "compatible", "requires_new_program",
                    "test_plan", "rollback_plan", "source_ids")
        if any(key not in candidate for key in required):
            raise EvolutionReviewError("Evolution candidate is missing required fields.")
        candidate_id = candidate["candidate_id"]
        if not isinstance(candidate_id, str) or not candidate_id.strip():
            raise EvolutionReviewError("Evolution candidate ID is required.")
        candidate_id = candidate_id.strip()
        if candidate_id in seen_candidate_ids:
            raise EvolutionReviewError("Evolution candidate IDs must be unique.")
        if candidate["control"] not in CONTROL_DOMAINS:
            raise EvolutionReviewError("Evolution candidate has an unknown control domain.")
        for key in ("expected_uplift", "estimated_risk"):
            value = candidate[key]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 100:
                raise EvolutionReviewError(f"{key} must be between 0 and 100.")
        for key in ("compatible", "requires_new_program"):
            if not isinstance(candidate[key], bool):
                raise EvolutionReviewError(f"{key} must be a boolean.")
        test_plan = candidate["test_plan"]
        if (not isinstance(test_plan, list) or not test_plan
                or any(not isinstance(item, str) or not item.strip() for item in test_plan)):
            raise EvolutionReviewError("Every candidate needs a non-empty test plan of readable steps.")
        if not isinstance(candidate["rollback_plan"], str) or not candidate["rollback_plan"].strip():
            raise EvolutionReviewError("Every candidate needs a non-empty rollback plan.")
        refs = candidate["source_ids"]
        if (not isinstance(refs, list) or not refs
                or any(not isinstance(ref, str) or not ref.strip() for ref in refs)):
            raise EvolutionReviewError("Every candidate must cite known research evidence.")
        normalized_refs = [ref.strip() for ref in refs]
        if any(ref not in source_ids for ref in normalized_refs):
            raise EvolutionReviewError("Every candidate must cite known research evidence.")
        if not isinstance(candidate["description"], str) or not candidate["description"].strip():
            raise EvolutionReviewError("Every candidate needs a description.")
        benefit = float(candidate["expected_uplift"])
        risk = float(candidate["estimated_risk"])
        score = round(benefit - risk * 0.65, 2)
        accepted.append({
            **candidate,
            "candidate_id": candidate_id,
            "test_plan": [item.strip() for item in test_plan],
            "source_ids": sorted(set(normalized_refs)),
            "evolution_score": score,
            "eligible_for_proposal": score > 0,
        })
        seen_candidate_ids.add(candidate_id)
    return sorted(accepted, key=lambda row: (-row["evolution_score"], row["candidate_id"]))


def run_component_review(*, profile: dict, research_adapter: Callable[..., list[dict]],
                         evolver_adapter: Callable[..., dict], as_of: str) -> dict:
    """Run the ordered research -> baseline -> Evolver -> decision workflow.

    Adapters are injected by the host. The function fails closed if either
    adapter is absent or returns an incomplete receipt. It never applies code.
    """
    if not callable(research_adapter) or not callable(evolver_adapter):
        raise EvolutionReviewError("Trusted research and Evolver adapters are required.")
    request = build_librarian_research_request(profile)
    evidence = research_adapter(request)
    if not isinstance(evidence, list):
        raise EvolutionReviewError("The research adapter must return a verified evidence list.")
    baseline = review_component(
        profile=profile, evidence=evidence, evolution_candidates=[], as_of=as_of,
    )
    if baseline["decision"] == "research_required":
        baseline["workflow"] = {
            "research_request_submitted": True,
            "research_adapter_completed": True,
            "evolver_invoked": False,
            "reason": "Insufficient independent current evidence for a reliable baseline.",
        }
        return baseline
    evolver_result = evolver_adapter({
        "profile": baseline["component"],
        "research_baseline": baseline["research"],
        "research_request": request,
        "instruction": (
            "Propose measurable improvements beyond the researched operating standard. "
            "Consider whether to upgrade the existing program or propose a separate program. "
            "Do not write, execute, install, or deploy code."
        ),
    })
    if not isinstance(evolver_result, dict):
        raise EvolutionReviewError("The Evolver adapter returned an invalid result.")
    run_id = evolver_result.get("run_id")
    completed = evolver_result.get("completed")
    candidates = evolver_result.get("candidates")
    if not isinstance(run_id, str) or not run_id.strip() or completed is not True:
        raise EvolutionReviewError("The Evolver adapter must return a completed run ID.")
    if not isinstance(candidates, list):
        raise EvolutionReviewError("The Evolver adapter must return a candidate list.")
    result = review_component(
        profile=profile, evidence=evidence, evolution_candidates=candidates,
        as_of=as_of, evolver_run_id=run_id, evolver_completed=True,
    )
    result["workflow"] = {
        "research_request_submitted": True,
        "research_adapter_completed": True,
        "evolver_invoked": True,
        "evolver_run_id": run_id,
        "evolver_completed": True,
    }
    return result


def review_component(*, profile: dict, evidence: list[dict],
                     evolution_candidates: list[dict], as_of: str,
                     evolver_run_id: str | None = None,
                     evolver_completed: bool = False) -> dict:
    """Compare a program to researched standards and run an evolution proposal pass."""
    review_date = _date(as_of, "as_of")
    component = _validate_profile(profile)
    sources = _validate_evidence(evidence, review_date)
    source_ids = {row["source_id"] for row in sources}
    candidates = _evolution_candidates(evolution_candidates, source_ids)
    source_controls = {row["source_id"]: row["control"] for row in sources}
    for candidate in candidates:
        if not any(source_controls[ref] == candidate["control"] for ref in candidate["source_ids"]):
            raise EvolutionReviewError(
                "Every evolution candidate must cite at least one source for its own control domain."
            )
    if not isinstance(evolver_completed, bool):
        raise EvolutionReviewError("evolver_completed must be a boolean.")
    if evolver_completed and (
        not isinstance(evolver_run_id, str) or not evolver_run_id.strip()
    ):
        raise EvolutionReviewError("A completed Evolver pass requires a run ID.")
    if not evolver_completed and evolver_run_id is not None:
        raise EvolutionReviewError("An incomplete Evolver pass cannot claim a run ID.")

    by_control = {}
    for control in CONTROL_DOMAINS:
        group = [
            row for row in sources
            if row["control"] == control
            and row["status"] not in ("draft", "withdrawn", "superseded")
            and row["evidence_weight"] > 0
        ]
        domains = {row["domain"] for row in group}
        best_weight = max((row["evidence_weight"] for row in group), default=0.0)
        corroboration = min(1.0, len(domains) / 2.0)
        confidence = round(best_weight * corroboration, 3)
        current_score = component["current_metrics"].get(control)
        by_control[control] = {
            "current_score": current_score,
            "source_count": len(group),
            "independent_publisher_domains": len(domains),
            "evidence_confidence": confidence,
            "research_needed": len(domains) < 2,
            "evidence": [row["source_id"] for row in group],
        }

    required_controls = sorted(component["current_metrics"])
    if required_controls:
        missing_controls = [
            control for control in required_controls
            if by_control[control]["independent_publisher_domains"] < 2
        ]
        coverage_complete = not missing_controls
    else:
        coverage_complete = any(
            assessment["independent_publisher_domains"] >= 2
            for assessment in by_control.values()
        )
        missing_controls = [] if coverage_complete else list(CONTROL_DOMAINS)

    supported_candidates = [
        row for row in candidates
        if row["eligible_for_proposal"]
        and by_control[row["control"]]["evidence_confidence"] >= 0.45
    ]
    best = supported_candidates[0] if supported_candidates else None
    if not sources or not coverage_complete:
        decision = "research_required"
        rationale = "Insufficient independent, current evidence for every control required by the component profile."
    elif not evolver_completed:
        decision = "evolver_required"
        rationale = "The research baseline is ready, but the Evolver second pass has not been verified."
    elif best is None:
        decision = "retain_and_monitor"
        rationale = "The completed Evolver pass produced no evidence-supported candidate with a positive benefit-risk score."
    elif best["requires_new_program"] or not best["compatible"]:
        decision = "create_new_program"
        rationale = "The strongest evidence-supported improvement is not safely compatible with the existing program."
    else:
        decision = "upgrade_existing"
        rationale = "The strongest evidence-supported improvement is compatible with the existing program."

    return {
        "system_version": SYSTEM_VERSION,
        "review_id": f'{component["component_id"]}:{component["current_version"]}:{review_date.isoformat()}',
        "component": {
            "component_id": component["component_id"],
            "name": component["name"],
            "purpose": component["purpose"],
            "current_version": component["current_version"],
        },
        "review_date": review_date.isoformat(),
        "research": {
            "source_count": len(sources),
            "independent_publisher_domains": len({row["domain"] for row in sources}),
            "required_controls": required_controls,
            "missing_controls": missing_controls,
            "coverage_complete": coverage_complete,
            "sources": sources,
            "control_assessments": by_control,
        },
        "evolution_pass": {
            "candidate_count": len(candidates),
            "eligible_candidate_count": len(supported_candidates),
            "ranked_candidates": candidates,
            "best_candidate_id": best["candidate_id"] if best else None,
            "second_pass_completed": evolver_completed,
            "evolver_run_id": evolver_run_id,
        },
        "decision": decision,
        "rationale": rationale,
        "proposed_change": best,
        "apply_performed": False,
        "source_code_written": False,
        "execution_performed": False,
        "deployment_performed": False,
        "owner_review_required": True,
        "rollback_required_before_activation": True,
        "safety": {
            "network_access_performed": False,
            "secrets_accessed": False,
            "production_matrix_changed": False,
            "external_side_effects": False,
        },
    }
