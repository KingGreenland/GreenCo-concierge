"""Independent static acceptance review for generated GreenCo Python projects.

This reviewer is deliberately separate from Fix Coding AI. It verifies candidate
manifest integrity, Python syntax, high-risk constructs, and the presence of a
regression suite. It does not execute code or certify runtime correctness.
"""
from __future__ import annotations

import ast
import hashlib
import re
from pathlib import PurePosixPath
from typing import Any

REVIEWER_ID = "greenco-independent-static-review/0.1.0"
MAX_FILES = 80
MAX_TOTAL_CHARS = 1_500_000

_SECRET_PATTERN = re.compile(
    r"""(?i)\b(?:api[_-]?key|access[_-]?token|client[_-]?secret|password)\s*=\s*["'][^"']{8,}["']"""
)


def _finding(code: str, severity: str, path: str, detail: str) -> dict:
    return {"code": code, "severity": severity, "path": path, "detail": detail}


def _validate_paths(files: Any) -> dict[str, str]:
    if not isinstance(files, dict) or not files or len(files) > MAX_FILES:
        raise ValueError("Independent review requires a bounded project file map.")
    result = {}
    total = 0
    for path, source in files.items():
        if not isinstance(path, str) or not isinstance(source, str):
            raise ValueError("Project file paths and sources must be text.")
        if "\\" in path or path.startswith("/"):
            raise ValueError("Project paths must be relative POSIX paths.")
        parsed = PurePosixPath(path)
        if str(parsed) != path or any(part in {"", ".", ".."} for part in parsed.parts):
            raise ValueError("Project contains a path traversal or normalization issue.")
        total += len(source)
        if total > MAX_TOTAL_CHARS:
            raise ValueError("Project exceeds the independent review size limit.")
        result[path] = source
    return result


def review_candidate(payload: dict[str, Any]) -> dict:
    """Return an independent, evidence-bound static review decision."""
    if not isinstance(payload, dict):
        raise ValueError("Independent review payload must be an object.")
    if payload.get("reviewer_must_be_independent") is not True:
        raise ValueError("Independent reviewer mode is required.")
    author = payload.get("author_identity")
    if not isinstance(author, str) or not author.strip() or author == REVIEWER_ID:
        raise ValueError("Candidate author identity is missing or conflicts with reviewer identity.")
    files = _validate_paths(payload.get("files"))
    manifest = payload.get("manifest")
    if not isinstance(manifest, dict) or manifest.get("project_id") != payload.get("project_id"):
        raise ValueError("Candidate manifest identity does not match the review request.")
    entries = manifest.get("files")
    if not isinstance(entries, list) or len(entries) != len(files):
        raise ValueError("Candidate manifest does not cover the complete project.")
    indexed = {item.get("path"): item for item in entries if isinstance(item, dict)}
    if set(indexed) != set(files):
        raise ValueError("Candidate manifest file paths do not match candidate files.")

    findings = []
    for path, source in sorted(files.items()):
        entry = indexed[path]
        digest = hashlib.sha256(source.encode("utf-8")).hexdigest()
        if entry.get("sha256") != digest or entry.get("bytes") != len(source.encode("utf-8")):
            findings.append(_finding("MANIFEST_DIGEST_MISMATCH", "critical", path,
                                     "Manifest digest or byte count does not match the candidate source."))
            continue
        if path.endswith(".py"):
            try:
                tree = ast.parse(source, filename=path)
            except SyntaxError as exc:
                findings.append(_finding("PYTHON_SYNTAX_ERROR", "critical", path,
                                         "Python parser rejected the file at line " + str(exc.lineno) + "."))
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    func = node.func
                    name = func.id if isinstance(func, ast.Name) else (
                        func.attr if isinstance(func, ast.Attribute) else ""
                    )
                    if name in {"eval", "exec"}:
                        findings.append(_finding("DYNAMIC_CODE_EXECUTION", "high", path,
                                                 "Dynamic code execution requires explicit security review."))
                    if name == "system" and isinstance(func, ast.Attribute) and func.attr == "system":
                        findings.append(_finding("OS_COMMAND_EXECUTION", "high", path,
                                                 "Operating-system command execution requires explicit security review."))
                    if name == "load" and isinstance(func, ast.Attribute) and func.attr == "load":
                        if isinstance(func.value, ast.Name) and func.value.id == "pickle":
                            findings.append(_finding("UNSAFE_PICKLE_LOAD", "high", path,
                                                     "Pickle deserialization is not approved for generated project input."))
                    if name == "load" and isinstance(func, ast.Attribute) and func.attr == "load":
                        if isinstance(func.value, ast.Name) and func.value.id == "yaml":
                            findings.append(_finding("UNSAFE_YAML_LOAD", "high", path,
                                                     "Use safe YAML loading or an explicit reviewed schema."))
                    if name == "run" and isinstance(func, ast.Attribute) and func.attr == "run":
                        if isinstance(func.value, ast.Name) and func.value.id == "subprocess":
                            if any(keyword.arg == "shell" and isinstance(keyword.value, ast.Constant)
                                   and keyword.value.value is True for keyword in node.keywords):
                                findings.append(_finding("SUBPROCESS_SHELL_TRUE", "high", path,
                                                         "Shell execution through subprocess requires explicit security review."))
        if _SECRET_PATTERN.search(source):
            findings.append(_finding("POSSIBLE_HARDCODED_SECRET", "critical", path,
                                     "A credential-like assignment was detected; remove it and use protected secret storage."))

    test_paths = [path for path in files if path.startswith("tests/") and
                  path.endswith(".py") and PurePosixPath(path).name.startswith("test_")]
    if not test_paths:
        findings.append(_finding("REGRESSION_TESTS_MISSING", "high", "tests/",
                                 "A project regression test suite is required."))
    validation = payload.get("validation")
    evidence = validation.get("evidence") if isinstance(validation, dict) else None
    if not isinstance(validation, dict) or validation.get("passed") is not True or not isinstance(evidence, list) or not evidence:
        findings.append(_finding("VALIDATION_EVIDENCE_MISSING", "critical", "project",
                                 "Independent review requires a passing isolated test record with evidence."))

    blocked = any(item["severity"] in {"critical", "high"} for item in findings)
    return {
        "reviewer_id": REVIEWER_ID,
        "approved": not blocked,
        "status": "rejected" if blocked else "approved_for_owner_release_review",
        "findings": findings,
        "files_reviewed": len(files),
        "python_files_parsed": sum(1 for path in files if path.endswith(".py")),
        "regression_test_files": len(test_paths),
        "manifest_verified": not any(item["code"] == "MANIFEST_DIGEST_MISMATCH" for item in findings),
        "runtime_correctness_certified": False,
        "deployment_authorized": False,
        "human_release_approval_required": True,
    }
