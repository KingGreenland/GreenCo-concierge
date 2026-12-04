"""Governed Concierge discrepancy triage and module-work planning.

This module identifies conflicts/gaps and ranks proposed work packages. It does not
modify source, run arbitrary programs, spend money, change permissions, or deploy.
"""
import re
from datetime import datetime, timezone

class EvolutionRequestError(ValueError):
    pass

ALLOWED_CLASSES = {
    "missing_requirement", "specification_drift", "implementation_gap",
    "verification_gap", "integration_gap", "deployment_gap", "security_conflict",
    "duplicate_work", "stale_status", "operational_gap", "video_quality_gap",
    "motion_realism_gap", "render_performance_gap", "streaming_pipeline_gap", "feedback_loop_gap"
}
ALLOWED_STAGES = {"discovered", "approved", "specified", "scaffolded", "implemented", "tested", "integrated", "deployed", "live_verified", "blocked", "not_approved"}

def _text(value, limit, field):
    if not isinstance(value, str):
        raise EvolutionRequestError(f"{field} must be text.")
    value = re.sub(r"\s+", " ", value).strip()
    if not value or len(value) > limit:
        raise EvolutionRequestError(f"{field} is required and must be at most {limit} characters.")
    if any(ord(c) < 32 for c in value):
        raise EvolutionRequestError(f"{field} contains unsupported characters.")
    return value

def assess_discrepancies(payload):
    if not isinstance(payload, dict):
        raise EvolutionRequestError("Provide a discrepancy assessment.")
    items = payload.get("items")
    if not isinstance(items, list) or not 1 <= len(items) <= 50:
        raise EvolutionRequestError("Provide between 1 and 50 discrepancy items.")
    normalized, seen = [], set()
    for raw in items:
        if not isinstance(raw, dict):
            raise EvolutionRequestError("Each discrepancy must be an object.")
        ref = _text(raw.get("id"), 64, "id")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,63}", ref) or ref in seen:
            raise EvolutionRequestError("Discrepancy IDs must be unique and valid.")
        seen.add(ref)
        kind = raw.get("class")
        stage = raw.get("stage")
        if kind not in ALLOWED_CLASSES or stage not in ALLOWED_STAGES:
            raise EvolutionRequestError("Each item needs an allowed discrepancy class and status stage.")
        title = _text(raw.get("title"), 180, "title")
        detail = _text(raw.get("detail"), 1200, "detail")
        impact = raw.get("impact", 3)
        urgency = raw.get("urgency", 3)
        confidence = raw.get("confidence", 3)
        effort = raw.get("effort", 3)
        for name, value in (("impact", impact), ("urgency", urgency), ("confidence", confidence), ("effort", effort)):
            if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 5:
                raise EvolutionRequestError(f"{name} must be an integer from 1 to 5.")
        # Value score ranks work, not money or an automatic decision.
        priority = round((impact * 0.35 + urgency * 0.30 + confidence * 0.20 + (6-effort) * 0.15), 3)
        normalized.append({
            "id": ref, "class": kind, "stage": stage, "title": title, "detail": detail,
            "impact": impact, "urgency": urgency, "confidence": confidence, "effort": effort,
            "priority_score": priority,
            "recommended_action": _recommend(kind, stage),
            "requires_human_decision": True
        })
    normalized.sort(key=lambda x: (-x["priority_score"], x["id"]))
    return {
        "kind": "concierge_discrepancy_assessment",
        "status": "advisory_plan_only",
        "assessed_at": datetime.now(timezone.utc).isoformat(),
        "ranked_discrepancies": normalized,
        "work_packages": [_work_package(item) for item in normalized],
        "controls": {
            "source_changes": False, "program_execution": False, "branch_or_pr_changes": False,
            "deployment": False, "spending": False, "permission_changes": False,
            "external_account_access": False, "human_approval_required": True
        },
        "note": "Scores prioritize review; they are not bids, prices, awards, or proof of correctness. Verify evidence and dependencies before assigning work."
    }

