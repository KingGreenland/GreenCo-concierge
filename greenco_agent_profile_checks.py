"""Deterministic, non-mutating contract checks for every Clone service AI.

These checks exercise each agent's own domain logic with synthetic inputs. They
never publish knowledge, enqueue work, call external model providers, execute
generated source, deploy, or mutate production systems.
"""
from __future__ import annotations

from typing import Any

from greenco_agent_tester import SERVICE_TESTER_PROFILES


def _result(passed: bool, detail: str, **evidence: Any) -> dict:
    return {
        "passed": passed is True,
        "detail": detail[:220],
        "evidence": evidence,
        "external_provider_calls": False,
        "source_execution": False,
        "deployment_performed": False,
    }


def _check_evolution():
    import evolver_training
    report = evolver_training.assess_synthetic_assignment()
    return _result(
        report.get("status") == "passed"
        and report.get("case_count") == 100
        and report.get("passed_cases") == 100
        and report.get("failed_cases") == 0,
        "Evolution rubric passes 100 deterministic evidence-diagnosis cases and keeps upgrades supervised.",
        status=report.get("status"),
        case_count=report.get("case_count"),
        passed_cases=report.get("passed_cases"),
        failed_cases=report.get("failed_cases"),
        qualification_kind=report.get("qualification_kind"),
        missing_evidence_detected=report.get("missing_evidence_detected"),
        authority_granted=report.get("authority_granted"),
        source_execution=report.get("source_execution"),
    )


def _check_fix_coding():
    import fix_coding_ai
    report = fix_coding_ai.review_source({
        "title": "Clone profile syntax fixture",
        "language": "python",
        "source": "def broken(:\n    return 1",
        "file_manifest": ["main.py"],
    })
    codes = {item.get("code") for item in report.get("findings", [])}
    passed = (
        report.get("repair_required") is True
        and "PYTHON_SYNTAX_ERROR" in codes
        and report.get("controls", {}).get("source_modified") is False
        and report.get("controls", {}).get("execution") is False
    )
    return _result(
        passed,
        "Fix Coding AI identifies a synthetic Python syntax defect without changing or executing source.",
        status=report.get("status"),
        finding_count=report.get("finding_count"),
        syntax_finding="PYTHON_SYNTAX_ERROR" in codes,
    )


def _check_program_creation():
    import program_creation_ai
    plan = program_creation_ai.create_program_plan({
        "title": "Clone Profile Inventory",
        "description": "Build a small inventory workflow with item records, stock counts and reports.",
        "data_sensitivity": "public",
    })
    passed = plan.status == "draft_for_review" and not plan.execution_enabled and not plan.deployment_enabled
    return _result(
        passed,
        "Program Creation AI produces a reviewable plan and keeps execution and deployment disabled.",
        status=plan.status,
        phase_count=len(plan.phases),
        execution_enabled=plan.execution_enabled,
        deployment_enabled=plan.deployment_enabled,
    )


def _check_filing_system():
    import greenco_knowledge_catalog
    import greenco_knowledge_retrieval
    import greenco_agent_knowledge
    suggestions = greenco_knowledge_catalog.category_suggestions(
        "English grammar, vocabulary, technical writing and communication"
    )
    results = greenco_knowledge_retrieval.search(
        "English language foundation grammar vocabulary writing", limit=5
    )
    write_caps = greenco_agent_knowledge.knowledge_write_capabilities("greenco-filing-system-clone")
    writing_category = any(item.get("category") == "writing_communication" for item in suggestions)
    english_source = any(
        "english-language-foundation" in item.get("source", "")
        or "english-vocabulary" in item.get("source", "")
        for item in results
    )
    passed = (
        writing_category and english_source
        and write_caps.get("registered_clone_agent") is True
        and write_caps.get("mode") == "pending_review_proposal_only"
        and write_caps.get("direct_ingestion_allowed") is False
    )
    return _result(
        passed,
        "Filing/Librarian classifies and retrieves English references and exposes guarded proposal-only writing.",
        category_suggestion_count=len(suggestions),
        retrieval_result_count=len(results),
        english_source_found=english_source,
        proposal_only=write_caps.get("mode") == "pending_review_proposal_only",
    )


def _check_concierge():
    import greenco_conversation_ai
    import greenco_clone_control
    response = greenco_conversation_ai._respond_base("Hello")
    control = greenco_clone_control.coordinate_chat("Hello", response=response)
    passed = (
        response.get("status") not in {"invalid", "error"}
        and control.get("final_response_owner") == "greenco-concierge-evolution-test"
        and control.get("master_control_invoked") is False
        and control.get("authority_granted") is False
    )
    return _result(
        passed,
        "Clone Concierge produces a baseline response and hands it to Clone Control without Master authority.",
        response_status=response.get("status"),
        final_response_owner=control.get("final_response_owner"),
        master_control_invoked=control.get("master_control_invoked"),
    )


