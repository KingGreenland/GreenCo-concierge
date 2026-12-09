"""End-to-end, approval-gated software creation and evolution lifecycle.

This module composes the existing Program Creation AI, Fix Coding AI, version
workbench, independent validator/reviewer, and Evolver adapters. It is a
fail-closed orchestration layer: callbacks are explicit dependencies, never
silently substituted with mocks or network access. It does not persist files,
execute code, deploy, spend money, or change production by itself.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from typing import Any, Callable, Mapping

import fix_coding_ai
import program_creation_ai
import program_creation_workbench


class ProgramLifecycleError(ValueError):
    """Raised when a lifecycle request or adapter contract is invalid."""


MAX_REPAIR_ATTEMPTS = 2
MAX_LIFECYCLE_FILES = 80
MAX_LIFECYCLE_SOURCE_CHARS = 1_500_000


def _require_callback(callback: Any, name: str) -> Callable:
    if not callable(callback):
        raise ProgramLifecycleError(name + " adapter is required; lifecycle cannot claim completion.")
    return callback


def _safe_files(files: Any) -> dict[str, str]:
    if not isinstance(files, Mapping) or not files or len(files) > MAX_LIFECYCLE_FILES:
        raise ProgramLifecycleError("Generator must return 1 to 80 project files.")
    result: dict[str, str] = {}
    total = 0
    for path, source in files.items():
        if not isinstance(path, str) or not isinstance(source, str) or not source.strip():
            raise ProgramLifecycleError("Every generated file needs a relative path and non-empty text source.")
        if path in result:
            raise ProgramLifecycleError("Generated project contains duplicate paths.")
        total += len(source)
        if total > MAX_LIFECYCLE_SOURCE_CHARS:
            raise ProgramLifecycleError("Generated project exceeds the aggregate source limit.")
        result[path] = source
    if not any(path.endswith(".py") for path in result):
        raise ProgramLifecycleError("Generated project must include Python source.")
    if not any(path.startswith("tests/") and path.endswith(".py")
               and path.rsplit("/", 1)[-1].startswith("test_") for path in result):
        raise ProgramLifecycleError("Generated project must include a tests/test_*.py regression suite.")
    # The workbench performs authoritative traversal, size, and manifest validation.
    return dict(sorted(result.items()))


def _adapter_result(callback: Callable, name: str, payload: dict) -> dict:
    try:
        result = callback(payload)
    except Exception as exc:
        raise ProgramLifecycleError(name + " adapter failed (" + type(exc).__name__ + ").") from None
    if not isinstance(result, dict):
        raise ProgramLifecycleError(name + " adapter must return an object.")
    return result


def _evidence_digest(files: Mapping[str, str]) -> str:
    canonical = json.dumps(dict(sorted(files.items())), sort_keys=True,
                           separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def run_program_lifecycle(
    payload: dict[str, Any],
    *,
    generator: Callable,
    validator: Callable,
    independent_reviewer: Callable,
    evolver: Callable,
    persist_candidate: Callable,
    max_repair_attempts: int = MAX_REPAIR_ATTEMPTS,
) -> dict:
    """Run create -> inspect -> repair -> validate -> independently review -> evolve.

    Adapter contracts:
      generator(payload) -> {"files": {relative_path: source_text}}
      validator(payload) -> {"passed": bool, "evidence": [non-empty strings], ...}
      independent_reviewer(payload) -> {"approved": bool, "findings": [...]}
      evolver(payload) -> {"completed": True, "accepted": True, "run_id": "..."}
      persist_candidate(payload) -> {"persisted": True, "artifact_id": "..."}

    The generator receives operation="create" initially and operation="repair"
    after static or validation findings. Each retry must return a complete project.
    The function never executes generated source itself; validator must be a
    separately configured isolated test system. A missing or failed stage blocks
    acceptance. Human approval and deployment are always separate.
    """
    generator = _require_callback(generator, "Program generation")
    validator = _require_callback(validator, "Isolated validation")
    independent_reviewer = _require_callback(independent_reviewer, "Independent review")
    evolver = _require_callback(evolver, "Evolver second-pass")
    persist_candidate = _require_callback(persist_candidate, "Durable candidate persistence")
    if not isinstance(payload, dict):
        raise ProgramLifecycleError("A project request object is required.")
    if isinstance(max_repair_attempts, bool) or not isinstance(max_repair_attempts, int) or not 0 <= max_repair_attempts <= MAX_REPAIR_ATTEMPTS:
        raise ProgramLifecycleError("max_repair_attempts must be an integer from zero to two.")

    request = program_creation_ai.build_program_request(payload)
    plan = program_creation_ai.create_program_plan(payload)
    project_id = payload.get("project_id", "greenco-generated-project")
    version = payload.get("initial_version", "0.1.0")
    if not isinstance(project_id, str) or not isinstance(version, str):
        raise ProgramLifecycleError("project_id and initial_version must be text.")
    program_creation_workbench.parse_version(version)

    history = []
    previous_manifest = None
    current_files = None
    static_review = None
    validation = None
    repair_count = 0
    operation = "create"
    repair_findings = []
    candidate_manifest = None

    for attempt in range(max_repair_attempts + 1):
        generated = _adapter_result(generator, "Program generation", {
            "operation": operation,
            "request": request.__dict__ if hasattr(request, "__dict__") else {
                key: getattr(request, key) for key in request.__dataclass_fields__
            },
            "plan": {
                "status": plan.status,
                "phases": list(plan.phases),
                "required_approvals": list(plan.required_approvals),
            },
            "existing_files": current_files or {},
            "findings": repair_findings,
            "repair_attempt": attempt,
            "execution_authorized": False,
            "deployment_authorized": False,
            "provider_processing_approved": payload.get("provider_processing_approved") is True,
            "model_usage_cost_approved": payload.get("model_usage_cost_approved") is True,
        })
        current_files = _safe_files(generated.get("files"))
        static_review = fix_coding_ai.review_project({
            "title": request.title,
            "project_context": request.description[:4000],
            "files": [{"path": path, "source": source} for path, source in current_files.items()],
        })
        manifest_version = version if attempt == 0 else _increment_patch(version, attempt)
        candidate_manifest = program_creation_workbench.create_version_manifest(
            project_id=project_id,
            title=request.title,
            version=manifest_version,
            parent_version=previous_manifest["version"] if previous_manifest else None,
            files=current_files,
            plan={"request": {"category": request.category}},
        )
        history.append({
            "attempt": attempt,
            "operation": operation,
            "manifest": candidate_manifest,
            "static_review_status": static_review["status"],
            "static_finding_count": static_review["finding_count"],
            "source_digest": _evidence_digest(current_files),
        })

        if static_review["repair_required"]:
            repair_findings = static_review["findings"]
            if attempt < max_repair_attempts:
                previous_manifest = candidate_manifest
                operation = "repair"
                repair_count += 1
                continue
            return _blocked_result(
                request, plan, history, "static_review_failed",
                "Static review still reports repair-required findings after the retry limit.",
                repair_count,
            )

        validation = _adapter_result(validator, "Isolated validation", {
            "project_id": project_id,
            "manifest": candidate_manifest,
            "files": current_files,
            "static_review": static_review,
            "test_scope": "isolated_synthetic_only",
            "execution_authorized": False,
            "validator_must_enforce_its_own_owner_approved_sandbox_gate": True,
            "production_access_authorized": False,
            "deployment_authorized": False,
            "sandbox_owner_approved": payload.get("sandbox_owner_approved") is True,
        })
        if validation.get("blocked") is True:
            return _blocked_result(
                request, plan, history, "sandbox_validation_blocked",
                "Isolated validation is blocked by missing approval or sandbox configuration.",
                repair_count, validation=validation,
            )
        evidence = validation.get("evidence")
        passed = validation.get("passed") is True
        if not passed or not isinstance(evidence, list) or not evidence or any(
            not isinstance(item, str) or not item.strip() for item in evidence
        ):
            repair_findings = validation.get("findings", [])
            if not isinstance(repair_findings, list):
                repair_findings = [{"code": "VALIDATION_FAILED", "detail": "Validator failed without structured findings."}]
            if attempt < max_repair_attempts:
                previous_manifest = candidate_manifest
                operation = "repair"
                repair_count += 1
                continue
            return _blocked_result(
                request, plan, history, "isolated_validation_failed",
                "Isolated validation did not pass with recorded evidence.",
                repair_count, validation=validation,
            )
        break

    reviewer = _adapter_result(independent_reviewer, "Independent review", {
        "project_id": project_id,
        "manifest": candidate_manifest,
        "files": current_files,
        "static_review": static_review,
        "validation": validation,
        "author_identity": "program_creation_engine",
        "reviewer_must_be_independent": True,
        "execution_authorized": False,
        "deployment_authorized": False,
    })
    reviewer_id = reviewer.get("reviewer_id")
    if not isinstance(reviewer_id, str) or not reviewer_id.strip() or reviewer_id == "program_creation_engine":
        return _blocked_result(
            request, plan, history, "independent_reviewer_identity_unverified",
            "Reviewer must provide an independently identified reviewer_id distinct from the author.",
            repair_count, validation=validation, reviewer=reviewer,
        )
    if reviewer.get("approved") is not True:
        return _blocked_result(
            request, plan, history, "independent_review_rejected",
            "Independent reviewer did not approve the candidate.",
            repair_count, validation=validation, reviewer=reviewer,
        )

    evolution = _adapter_result(evolver, "Evolver second-pass", {
        "project_id": project_id,
        "manifest": candidate_manifest,
        "files": current_files,
        "validation": validation,
        "independent_review": reviewer,
        "objective": "Identify evidence-supported improvements beyond baseline without weakening requirements.",
        "request": request.__dict__ if hasattr(request, "__dict__") else {},
        "provider_processing_approved": payload.get("provider_processing_approved") is True,
        "model_usage_cost_approved": payload.get("model_usage_cost_approved") is True,
        "data_sensitivity": request.data_sensitivity,
        "execution_authorized": False,
        "deployment_authorized": False,
    })
    if evolution.get("completed") is not True or evolution.get("accepted") is not True or not isinstance(evolution.get("run_id"), str) or not evolution["run_id"].strip():
        return _blocked_result(
            request, plan, history, "evolver_second_pass_incomplete",
            "Evolver did not return a completed, accepted second-pass record.",
            repair_count, validation=validation, reviewer=reviewer, evolution=evolution,
        )

    # An Evolver proposal may produce a new complete code candidate. That
    # candidate is NOT accepted on the strength of the first review: it must
    # pass the same static, isolated-test, and independent-review gates again.
    if evolution.get("upgrade_applied") is True:
        upgraded_files = _safe_files(evolution.get("files"))
        upgraded_static_review = fix_coding_ai.review_project({
            "title": request.title,
            "project_context": request.description[:4000],
            "files": [{"path": path, "source": source} for path, source in upgraded_files.items()],
        })
        if upgraded_static_review.get("repair_required") is True:
            return _blocked_result(
                request, plan, history, "evolution_upgrade_static_review_failed",
                "Evolver-upgraded code introduced static findings; candidate remains blocked.",
                repair_count, validation=validation, reviewer=reviewer, evolution=evolution,
            )
        upgraded_manifest = program_creation_workbench.create_version_manifest(
            project_id=project_id,
            title=request.title,
            version=_increment_patch(candidate_manifest["version"], 1),
            parent_version=candidate_manifest["version"],
            files=upgraded_files,
            plan={"request": {"category": request.category}, "evolution_run_id": evolution["run_id"]},
        )
        upgraded_validation = _adapter_result(validator, "Evolver upgrade isolated validation", {
            "project_id": project_id,
            "manifest": upgraded_manifest,
            "files": upgraded_files,
            "static_review": upgraded_static_review,
            "test_scope": "isolated_synthetic_only",
            "execution_authorized": False,
            "validator_must_enforce_its_own_owner_approved_sandbox_gate": True,
            "production_access_authorized": False,
            "deployment_authorized": False,
            "sandbox_owner_approved": payload.get("sandbox_owner_approved") is True,
            "evolution_run_id": evolution["run_id"],
        })
        upgraded_evidence = upgraded_validation.get("evidence")
        if upgraded_validation.get("blocked") is True or upgraded_validation.get("passed") is not True or not isinstance(upgraded_evidence, list) or not upgraded_evidence or any(
            not isinstance(item, str) or not item.strip() for item in upgraded_evidence
        ):
            return _blocked_result(
                request, plan, history, "evolution_upgrade_validation_failed",
                "Evolver-upgraded code did not pass isolated regression validation with evidence.",
                repair_count, validation=upgraded_validation, reviewer=reviewer, evolution=evolution,
            )
        upgraded_reviewer = _adapter_result(independent_reviewer, "Evolver upgrade independent review", {
            "project_id": project_id,
            "manifest": upgraded_manifest,
            "files": upgraded_files,
            "static_review": upgraded_static_review,
            "validation": upgraded_validation,
            "author_identity": "program_creation_engine",
            "reviewer_must_be_independent": True,
            "previous_review": reviewer,
            "evolution_run_id": evolution["run_id"],
            "execution_authorized": False,
            "deployment_authorized": False,
        })
        upgraded_reviewer_id = upgraded_reviewer.get("reviewer_id")
        if not isinstance(upgraded_reviewer_id, str) or not upgraded_reviewer_id.strip() or upgraded_reviewer_id == "program_creation_engine" or upgraded_reviewer.get("approved") is not True:
            return _blocked_result(
                request, plan, history, "evolution_upgrade_independent_review_failed",
                "Evolver-upgraded code did not receive approval from an independent reviewer.",
                repair_count, validation=upgraded_validation, reviewer=upgraded_reviewer, evolution=evolution,
            )
        history.append({
            "attempt": "evolver_second_pass_upgrade",
            "operation": "evolution_upgrade",
            "manifest": upgraded_manifest,
            "static_review_status": upgraded_static_review["status"],
            "static_finding_count": upgraded_static_review["finding_count"],
            "validation_evidence": upgraded_evidence,
            "independent_reviewer_id": upgraded_reviewer_id,
            "source_digest": _evidence_digest(upgraded_files),
            "evolution_run_id": evolution["run_id"],
        })
        candidate_manifest = upgraded_manifest
        current_files = upgraded_files
        static_review = upgraded_static_review
        validation = upgraded_validation
        reviewer = upgraded_reviewer
        evolution["upgrade_second_layer_verified"] = True
        evolution["upgrade_manifest"] = upgraded_manifest

    persistence = None
    if persist_candidate is not None:
        persisted = _adapter_result(persist_candidate, "Candidate persistence", {
            "project_id": project_id,
            "manifest": candidate_manifest,
            "files": current_files,
            "source_digest": _evidence_digest(current_files),
            "expected_isolated_storage": True,
            "production_write_authorized": False,
            "owner_email": payload.get("owner_email"),
        })
        if persisted.get("persisted") is not True or not isinstance(persisted.get("artifact_id"), str) or not persisted["artifact_id"].strip():
            return _blocked_result(
                request, plan, history, "candidate_persistence_unverified",
                "Candidate persistence was not confirmed with an artifact identifier.",
                repair_count, validation=validation, reviewer=reviewer, evolution=evolution,
            )
        persistence = persisted

    return {
        "kind": "greenco_program_lifecycle",
        "status": "accepted_for_owner_release_review",
        "project_id": project_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "request": request.__dict__ if hasattr(request, "__dict__") else {
            key: getattr(request, key) for key in request.__dataclass_fields__
        },
        "plan": {"status": plan.status, "phases": list(plan.phases)},
        "manifest": candidate_manifest,
        "source_digest": _evidence_digest(current_files),
        "files": current_files,
        "static_review": static_review,
        "validation": validation,
        "independent_review": reviewer,
        "evolution_second_pass": evolution,
        "persistence": persistence,
        "history": history,
        "repair_count": repair_count,
        "controls": {
            "candidate_only": True,
            "isolated_validation_required": True,
            "independent_review_passed": True,
            "evolver_second_pass_passed": True,
            "production_modified": False,
            "deployment_authorized": False,
            "human_release_approval_required": True,
        },
    }


def _increment_patch(initial_version: str, attempt: int) -> str:
    parsed = program_creation_workbench.parse_version(initial_version)
    return f"{parsed.major}.{parsed.minor}.{parsed.patch + attempt}"


def _blocked_result(request, plan, history, status, reason, repair_count,
                    validation=None, reviewer=None, evolution=None) -> dict:
    return {
        "kind": "greenco_program_lifecycle",
        "status": status,
        "reason": reason,
        "request_title": request.title,
        "plan_status": plan.status,
        "history": history,
        "repair_count": repair_count,
        "validation": validation,
        "independent_review": reviewer,
        "evolution_second_pass": evolution,
        "controls": {
            "candidate_only": True,
            "production_modified": False,
            "deployment_authorized": False,
            "human_release_approval_required": True,
            "acceptance_granted": False,
        },
    }



def isolated_project_validator(payload: dict) -> dict:
    """Adapter to the existing deny-all, per-run-approved project sandbox."""
    import sandbox_runner
    try:
        result = sandbox_runner.execute_project(
            payload.get("files"),
            owner_approved=payload.get("sandbox_owner_approved") is True,
        )
    except PermissionError:
        return {"blocked": True, "passed": False, "evidence": [],
                "findings": [{"code": "OWNER_SANDBOX_APPROVAL_REQUIRED"}]}
    except sandbox_runner.SandboxUnavailable:
        return {"blocked": True, "passed": False, "evidence": [],
                "findings": [{"code": "SANDBOX_NOT_CONFIGURED"}]}
    except sandbox_runner.SandboxExecutionError as exc:
        return {"passed": False, "evidence": [],
                "findings": [{"code": "SANDBOX_EXECUTION_ERROR", "detail": str(exc)}]}
    passed = result.get("status") == "passed"
    output = str(result.get("output", ""))[:5000]
    return {
        "passed": passed,
        "evidence": [output or "Isolated project compile and regression suite passed"] if passed else [],
        "findings": [] if passed else [{"code": "PROJECT_TESTS_FAILED", "detail": output or "Sandbox tests did not pass."}],
        "sandbox_id": result.get("sandbox_id"),
        "exit_code": result.get("exit_code"),
        "network_policy": result.get("network_policy"),
        "deployment": "disabled",
    }


def independent_project_reviewer(payload: dict) -> dict:
    """Adapter to the separate, manifest-verifying project reviewer."""
    import program_independent_reviewer
    return program_independent_reviewer.review_candidate(payload)


def persist_project_candidate(payload: dict) -> dict:
    """Persist a complete immutable project version under the authenticated owner."""
    import uuid
    import database
    import program_project_storage

    owner_email = payload.get("owner_email")
    if not isinstance(owner_email, str) or not owner_email.strip() or len(owner_email) > 180:
        return {"persisted": False, "reason": "authenticated_owner_required"}
    database.initialize()
    program_project_storage.ensure_schema()
    manifest = payload.get("manifest")
    files = payload.get("files")
    if not isinstance(manifest, dict) or not isinstance(files, dict):
        return {"persisted": False, "reason": "candidate_manifest_or_files_missing"}
    artifact_id = str(uuid.uuid4())
    try:
        record = program_project_storage.create_project_version({
            "artifact_id": artifact_id,
            "owner_email": owner_email,
            "project_id": payload.get("project_id"),
            "title": manifest.get("title"),
            "version": manifest.get("version"),
            "parent_version": manifest.get("parent_version"),
            "manifest": manifest,
            "files": files,
            "source_sha256": _evidence_digest(files),
        })
    except Exception as exc:
        return {"persisted": False, "reason": "storage_failed_" + type(exc).__name__}
    return {
        "persisted": bool(record and record.get("artifact_id") == artifact_id),
        "artifact_id": artifact_id if record else None,
        "owner_scoped": True,
        "immutable_version": True,
    }


def component_evolver_second_pass(payload: dict, *, evolver_adapter: Callable,
                                  research_adapter: Callable | None = None, as_of: str | None = None) -> dict:
    """Adapter to the existing Librarian-evidence -> component review -> Evolver path."""
    from datetime import date
    import component_evolution_review

    if research_adapter is None:
        research_adapter = librarian_matrix_research_adapter
    manifest = payload.get("manifest") or {}
    profile = {
        "component_id": str(payload.get("project_id") or "generated-project"),
        "name": str(manifest.get("title") or "Generated project")[:160],
        "purpose": "Review and evolve the generated software project against current technical standards.",
        "current_version": str(manifest.get("version") or "0.1.0"),
        "current_metrics": payload.get("current_metrics", {}),
    }
    review = component_evolution_review.run_component_review(
        profile=profile,
        research_adapter=research_adapter,
        evolver_adapter=evolver_adapter,
        as_of=as_of or date.today().isoformat(),
    )
    completed = bool(
        review.get("evolution_pass", {}).get("second_pass_completed")
        and review.get("research", {}).get("coverage_complete")
    )
    run_id = review.get("evolution_pass", {}).get("evolver_run_id")
    decision = review.get("decision")
    result = {
        "completed": completed,
        "accepted": completed and decision == "retain_and_monitor",
        "run_id": run_id,
        "decision": decision,
        "review": review,
        "upgrade_applied": False,
    }
    if not completed:
        return result
    if decision == "create_new_program":
        result["requires_owner_decision"] = True
        result["accepted"] = False
        return result
    if decision == "upgrade_existing":
        request = payload.get("request")
        if not isinstance(request, dict) or not isinstance(payload.get("files"), dict):
            result["accepted"] = False
            result["reason"] = "upgrade_requires_original_request_and_complete_files"
            return result
        if payload.get("provider_processing_approved") is not True or payload.get("model_usage_cost_approved") is not True:
            result["accepted"] = False
            result["reason"] = "provider_processing_and_cost_approval_required_for_upgrade"
            return result
        if payload.get("data_sensitivity") != "public":
            result["accepted"] = False
            result["reason"] = "external_project_upgrade_requires_public_data_classification"
            return result
        proposal = review.get("proposed_change")
        if not isinstance(proposal, dict):
            result["accepted"] = False
            result["reason"] = "evolution_proposal_missing"
            return result
        generated = program_creation_ai.lifecycle_project_generator({
            "operation": "repair",
            "request": request,
            "existing_files": payload["files"],
            "findings": [{
                "code": "EVOLUTION_UPGRADE",
                "detail": proposal.get("description", "Apply the evidence-supported evolution proposal."),
                "proposal": proposal,
                "research": review.get("research", {}).get("sources", []),
            }],
            "provider_processing_approved": True,
            "model_usage_cost_approved": True,
        })
        result["files"] = generated["files"]
        result["upgrade_applied"] = True
        result["accepted"] = True
    return result



def librarian_matrix_research_adapter(request: dict) -> list[dict]:
    """Read only approved, dated, trust-registered evidence from the Librarian Matrix."""
    import component_evolution_review
    import greenco_knowledge_matrix
    from urllib.parse import urlparse

    if not isinstance(request, dict):
        raise ProgramLifecycleError("Librarian research request must be an object.")
    component_name = request.get("subjects", ["GreenCo software component"])[0]
    if not isinstance(component_name, str) or not component_name.strip():
        component_name = "GreenCo software component"
    registry = component_evolution_review.TRUSTED_SOURCE_REGISTRY
    evidence = []
    seen_source_ids = set()
    authority_map = {
        "government_standard": "government_standard",
        "government_advisory": "government_advisory",
        "recognized_standard": "recognized_standard",
        "maintainer_documentation": "maintainer_documentation",
    }
    for control in component_evolution_review.CONTROL_DOMAINS:
        query = component_name + " " + control.replace("_", " ")
        results = greenco_knowledge_matrix.search(query, limit=20)
        if not results:
            results = greenco_knowledge_matrix.search(control.replace("_", " "), limit=20)
        for item in results:
            source_id = item.get("source_id")
            url = item.get("source")
            publisher = item.get("publisher")
            published_at = item.get("published_at")
            retrieved_at = item.get("retrieved_at")
            if not all(isinstance(value, str) and value.strip() for value in
                       (source_id, url, publisher, published_at, retrieved_at)):
                continue
            if source_id in seen_source_ids:
                continue
            parsed = urlparse(url)
            if parsed.scheme != "https" or not parsed.hostname:
                continue
            host = parsed.hostname.lower().rstrip(".")
            trusted_domain = next(
                (domain for domain in registry if host == domain or host.endswith("." + domain)),
                None,
            )
            if trusted_domain is None:
                continue
            trust = registry[trusted_domain]
            if publisher.strip().casefold() != trust["publisher"].casefold():
                continue
            matrix_authority = item.get("authority_level")
            if matrix_authority in {"primary", "standards"}:
                preferred = next((a for a in trust["authorities"] if a in {
                    "government_standard", "recognized_standard", "maintainer_documentation"
                }), None)
            elif matrix_authority == "official_guidance":
                preferred = next((a for a in trust["authorities"] if a in {
                    "government_advisory", "maintainer_documentation"
                }), None)
            else:
                preferred = None
            authority = authority_map.get(preferred)
            if authority not in trust["authorities"]:
                continue
            excerpt = item.get("excerpt")
            title = item.get("title")
            if not isinstance(excerpt, str) or not excerpt.strip() or not isinstance(title, str) or not title.strip():
                continue
            evidence.append({
                "source_id": source_id,
                "title": title,
                "url": url,
                "publisher": publisher,
                "control": control,
                "authority": authority,
                "claim": excerpt[:8000],
                "status": "final",
                "published_at": published_at[:10],
                "retrieved_at": retrieved_at[:10],
            })
            seen_source_ids.add(source_id)
    return evidence