def _recommend(kind, stage):
    actions = {
        "missing_requirement": "Capture the controlling request and acceptance criteria.",
        "specification_drift": "Reconcile the latest approved decision against the master specification.",
        "implementation_gap": "Create or repair the smallest isolated module and add regression tests.",
        "verification_gap": "Add reproducible tests and attach exact commit/run evidence.",
        "integration_gap": "Define contracts, identity scope, persistence and event boundaries; test end to end.",
        "deployment_gap": "Compare candidate and deployed commits/configuration; do not deploy automatically.",
        "security_conflict": "Fail closed, isolate the affected capability and request independent security review.",
        "duplicate_work": "Compare branches and module contracts; consolidate only after preserving history.",
        "stale_status": "Correct UI/docs/status claims to match verified capability.",
        "operational_gap": "Add monitoring, recovery, backup/restore and operational runbooks.",
        "video_quality_gap": "Research real-world YouTube footage (never AI-generated footage) as independent ground truth; record provenance, timestamps and rights status, then propose controlled renderer experiments.",
        "motion_realism_gap": "Use multiple real-world YouTube references, never AI-generated clips, to analyze motion continuity, acceleration, gait/physics cues and temporal consistency; design measurable movement tests.",
        "render_performance_gap": "Profile render time, memory and frame throughput; optimize without regressing visual quality.",
        "streaming_pipeline_gap": "Measure encoding, buffering, frame pacing and delivery latency; propose streaming pipeline improvements.",
        "feedback_loop_gap": "Compare controlled render versions, capture reviewer ratings and metrics, and produce evidence-backed next experiments."
    }
    if stage in {"blocked", "not_approved"}:
        return "Record the blocker or approval needed; do not start implementation."
    return actions[kind]

def _work_package(item):
    return {
        "work_id": "WP-" + item["id"],
        "discrepancy_id": item["id"],
        "specialist": {
            "security_conflict": "security_reviewer",
            "verification_gap": "quality_assurance",
            "integration_gap": "integration_engineer",
            "specification_drift": "requirements_analyst",
            "missing_requirement": "requirements_analyst",
            "deployment_gap": "release_engineer",
            "duplicate_work": "architecture_reviewer",
            "stale_status": "documentation_reviewer",
            "operational_gap": "reliability_engineer",
            "implementation_gap": "software_developer",
            "video_quality_gap": "media_researcher_and_renderer_engineer",
            "motion_realism_gap": "motion_researcher_and_renderer_engineer",
            "render_performance_gap": "performance_engineer_and_code_writer",
            "streaming_pipeline_gap": "streaming_engineer_and_code_writer",
            "feedback_loop_gap": "media_qa_and_code_writer"
        }[item["class"]],
        "objective": item["recommended_action"],
        "depends_on_human_approval": True,
        "status": "proposed_not_assigned",
        "collaboration_sequence": _collaboration_sequence(item["class"])
    }


def _collaboration_sequence(kind):
    """Describe a controlled research -> coding -> render -> evaluation cycle."""
    if kind not in {"video_quality_gap", "motion_realism_gap", "render_performance_gap",
                    "streaming_pipeline_gap", "feedback_loop_gap"}:
        return ["specialist_review", "isolated_module_build", "automated_tests",
                "security_review", "human_acceptance", "integration_proposal"]
    return [
        "media_researcher_finds_multiple_real_world_youtube_references_excludes_ai_generated_footage_and_records_provenance_timestamps_and_rights",
        "video_specialist_profiles_current_renderer_and_feedback_evidence_against_independent_real_world_references",
        "renderer_creates_two_independent_recreations_from_written_observations_without_copying_source_frames_or_creator_style",
        "media_qa_plays_reference_and_attempts_a_and_b_in_synchronized_side_by_side_view_and_records_comparative_ratings",
        "coding_ai_proposes_and_writes_a_scoped_renderer_or_pipeline_change",
        "isolated_build_runs_reproducible_render_and_streaming_tests",
        "media_qa_compares_blinded_before_after_frames_and_motion_sequences_against_real_world_references_not_ai_generated_reference_clips",
        "record_quality_performance_and_regression_results",
        "human_accepts_or_rejects_candidate",
        "only_accepted_candidate_is_proposed_for_shared_integration"
    ]