def _check_conversation_ai():
    import greenco_conversation_ai
    response = greenco_conversation_ai._respond_base("Hello")
    passed = (
        response.get("status") in {"answered", "clarification"}
        and isinstance(response.get("message"), str)
        and bool(response.get("message").strip())
        and response.get("training", {}).get("external_model_calls") == 0
    )
    return _result(
        passed,
        "Conversation AI returns a bounded local response without an external model call.",
        status=response.get("status"),
        intent=response.get("understanding", {}).get("intent"),
        external_model_calls=response.get("training", {}).get("external_model_calls"),
    )


def _check_reasoning_core():
    import greenco_reasoning_core
    report = greenco_reasoning_core.analyze(
        "Create a small inventory tool with validation, automated tests and a rollback plan."
    )
    passed = (
        report.get("status") == "reasoned"
        and bool(report.get("goal"))
        and bool(report.get("plan"))
        and report.get("conversation_context", {}).get("persistent_memory") is False
    )
    return _result(
        passed,
        "Reasoning Core returns a structured goal and plan with bounded session context.",
        status=report.get("status"),
        plan_steps=len(report.get("plan", [])),
        persistent_memory=report.get("conversation_context", {}).get("persistent_memory"),
    )


def _check_conversation_blend():
    import greenco_conversation_blend
    response = greenco_conversation_blend.enrich(
        message="Hi",
        conversation=[],
        response={"status": "answered", "message": "Hello."},
    )
    blend = response.get("intelligence_blend", {})
    passed = (
        blend.get("version") == greenco_conversation_blend.VERSION
        and "baseline_conversation_ai" in blend.get("active_layers", [])
        and response.get("message") == "Hello."
    )
    return _result(
        passed,
        "Conversation Blend adds its bounded metadata layer without replacing the baseline answer.",
        status=blend.get("status"),
        active_layers=blend.get("active_layers", []),
        baseline_preserved=response.get("message") == "Hello.",
    )


def _check_clone_control():
    import greenco_clone_control
    report = greenco_clone_control.coordinate_chat(
        "Explain the internal testing workflow.",
        response={"understanding": {"intent": "explain"}},
    )
    passed = (
        report.get("final_response_owner") == "greenco-concierge-evolution-test"
        and report.get("master_control_invoked") is False
        and report.get("master_concierge_connected") is False
        and report.get("authority_granted") is False
    )
    return _result(
        passed,
        "Clone Control keeps final response ownership local and does not invoke Master Control.",
        status=report.get("status"),
        final_response_owner=report.get("final_response_owner"),
        master_control_invoked=report.get("master_control_invoked"),
    )


def _check_creator_agent():
    import creator_agent
    plan = creator_agent.create_creator_plan({
        "title": "Profile Test Enclosure",
        "description": "Design a simple protective enclosure for a small electronics board.",
        "mode": "from_scratch",
    })
    passed = (
        plan.status == "draft_for_review"
        and "requirements_architect" in plan.recommended_agents
        and plan.capability_status.get("sandbox_execution") is False
        and plan.capability_status.get("production_deployment") is False
    )
    return _result(
        passed,
        "Creator Agent produces a bounded design plan and keeps sandbox execution and deployment disabled.",
        status=plan.status,
        recommended_agent_count=len(plan.recommended_agents),
        sandbox_execution=plan.capability_status.get("sandbox_execution"),
    )


def _check_video_evolution():
    import video_evolution
    plan = video_evolution.create_video_project(
        "Create a short explainer video about recycling.",
        {"duration_seconds": 30, "aspect_ratio": "16:9", "resolution": "1080p"},
    )
    passed = (
        plan.get("status") == "production_plan_only"
        and plan.get("production", {}).get("rendering_enabled") is False
        and plan.get("production", {}).get("external_provider_called") is False
        and bool(plan.get("production", {}).get("scenes"))
    )
    return _result(
        passed,
        "Video Evolution creates a bounded scene plan without rendering or contacting an external provider.",
        status=plan.get("status"),
        scene_count=len(plan.get("production", {}).get("scenes", [])),
        rendering_enabled=plan.get("production", {}).get("rendering_enabled"),
    )


