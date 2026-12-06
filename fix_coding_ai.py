"""GreenCo Fix Coding AI: deterministic source review and governed repair handoff.

This module reviews generated source without executing it. It produces structured findings
for the Program Creation AI and a discrepancy payload for the Concierge coordinator.
It never silently edits, runs, publishes, or deploys a program.
"""
from __future__ import annotations

import ast
import io
import re
import tokenize
from datetime import datetime, timezone

MAX_SOURCE_CHARS = 100_000
MAX_FILES = 80
LANGUAGES = {"python", "javascript", "typescript", "html", "css"}
SEVERITIES = {"critical", "high", "medium", "low", "info"}


class FixCodingRequestError(ValueError):
    """Raised when a source review request is invalid."""


def _clean(value, field, limit, required=False):
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise FixCodingRequestError(field + " must be text.")
    value = value.strip()
    if required and not value:
        raise FixCodingRequestError(field + " is required.")
    if len(value) > limit:
        raise FixCodingRequestError(field + " exceeds the allowed length.")
    if any((ord(ch) < 32 and ch not in "\n\r\t") or ord(ch) == 127 for ch in value):
        raise FixCodingRequestError(field + " contains unsupported control characters.")
    return value


def _python_findings(source):
    findings = []
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        findings.append({
            "code": "PYTHON_SYNTAX_ERROR", "severity": "high",
            "message": "Python source does not parse: " + (exc.msg or "syntax error"),
            "line": exc.lineno, "repair": "Correct the syntax error and re-parse the complete file."
        })
        return findings
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = node.body
            exception_class = isinstance(node, ast.ClassDef) and any(
                (isinstance(base, ast.Name) and (
                    base.id in {"BaseException", "Exception"} or
                    base.id.endswith(("Error", "Exception"))
                )) or (
                    isinstance(base, ast.Attribute) and
                    base.attr.endswith(("Error", "Exception"))
                )
                for base in node.bases
            )
            if len(body) == 1 and isinstance(body[0], ast.Pass) and not exception_class:
                findings.append({
                    "code": "EMPTY_IMPLEMENTATION", "severity": "medium",
                    "message": "Declaration '" + node.name + "' contains only pass.",
                    "line": getattr(node, "lineno", None),
                    "repair": "Implement the declared behavior or explicitly document why it is intentionally a stub."
                })
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "eval":
            findings.append({
                "code": "DYNAMIC_EVAL", "severity": "high",
                "message": "Dynamic eval() was found and requires security review.",
                "line": getattr(node, "lineno", None),
                "repair": "Replace dynamic evaluation with explicit parsing and allowlisted operations."
            })
    try:
        comment_tokens = tokenize.generate_tokens(io.StringIO(source).readline)
        for token in comment_tokens:
            if token.type == tokenize.COMMENT and re.search(r"\b(TODO|FIXME|XXX)\b", token.string, re.I):
                findings.append({
                    "code": "UNRESOLVED_MARKER", "severity": "low",
                    "message": "Unresolved development marker remains in a source comment.",
                    "line": token.start[0],
                    "repair": "Resolve the marker or document it as a deliberately deferred item."
                })
    except (tokenize.TokenError, IndentationError):
        # ast.parse already reports syntax errors; comment scanning must not mask that result.
        pass
    return findings


def _balanced_delimiters(source):
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    quote = None
    escaped = False
    for char in source:
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in {"'", '"', "`"}:
            quote = char
        elif char in "([{":
            stack.append(char)
        elif char in ")]}":
            if not stack or stack.pop() != pairs[char]:
                return False
    return not stack and quote is None



def request_coordinator_capacity(domain, reason, capacity_report, assigned_scopes=None):
    """Submit a measured capacity request to the Coordination AI."""
    import concierge_coordination_ai
    try:
        return concierge_coordination_ai.receive_child_creation_request(
            "fix_coding_ai", domain, reason, capacity_report, assigned_scopes
        )
    except concierge_coordination_ai.CoordinationError as exc:
        raise FixCodingRequestError(str(exc)) from None


