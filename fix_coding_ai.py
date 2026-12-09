"""GreenCo Fix Coding AI: deterministic source review and governed repair handoff.

This module reviews generated source without executing it. It produces structured findings
for the Program Creation AI and a discrepancy payload for the Concierge coordinator.
It never silently edits, runs, publishes, or deploys a program.
"""
from __future__ import annotations

import ast
import io
import json
import re
import tokenize
import tomllib
from datetime import datetime, timezone

MAX_SOURCE_CHARS = 500_000
MAX_FILES = 80
MAX_PROJECT_SOURCE_CHARS = 4_000_000
LANGUAGES = {"python", "javascript", "typescript", "html", "css", "json", "toml"}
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
        if isinstance(node, ast.Call):
            func = node.func
            name = func.id if isinstance(func, ast.Name) else (
                func.attr if isinstance(func, ast.Attribute) else ""
            )
            owner = func.value.id if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) else ""
            security_finding = None
            if name == "exec":
                security_finding = (
                    "DYNAMIC_EXEC", "high",
                    "Dynamic exec() can execute attacker-controlled Python code.",
                    "Remove dynamic execution or constrain it to a reviewed, non-user-controlled allowlist."
                )
            elif owner == "os" and name == "system":
                security_finding = (
                    "OS_COMMAND_EXECUTION", "high",
                    "os.system() invokes an operating-system command and requires security review.",
                    "Use a narrowly allowlisted subprocess argument list with shell=False, or remove command execution."
                )
            elif owner == "pickle" and name in {"load", "loads"}:
                security_finding = (
                    "UNSAFE_DESERIALIZATION", "high",
                    "pickle deserialization can execute code when input is untrusted.",
                    "Use a safe data format such as JSON for untrusted input; never unpickle untrusted data."
                )
            elif owner == "yaml" and name == "load" and not any(
                keyword.arg == "Loader" for keyword in node.keywords
            ):
                security_finding = (
                    "UNSAFE_YAML_LOAD", "high",
                    "yaml.load() without an explicit safe loader may construct unsafe objects.",
                    "Use yaml.safe_load() or an explicitly approved safe loader."
                )
            elif owner == "subprocess" and name in {"Popen", "run", "call", "check_call", "check_output"}:
                shell_enabled = any(
                    keyword.arg == "shell" and isinstance(keyword.value, ast.Constant)
                    and keyword.value.value is True for keyword in node.keywords
                )
                if shell_enabled:
                    security_finding = (
                        "SHELL_TRUE", "high",
                        "subprocess is invoked with shell=True.",
                        "Pass an argument list with shell=False and validate every externally influenced argument."
                    )
            if security_finding:
                code, severity, message, repair = security_finding
                findings.append({
                    "code": code, "severity": severity, "message": message,
                    "line": getattr(node, "lineno", None), "repair": repair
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
    if not isinstance(language, str) or language not in LANGUAGES:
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
    elif language == "json":
        try:
            json.loads(source)
        except json.JSONDecodeError as exc:
            findings.append({"code": "JSON_PARSE_ERROR", "severity": "high",
                             "message": "JSON source does not parse: " + exc.msg,
                             "line": exc.lineno,
                             "repair": "Correct the JSON syntax and validate the complete document."})
    elif language == "toml":
        try:
            tomllib.loads(source)
        except tomllib.TOMLDecodeError as exc:
            findings.append({"code": "TOML_PARSE_ERROR", "severity": "high",
                             "message": "TOML source does not parse: " + str(exc),
                             "line": getattr(exc, "lineno", None),
                             "repair": "Correct the TOML syntax and validate the complete document."})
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
    validation_level = "parser_validated" if language in {"python", "json", "toml"} else "heuristic_only"
    repair_instructions = [item["repair"] for item in findings]
    shared_knowledge = {
        "knowledge_state": "unavailable",
        "retrieval_mode": "not_requested",
        "results": [],
        "result_count": 0,
        "authority": "reference_only",
    }
    try:
        import greenco_agent_knowledge
        shared_knowledge = greenco_agent_knowledge.draw_for_agent(
            "greenco-fix-coding-ai",
            "Secure source review and diagnostics for " + title + " in " + language + ". " + project_context[:700],
            limit=5,
        )
    except Exception as exc:
        # Knowledge enrichment is optional: a Matrix outage must never break static review.
        shared_knowledge = {
            **shared_knowledge,
            "knowledge_state": "unavailable",
            "retrieval_mode": "client_error",
            "error_code": type(exc).__name__,
        }
    handoff = {
        "recipient": "program_creation_ai",
        "task": "repair_existing_generated_program",
        "source_language": language,
        "source_title": title,
        "artifact_id": artifact_id or None,
        "project_context": project_context,
        "file_manifest": safe_manifest,
        "findings": findings,
        "repair_required": repair_needed,
        "shared_knowledge_context": shared_knowledge,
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
        "status": "repair_recommended" if repair_needed else (
            "partial_static_review" if validation_level == "heuristic_only" else "static_review_passed"
        ),
        "validation_level": validation_level,
        "reviewed_at": datetime.now(timezone.utc).isoformat(),
        "title": title,
        "language": language,
        "artifact_id": artifact_id or None,
        "findings": findings,
        "finding_count": len(findings),
        "repair_required": repair_needed,
        "shared_knowledge_context": shared_knowledge,
        "program_generation_handoff": handoff,
        "concierge_handoff": {
            "endpoint": "/api/concierge/evolution/assess",
            "payload": {"items": discrepancy_items},
            "purpose": "Give Concierge structured implementation and verification gaps for prioritization.",
        },
        "limitations": [
            "Static checks only; no code was executed.",
            "JavaScript/TypeScript and HTML/CSS are heuristic-only and require a real language parser/compiler before approval.",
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


def review_project(payload):
    """Review a bounded multi-file project and preserve file-level finding provenance.

    This is a static triage layer, not a compiler, runtime, security audit, or proof
    of correctness. Unsupported file types are rejected rather than silently skipped.
    """
    if not isinstance(payload, dict):
        raise FixCodingRequestError("A project review object is required.")
    files = payload.get("files")
    if not isinstance(files, list) or not files or len(files) > MAX_FILES:
        raise FixCodingRequestError("files must be a non-empty list of at most 80 file objects.")
    title = _clean(payload.get("title", "Generated project"), "title", 160) or "Generated project"
    project_context = _clean(payload.get("project_context"), "project_context", 4000)
    extensions = {
        ".py": "python", ".js": "javascript", ".jsx": "javascript",
        ".mjs": "javascript", ".cjs": "javascript",
        ".ts": "typescript", ".tsx": "typescript",
        ".html": "html", ".htm": "html", ".css": "css",
        ".json": "json", ".toml": "toml",
    }
    seen = set()
    total_chars = 0
    results = []
    all_findings = []
    for index, item in enumerate(files):
        if not isinstance(item, dict):
            raise FixCodingRequestError("Each project file must be an object.")
        path = _clean(item.get("path"), "file path", 240, required=True)
        normalized = path.replace("\\", "/")
        parts = normalized.split("/")
        if (normalized.startswith("/") or re.match(r"^[A-Za-z]:", normalized)
                or any(part in {"", ".", ".."} for part in parts)):
            raise FixCodingRequestError("Project file paths must be normalized relative paths without traversal.")
        if normalized in seen:
            raise FixCodingRequestError("Project file paths must be unique.")
        seen.add(normalized)
        source = item.get("source")
        if not isinstance(source, str) or not source.strip():
            raise FixCodingRequestError("Every project file must contain non-empty source text.")
        total_chars += len(source)
        if len(source) > MAX_SOURCE_CHARS or total_chars > MAX_PROJECT_SOURCE_CHARS:
            raise FixCodingRequestError("Project source exceeds the configured per-file or aggregate size limit.")
        language = item.get("language") or extensions.get("." + normalized.rsplit(".", 1)[-1].lower())
        if not isinstance(language, str) or language not in LANGUAGES:
            raise FixCodingRequestError("Unsupported or unrecognized project file type: " + normalized)
        result = review_source({
            "language": language,
            "source": source,
            "title": normalized[-160:],
            "artifact_id": _clean(item.get("artifact_id"), "artifact_id", 80),
            "project_context": project_context,
            "file_manifest": [normalized],
        })
        file_findings = []
        for finding in result["findings"]:
            enriched = dict(finding)
            enriched["file_path"] = normalized
            file_findings.append(enriched)
            all_findings.append(enriched)
        results.append({
            "path": normalized,
            "language": language,
            "status": result["status"],
            "validation_level": result["validation_level"],
            "finding_count": len(file_findings),
            "findings": file_findings,
            "source_chars": len(source),
        })
    all_findings.sort(key=lambda f: (
        {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}[f["severity"]],
        f["file_path"], f["code"]
    ))
    repair_required = any(f["severity"] in {"critical", "high", "medium"} for f in all_findings)
    return {
        "kind": "greenco_fix_coding_project_review",
        "status": "repair_recommended" if repair_required else (
            "partial_static_review"
            if any(item["validation_level"] == "heuristic_only" for item in results)
            else "static_review_passed"
        ),
        "validation_coverage": {
            "parser_validated_files": sum(1 for item in results if item["validation_level"] == "parser_validated"),
            "heuristic_only_files": sum(1 for item in results if item["validation_level"] == "heuristic_only"),
            "total_files": len(results),
        },
        "title": title,
        "file_count": len(results),
        "total_source_chars": total_chars,
        "finding_count": len(all_findings),
        "repair_required": repair_required,
        "files": results,
        "findings": all_findings,
        "program_generation_handoff": {
            "recipient": "program_creation_ai",
            "task": "repair_existing_generated_project",
            "project_title": title,
            "file_manifest": [item["path"] for item in results],
            "findings": all_findings,
            "required_outputs": ["complete_project_artifacts", "dependency_and_license_inventory",
                                 "regression_tests", "validation_evidence", "rollback_plan"],
            "requires_human_review": True,
            "machine_validation_required": True,
            "execution_authorized": False,
            "deployment_authorized": False,
        },
        "limitations": [
            "Static triage only; source was not executed.",
            "JavaScript/TypeScript and HTML/CSS checks are heuristic delimiter checks, not language parsers.",
            "No dependency, license, runtime, integration, or external security database was queried.",
            "A clean result does not establish project correctness or production readiness.",
        ],
        "controls": {
            "source_modified": False, "execution": False, "deployment": False,
            "external_provider_calls": False, "human_review_required": True,
            "machine_validation_required": True,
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
        "shared_knowledge_context": payload.get("shared_knowledge_context", {
            "knowledge_state": "not_supplied", "authority": "reference_only", "results": []
        }),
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
    import greenco_ai_self_reporting

    registration = {
        "ai_id": "greenco-fix-coding-ai",
        "name": "GreenCo Fix Coding AI",
        "role": "Code review and repair specialist",
        "working_as": "Reviews source and runtime evidence and prepares repair recommendations; does not apply patches, execute code, or deploy.",
        "domain": "code_repair",
        "module_ref": "fix_coding_ai.py",
        "capabilities": ["static_source_review", "runtime_diagnosis", "repair_recommendations", "internal_test_access"],
    }
    greenco_ai_registry.ensure_schema()
    if greenco_ai_registry.get_ai("greenco-fix-coding-ai") is None:
        greenco_ai_registry.register_ai(registration)
    return greenco_ai_self_reporting.submit(
        "greenco-fix-coding-ai",
        operational_state="idle",
        evolution_state="new",
        implementation_state="partially_functional",
        current_location="fix_coding_ai.py / loaded cloned Concierge runtime",
        current_activity="Available for static source review, runtime diagnosis, and governed repair handoff.",
        evolution_notes="One work order at a time until explicitly marked evolved. Patch execution and deployment remain separately approval-gated.",
        evidence="Module self-report during cloned application startup",
        registration=registration,
    )