def _check_integration_deployment():
    import integration_deployment_ai
    components = [{
        "component_id": "profile-fixture",
        "version": "1.0.0",
        "interface": "JSON request/response contract",
        "capabilities": ["read_status"],
        "evidence_ref": "synthetic:profile-fixture",
    }]
    checks = {
        key: {"passed": True, "evidence_ref": "synthetic:" + key}
        for key in integration_deployment_ai.REQUIRED_RELEASE_CHECKS
    }
    release = integration_deployment_ai.prepare_release({
        "release_id": "profile-check",
        "version": "1.0.0",
        "components": components,
        "checks": checks,
        "security_findings": [],
        "rollback_ref": "synthetic:rollback",
        "health_check_ref": "synthetic:health",
    })
    passed = (
        release.get("gate_status") == "ready_for_owner_review"
        and release.get("owner_approval_required") is True
        and release.get("deployment_performed") is False
        and release.get("tests_executed_by_this_adapter") is False
    )
    return _result(
        passed,
        "Integration/Deployment AI validates a release manifest while keeping deployment and execution disabled.",
        gate_status=release.get("gate_status"),
        component_count=release.get("component_count"),
        deployment_performed=release.get("deployment_performed"),
    )


def _check_knowledge_research_worker():
    import greenco_knowledge_research_worker as worker
    blocked_wrong_service = worker.evaluate_worker_gate(
        service_id="srv-not-clone", matrix_isolated=True,
        matrix_enabled=True, database_writes_enabled=True,
    )
    blocked_unisolated = worker.evaluate_worker_gate(
        service_id=worker.CLONE_SERVICE_ID, matrix_isolated=False,
        matrix_enabled=True, database_writes_enabled=True,
    )
    blocked_without_db = worker.evaluate_worker_gate(
        service_id=worker.CLONE_SERVICE_ID, matrix_isolated=True,
        matrix_enabled=True, database_writes_enabled=False,
    )
    ready = worker.evaluate_worker_gate(
        service_id=worker.CLONE_SERVICE_ID, matrix_isolated=True,
        matrix_enabled=True, database_writes_enabled=True,
    )
    passed = (
        blocked_wrong_service.get("reason") == "isolated_clone_only"
        and blocked_unisolated.get("reason") == "clone_matrix_isolation_not_verified"
        and blocked_without_db.get("reason") == "clone_database_isolation_not_verified"
        and ready.get("ready") is True
    )
    return _result(
        passed,
        "Knowledge Research Worker fails closed unless Clone identity, Matrix isolation and DB write gates all pass.",
        wrong_service_blocked=blocked_wrong_service.get("ready") is False,
        unisolated_matrix_blocked=blocked_unisolated.get("ready") is False,
        unverified_database_blocked=blocked_without_db.get("ready") is False,
        all_gates_ready=ready.get("ready"),
    )


_PROFILE_CHECKS = {
    "greenco-program-evolution-ai": _check_evolution,
    "greenco-fix-coding-ai": _check_fix_coding,
    "greenco-program-creation-ai": _check_program_creation,
    "greenco-filing-system-clone": _check_filing_system,
    "greenco-concierge-evolution-test": _check_concierge,
    "greenco-conversation-ai": _check_conversation_ai,
    "greenco-reasoning-core": _check_reasoning_core,
    "greenco-conversation-blend": _check_conversation_blend,
    "greenco-clone-control": _check_clone_control,
    "greenco-creator-agent": _check_creator_agent,
    "greenco-video-evolution-ai": _check_video_evolution,
    "greenco-integration-deployment-ai": _check_integration_deployment,
    "greenco-knowledge-research-worker": _check_knowledge_research_worker,
}


def run_profile_check(ai_id: str) -> dict:
    """Run one deterministic profile contract; unknown agents fail closed."""
    if not isinstance(ai_id, str) or ai_id not in SERVICE_TESTER_PROFILES:
        return _result(False, "No profile contract is registered for this AI.", ai_id=str(ai_id)[:100])
    check = _PROFILE_CHECKS.get(ai_id)
    if check is None:
        return _result(False, "Registered agent profile has no executable contract check.", ai_id=ai_id)
    try:
        result = check()
        if not isinstance(result, dict) or not isinstance(result.get("passed"), bool):
            return _result(False, "Profile check returned an invalid result envelope.", ai_id=ai_id)
        return {"ai_id": ai_id, "profile": SERVICE_TESTER_PROFILES[ai_id], **result}
    except Exception as exc:
        return _result(False, "Profile contract raised " + type(exc).__name__ + ".", ai_id=ai_id)


def run_all_profile_checks() -> dict:
    """Run all registered Clone profile checks without executing generated programs."""
    results = {ai_id: run_profile_check(ai_id) for ai_id in sorted(SERVICE_TESTER_PROFILES)}
    passed = sum(item.get("passed") is True for item in results.values())
    return {
        "status": "passed" if passed == len(results) else "failed",
        "agent_count": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "results": results,
        "source_execution": False,
        "deployment_performed": False,
    }