def review_source(payload):
    """Return deterministic review findings and safe cross-agent handoff contracts."""
    if not isinstance(payload, dict):
        raise FixCodingRequestError("A source review object is required.")
    language = payload.get("language", "python")
    if language not in LANGUAGES:
        raise FixCodingRequestError("Unsupported source language.")
    source = payload.get("source")
    if not isinstance(source, str):
        raise FixCodingRequestError("source must be text.")
    if not source.strip():
        raise FixCodingRequestError("source is required.")
    if len(source) > MAX_SOURCE_CHARS:
        raise FixCodingRequestError("source exceeds the allowed length.")
    if any((ord(ch) < 32 and ch not in "\n\r\t") or ord(ch) == 127 for ch in source):
        raise FixCodingRequestError("source contains unsupported control characters.")
    title = _clean(payload.get("title", "Generated program"), "title", 160) or "Generated program"
    artifact_id = _clean(payload.get("artifact_id"), "artifact_id", 80)
    project_context = _clean(payload.get("project_context"), "project_context", 4000)
    manifest = payload.get("file_manifest", [])
    if not isinstance(manifest, list) or len(manifest) > MAX_FILES:
        raise FixCodingRequestError("file_manifest must be a list of at most 80 file paths.")
    safe_manifest = []
    for item in manifest:
        path = _clean(item, "file_manifest entry", 240, required=True)
        if path.startswith(("/", "\\")) or ".." in path.replace("\\", "/").split("/"):
            raise FixCodingRequestError("File manifest paths must be relative and must not traverse directories.")
        safe_manifest.append(path)

    findings = []
    if language == "python":
        findings.extend(_python_findings(source))
    elif language in {"javascript", "typescript"} and not _balanced_delimiters(source):
        findings.append({
            "code": "UNBALANCED_DELIMITERS", "severity": "high",
            "message": "JavaScript/TypeScript delimiters or quoted strings appear unbalanced.",
            "line": None, "repair": "Correct delimiter/string balance and run the project's real parser or compiler."
        })
    elif language in {"html", "css"} and not _balanced_delimiters(source):
        findings.append({
            "code": "UNBALANCED_DELIMITERS", "severity": "medium",
            "message": "Markup/style delimiters or quoted strings appear unbalanced.",
            "line": None, "repair": "Correct delimiter/string balance and validate with an appropriate parser."
        })

    if not source.endswith("\n"):
        findings.append({
            "code": "MISSING_FINAL_NEWLINE", "severity": "low",
            "message": "Source file does not end with a newline.",
            "line": None, "repair": "Add a final newline."
        })
    if not safe_manifest:
        findings.append({
            "code": "PROJECT_MANIFEST_MISSING", "severity": "medium",
            "message": "No project file manifest was supplied; cross-file completeness cannot be assessed.",
            "line": None, "repair": "Have Program Creation AI provide the complete relative-path file manifest."
        })

    findings.sort(key=lambda item: ({"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}[item["severity"]], item["code"]))
    repair_needed = any(item["severity"] in {"critical", "high", "medium"} for item in findings)
    repair_instructions = [item["repair"] for item in findings]
    handoff = {
        "recipient": "program_creation_ai",
        "task": "repair_existing_generated_program",
        "source_language": language,
        "source_title": title,
        "artifact_id": artifact_id or None,
        "project_context": project_context,        "file_manifest": safe_manifest,
        "findings": findings,
        "instructions": repair_instructions,
        "constraints": [
            "Preserve approved requirements and existing public interfaces unless a finding requires a documented change.",
            "Return a complete replacement artifact, not an unexplained fragment.",
            "Do not add proprietary dependencies or copied third-party source without explicit licensing review.",
            "List every dependency and its license; prefer original GreenCo code and permissively licensed components.",
            "Run only allowlisted validation and tests in the isolated maintenance workspace; never publish or deploy production.",
            "Include regression tests and explain each repair."
        ],
        "requires_human_review": True,
        "machine_validation_required": True,
        "execution_authorized": False,
        "deployment_authorized": False,
    }
    discrepancy_items = []
    if findings:
        for index, finding in enumerate(findings, 1):
            discrepancy_items.append({
                "id": "fix-" + str(index) + "-" + finding["code"].lower(),
                "class": "verification_gap" if finding["code"] in {"PYTHON_SYNTAX_ERROR", "UNBALANCED_DELIMITERS"} else "implementation_gap",
                "stage": "discovered",
                "title": finding["code"].replace("_", " ").title(),
                "detail": finding["message"] + " " + finding["repair"],
                "impact": 4 if finding["severity"] in {"critical", "high"} else 3,
                "urgency": 4 if finding["severity"] in {"critical", "high"} else 2,
                "confidence": 4,
                "effort": 2,
            })
    else:
        discrepancy_items.append({
            "id": "fix-review-clean",
            "class": "verification_gap",
            "stage": "discovered",
            "title": "Static source review passed",
            "detail": "No supported static-review findings were detected. This is not proof of runtime correctness; parser, integration, dependency, security and acceptance tests remain necessary.",
            "impact": 2, "urgency": 1, "confidence": 3, "effort": 1,
        })
    return {
        "kind": "greenco_fix_coding_review",
        "status": "repair_recommended" if repair_needed else "static_review_passed",
        "reviewed_at": datetime.now(timezone.utc).isoformat(),
        "title": title,
        "language": language,
        "artifact_id": artifact_id or None,
        "findings": findings,
        "finding_count": len(findings),
        "repair_required": repair_needed,
        "program_generation_handoff": handoff,
        "concierge_handoff": {
            "endpoint": "/api/concierge/evolution/assess",
            "payload": {"items": discrepancy_items},
            "purpose": "Give Concierge structured implementation and verification gaps for prioritization.",
        },
        "limitations": [
            "Static checks only; no code was executed.",
            "No external AI provider was called.",
            "No third-party license database was queried.",
            "A clean result does not establish that the program works."
        ],
        "controls": {
            "source_modified": False, "execution": False, "deployment": False,
            "external_provider_calls": False, "human_review_required": True,
            "machine_validation_required": True
        },
    }

def diagnose_runtime_failure(payload):
    """Convert bounded runtime evidence into a coding-AI diagnosis and repair handoff.

    This is diagnostic assistance only: it does not read repositories, modify code,
    execute commands, or authorize a deployment.
    """
    if not isinstance(payload, dict) or payload.get("operation") != "diagnose_and_propose_repair":
        raise FixCodingRequestError("A supported runtime diagnosis request is required.")
    worker = payload.get("worker") or {}
    if not isinstance(worker, dict):
        raise FixCodingRequestError("worker evidence must be an object.")
    worker_id = _clean(worker.get("worker_id"), "worker_id", 180, required=True)
    error_code = _clean(worker.get("last_error_code"), "last_error_code", 80)
    state = _clean(worker.get("state"), "state", 16)
    work_order_id = _clean(worker.get("last_work_order_id"), "last_work_order_id", 80)
    if not error_code and state != "paused":
        raise FixCodingRequestError("A runtime error code or paused worker state is required.")
    likely_causes = {
        "TimeoutError": ["adapter execution exceeded its expected time", "dependency or network latency", "insufficient worker capacity"],
        "ConnectionError": ["database or service connectivity interruption", "DNS or TLS configuration", "remote dependency unavailable"],
        "RuntimeError": ["application invariant or adapter failure", "unhandled runtime condition", "stale or inconsistent worker state"],
        "KeyError": ["unexpected payload shape", "missing required adapter field", "schema/version mismatch"],
        "ValueError": ["invalid work-order data", "configuration or serialization mismatch"],
    }
    cause = next((name for name in likely_causes if error_code.endswith(name)), None)
    return {
        "kind": "greenco_fix_coding_runtime_diagnosis",
        "status": "diagnosis_prepared",
        "worker_id": worker_id,
        "work_order_id": work_order_id or None,
        "error_code": error_code or "worker_paused_without_error_code",
        "state": state,
        "likely_causes": likely_causes.get(cause, [
            "inspect the worker's sanitized exception trace and last checkpoint",
            "verify adapter input schema and dependency health",
            "reproduce the failure in an isolated test before proposing a patch"
        ]),
        "coding_handoff": {
            "recipient": "program_creation_ai",
            "task": "investigate_runtime_defect_and_propose_reversible_patch",
            "evidence": {"worker_id": worker_id, "work_order_id": work_order_id or None,
                         "error_code": error_code or None, "state": state},
            "required_outputs": ["root_cause", "complete_patch_proposal", "regression_test", "rollback_plan"],
            "execution_authorized": False,
            "deployment_authorized": False,
        },
        "controls": {"source_modified": False, "commands_executed": False,
                     "production_changed": False, "approval_required_for_patch": True},
    }



def self_report():
    """Publish the Fix Coding AI's truthful lifecycle and capability status."""
    import greenco_ai_registry
    return greenco_ai_registry.report_self_status("greenco-fix-coding-ai", {
        "operational_state": "idle",
        "evolution_state": "new",
        "implementation_state": "partially_functional",
        "current_location": "fix_coding_ai.py / loaded Concierge runtime",
        "current_activity": "Available for static source review, runtime diagnosis, and governed repair handoff.",
        "working_as": "Reviews source and runtime evidence and prepares repair recommendations; does not apply patches, execute code, or deploy.",
        "evolution_notes": "One work order at a time until explicitly marked evolved. Patch execution and deployment remain separately approval-gated.",
        "reported_by": "greenco-fix-coding-ai",
        "evidence": "Module self-report during application startup",
    })