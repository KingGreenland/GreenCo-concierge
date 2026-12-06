"""Local, bounded handoff between Concierge, Program Creation AI and Fix Coding AI.

This bridge only creates plans and deterministic source-review findings. It does not
call external providers, write source files, execute code, access other users' data,
or deploy programs.
"""
from __future__ import annotations

from dataclasses import asdict
import fix_coding_ai
from program_creation_ai import create_program_plan, generate_program_source


class ConciergeHandoffError(ValueError):
    pass


def dispatch_handoff(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise ConciergeHandoffError("A handoff request is required.")
    handoff_type = payload.get("handoff_type")
    if handoff_type == "program_plan":
        plan = create_program_plan({
            "title": payload.get("title"),
            "description": payload.get("description"),
            "category": payload.get("category"),
            "target_platforms": payload.get("target_platforms", []),
            "languages": payload.get("languages", []),
            "constraints": payload.get("constraints", []),
            "data_sensitivity": payload.get("data_sensitivity", "unknown"),
            "requested_integrations": payload.get("requested_integrations", []),
        })
        return {
            "handoff": "program_creation_ai",
            "result": asdict(plan),
            "source_written": False,
            "execution_enabled": False,
            "deployment_enabled": False,
        }
    if handoff_type == "program_generate":
        artifact = generate_program_source(payload)
        return {
            "handoff": "program_creation_ai",
            "result": artifact,
            "source_written": False,
            "execution_enabled": False,
            "deployment_enabled": False,
        }
    if handoff_type == "code_review":
        review = fix_coding_ai.review_source({
            "source": payload.get("source"),
            "language": payload.get("language") or "python",
            "title": payload.get("title", "Concierge code review"),
            "artifact_id": payload.get("artifact_id", ""),
            "project_context": payload.get("project_context", ""),
            "file_manifest": payload.get("file_manifest", []),
        })
        return {
            "handoff": "fix_coding_ai",
            "result": review,
            "source_written": False,
            "execution_enabled": False,
            "deployment_enabled": False,
        }
    if handoff_type == "repair_plan":
        review = fix_coding_ai.review_source({
            "source": payload.get("source"),
            "language": payload.get("language", "python"),
            "title": payload.get("title", "Concierge repair review"),
            "artifact_id": payload.get("artifact_id", ""),
            "project_context": payload.get("project_context", ""),
            "file_manifest": payload.get("file_manifest", []),
        })
        findings = review.get("findings", [])
        summary = "; ".join(
            str(item.get("code", "finding")) + ": " + str(item.get("message", ""))
            for item in findings[:20]
        ) or "No deterministic findings were detected; full project tests are still required."
        plan = create_program_plan({
            "title": "Repair and validate " + str(payload.get("title", "program"))[:100],
            "description": (
                "Review and repair this existing " + str(payload.get("language", "python")) +
                " program. Preserve its intended behavior and interfaces. Findings: " + summary +
                " Source code is supplied only for analysis. Return a complete replacement "
                "artifact with regression tests and a rollback plan; do not execute or deploy it."
            ),
            "category": "repair",
            "languages": [payload.get("language", "python")],
            "constraints": [
                "Use only the supplied source and authorized project context.",
                "Resolve every critical, high and medium finding.",
                "Provide complete-file output and regression tests.",
                "Keep execution and deployment disabled pending separate approval.",
            ],
            "data_sensitivity": payload.get("data_sensitivity", "unknown"),
        })
        return {
            "handoff": "fix_coding_ai_to_program_creation_ai",
            "review": review,
            "repair_plan": asdict(plan),
            "source_written": False,
            "execution_enabled": False,
            "deployment_enabled": False,
        }
    raise ConciergeHandoffError("Choose program_plan, code_review, or repair_plan.")
