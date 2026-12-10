"""Clone-only source inspection and change-proposal workbench.

Agents can inventory and read approved source/document files, request static
project review, and prepare hash-pinned unified diffs. This module never writes
to the repository, executes source, accesses the network/database, reads
secrets, or deploys. A later owner-approved adapter may persist proposals.
"""
from __future__ import annotations

import difflib
import hashlib
import os
import re
import uuid
from pathlib import Path
from typing import Any

VERSION = "greenco-program-workbench/1.0.1"
TRUSTED_REPOSITORY_ROOT = Path(__file__).resolve().parent
MAX_FILES = 500
MAX_FILE_BYTES = 512_000
MAX_REVIEW_TOTAL_BYTES = 2_000_000
MAX_TOTAL_BYTES = 4_000_000
MAX_PROPOSAL_FILES = 20
MAX_PROPOSAL_BYTES = 1_000_000
MAX_PATCH_CHARS = 300_000

_ALLOWED_SUFFIXES = frozenset({
    ".py", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx",
    ".html", ".htm", ".css", ".json", ".toml", ".yaml", ".yml",
    ".md", ".sql", ".sh",
})
_ALLOWED_SPECIAL_NAMES = frozenset({"requirements.txt", "dockerfile", "makefile"})
_EXCLUDED_DIRS = frozenset({
    ".git", ".venv", "venv", "__pycache__", "node_modules", "dist",
    "build", "coverage", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    "uploads", "user_uploads", "customer_data", "private", "secrets",
    "data", "instance", "program-artifacts", "member_data", "database_backups",
    "backups",
})
_SENSITIVE_PARTS = frozenset({
    ".env", "secrets", "secret", "credentials", "credential",
    "private_key", "id_rsa", "id_ed25519", "authorized_keys", "password", "api_key", "apikey",
})
_EXCLUDED_PATHS = frozenset({"render.yaml", "scripts/postgres_backup.py"})
_AGENT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,79}$")


class WorkbenchError(ValueError):
    """Raised when a workbench request violates its bounded contract."""


class StaleSourceError(WorkbenchError):
    """Raised when a proposed edit was based on an outdated source version."""


def _agent(agent_id: str) -> str:
    if not isinstance(agent_id, str) or not _AGENT_ID.fullmatch(agent_id.strip()):
        raise WorkbenchError("A valid Clone agent identifier is required.")
    return agent_id.strip()


def _root(repository_root=None) -> Path:
    root = TRUSTED_REPOSITORY_ROOT if repository_root is None else Path(repository_root).resolve()
    if root != TRUSTED_REPOSITORY_ROOT:
        raise WorkbenchError("Program workbench access is restricted to the Clone repository root.")
    return root


def _normalize_path(relative_path: str) -> str:
    if not isinstance(relative_path, str) or not relative_path or len(relative_path) > 240:
        raise WorkbenchError("A bounded relative source path is required.")
    if "\x00" in relative_path or "\\" in relative_path or re.match(r"^[A-Za-z]:", relative_path):
        raise WorkbenchError("Source paths must use normalized POSIX separators.")
    path = Path(relative_path)
    parts = relative_path.split("/")
    if path.is_absolute() or any(part in {"", ".", ".."} for part in parts):
        raise WorkbenchError("Source paths must be normalized and must not traverse directories.")
    if any(part.startswith(".") or part.lower() in _EXCLUDED_DIRS for part in parts[:-1]):
        raise WorkbenchError("Hidden, generated, or private directories are not available.")
    filename = parts[-1].lower()
    if relative_path in _EXCLUDED_PATHS:
        raise WorkbenchError("Legacy deployment and database-backup files are not available to the workbench.")
    if filename.endswith((".db", ".sqlite", ".sqlite3", ".log", ".zip", ".tar", ".gz", ".bak", ".dump")):
        raise WorkbenchError("Database, log, archive, and backup files are not available to the workbench.")
    if any(marker in filename for marker in _SENSITIVE_PARTS) or re.search(r"(?:^|[._-])token(?:[._-]|$)", filename):
        raise WorkbenchError("Credential and secret files are not available to the workbench.")
    if filename.endswith((".pem", ".key", ".p12", ".pfx", ".crt", ".cer")):
        raise WorkbenchError("Private key and certificate files are not available.")
    if Path(filename).suffix not in _ALLOWED_SUFFIXES and filename not in _ALLOWED_SPECIAL_NAMES:
        raise WorkbenchError("This file type is not in the source workbench allowlist.")
    return "/".join(parts)


def _safe_file(root: Path, relative_path: str, *, must_exist=True) -> Path:
    normalized = _normalize_path(relative_path)
    target = root.joinpath(*normalized.split("/"))
    cursor = root
    for part in normalized.split("/"):
        cursor = cursor / part
        if cursor.is_symlink():
            raise WorkbenchError("Symlinked source paths are not available.")
    resolved = target.resolve(strict=must_exist)
    if root not in resolved.parents:
        raise WorkbenchError("Source path resolves outside the Clone repository.")
    if must_exist and not resolved.is_file():
        raise WorkbenchError("Requested source file does not exist.")
    if not must_exist and (resolved.exists() or not resolved.parent.is_dir()):
        raise WorkbenchError("New files may only be proposed inside an existing source directory.")
    return resolved


_EMBEDDED_SECRET_PATTERNS = (
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\b(?:sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16})\b"),
    re.compile(r"""(?i)\b(?:api[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret|secret[_-]?key|password)\s*[:=]\s*['"][^'"]{24,}['"]"""),
    re.compile(r"""(?i)authorization\s*[:=]\s*['"]?bearer\s+[A-Za-z0-9._~+/-]{24,}"""),
)


def _assert_no_embedded_credentials(content: str) -> None:
    if any(pattern.search(content) for pattern in _EMBEDDED_SECRET_PATTERNS):
        raise WorkbenchError("Source appears to contain an embedded credential; access is blocked.")


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def capabilities() -> dict:
    return {
        "version": VERSION,
        "scope": "clone_repository_only",
        "available": [
            "bounded_source_inventory",
            "allowlisted_source_read",
            "static_project_review",
            "hash_pinned_change_proposals",
            "portable_bundle_integrity_verification",
            "unified_diff_generation",
        ],
        "not_available": [
            "repository_write",
            "git_commit_or_pull_request",
            "durable_proposal_storage",
            "source_execution",
            "sandbox_execution",
            "network_access",
            "database_or_matrix_access",
            "secret_access",
            "deployment",
        ],
        "repository_mutated": False,
        "execution_performed": False,
        "deployment_performed": False,
        "network_accessed": False,
        "database_accessed": False,
        "owner_review_required_for_changes": True,
    }


def inventory(agent_id: str, repository_root=None) -> dict:
    requester = _agent(agent_id)
    root = _root(repository_root)
    files = []
    total_bytes = 0
    truncated = False
    for current, dirs, names in os.walk(root, followlinks=False):
        current_path = Path(current)
        dirs[:] = sorted(
            name for name in dirs
            if name.lower() not in _EXCLUDED_DIRS
            and not name.startswith(".")
            and not (current_path / name).is_symlink()
        )
        for name in sorted(names):
            path = current_path / name
            try:
                relative = path.relative_to(root).as_posix()
                normalized = _normalize_path(relative)
                if path.is_symlink() or not path.is_file():
                    continue
                size = path.stat().st_size
                if size > MAX_FILE_BYTES or total_bytes + size > MAX_TOTAL_BYTES:
                    truncated = True
                    continue
                content = path.read_bytes()
                total_bytes += len(content)
                files.append({
                    "path": normalized,
                    "size_bytes": len(content),
                    "sha256": _sha256(content),
                    "language": _language_for(normalized),
                })
                if len(files) >= MAX_FILES:
                    truncated = True
                    break
            except (WorkbenchError, OSError):
                continue
        if len(files) >= MAX_FILES:
            break
    files.sort(key=lambda item: item["path"])
    return {
        "requester": requester,
        "version": VERSION,
        "file_count": len(files),
        "total_bytes": total_bytes,
        "truncated": truncated,
        "files": files,
        "access": "read_only",
        "repository_mutated": False,
    }


def _language_for(path: str) -> str:
    suffix = Path(path).suffix.lower()
    return {
        ".py": "python", ".js": "javascript", ".jsx": "javascript",
        ".mjs": "javascript", ".cjs": "javascript", ".ts": "typescript",
        ".tsx": "typescript", ".html": "html", ".htm": "html",
        ".css": "css", ".json": "json", ".toml": "toml",
        ".yaml": "yaml", ".yml": "yaml", ".md": "markdown",
        ".sql": "sql", ".sh": "shell", ".txt": "text",
    }.get(suffix, "text")


def read_source(agent_id: str, relative_path: str, repository_root=None) -> dict:
    requester = _agent(agent_id)
    root = _root(repository_root)
    target = _safe_file(root, relative_path)
    size = target.stat().st_size
    if size > MAX_FILE_BYTES:
        raise WorkbenchError("Source file exceeds the 256 KB read limit.")
    raw = target.read_bytes()
    try:
        content = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise WorkbenchError("Source file is not valid UTF-8 text.") from None
    _assert_no_embedded_credentials(content)
    return {
        "requester": requester,
        "path": _normalize_path(relative_path),
        "language": _language_for(relative_path),
        "size_bytes": len(raw),
        "sha256": _sha256(raw),
        "content": content,
        "access": "read_only",
        "repository_mutated": False,
    }


def review_project(agent_id: str, files: list[dict[str, Any]], *,
                   title="Clone source review", project_context="") -> dict:
    requester = _agent(agent_id)
    if not isinstance(files, list) or not files or len(files) > 80:
        raise WorkbenchError("Provide between 1 and 80 source files for project review.")
    safe_files = []
    seen = set()
    total_source_bytes = 0
    for item in files:
        if not isinstance(item, dict) or set(item) - {"path", "source", "language"}:
            raise WorkbenchError("Each review file must contain only path, source, and optional language.")
        path = _normalize_path(item.get("path"))
        if path in seen:
            raise WorkbenchError("Duplicate source paths are not allowed.")
        seen.add(path)
        source = item.get("source")
        if not isinstance(source, str):
            raise WorkbenchError("Each source file must be UTF-8 text within the 512 KB limit.")
        try:
            source_size = len(source.encode("utf-8"))
        except UnicodeEncodeError:
            raise WorkbenchError("Each source file must contain valid UTF-8 text.") from None
        if source_size > MAX_FILE_BYTES:
            raise WorkbenchError("Each source file must be UTF-8 text within the 256 KB limit.")
        total_source_bytes += source_size
        if total_source_bytes > MAX_REVIEW_TOTAL_BYTES:
            raise WorkbenchError("The project review exceeds the 2 MB aggregate source limit.")
        _assert_no_embedded_credentials(source)
        safe_files.append({"path": path, "source": source, "language": item.get("language")})
    import fix_coding_ai
    result = fix_coding_ai.review_project({
        "title": str(title)[:160],
        "project_context": str(project_context)[:4000],
        "files": safe_files,
    })
    result["requested_by_agent"] = requester
    result["execution_performed"] = False
    result["deployment_performed"] = False
    result["repository_mutated"] = False
    return result


def propose_changes(agent_id: str, changes: list[dict[str, Any]], repository_root=None) -> dict:
    """Prepare a hash-pinned patch in memory; never write source or commit it."""
    requester = _agent(agent_id)
    root = _root(repository_root)
    if not isinstance(changes, list) or not changes or len(changes) > MAX_PROPOSAL_FILES:
        raise WorkbenchError("Provide between 1 and 20 file changes.")
    seen = set()
    patch_parts = []
    file_reports = []
    total_new_bytes = 0
    for item in changes:
        if not isinstance(item, dict) or set(item) - {"path", "content", "expected_sha256"}:
            raise WorkbenchError("Each change must contain path, content, and optional expected_sha256.")
        relative = _normalize_path(item.get("path"))
        if relative in seen:
            raise WorkbenchError("Duplicate change paths are not allowed.")
        seen.add(relative)
        new_content = item.get("content")
        if not isinstance(new_content, str) or not new_content:
            raise WorkbenchError("Proposed file content must be non-empty text.")
        try:
            encoded = new_content.encode("utf-8")
        except UnicodeEncodeError:
            raise WorkbenchError("Proposed file content must be valid UTF-8.") from None
        if len(encoded) > MAX_FILE_BYTES:
            raise WorkbenchError("A proposed file exceeds the 256 KB limit.")
        _assert_no_embedded_credentials(new_content)
        total_new_bytes += len(encoded)
        if total_new_bytes > MAX_PROPOSAL_BYTES:
            raise WorkbenchError("The proposal exceeds the 1 MB aggregate limit.")
        target = _safe_file(root, relative, must_exist=False) if not (root / relative).exists() else _safe_file(root, relative)
        exists = target.exists()
        expected = item.get("expected_sha256")
        if exists:
            old_bytes = target.read_bytes()
            if len(old_bytes) > MAX_FILE_BYTES:
                raise WorkbenchError("Existing source exceeds the proposal comparison limit.")
            old_content = old_bytes.decode("utf-8")
            actual = _sha256(old_bytes)
            if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected) or expected != actual:
                raise StaleSourceError("The expected SHA-256 does not match current source for " + relative + ".")
            old_label = relative
            new_label = relative
            operation = "update"
        else:
            if expected not in (None, ""):
                raise StaleSourceError("A new file must not claim an existing source hash.")
            old_content = ""
            actual = None
            old_label = "/dev/null"
            new_label = relative
            operation = "create"
        diff = "".join(difflib.unified_diff(
            old_content.splitlines(keepends=True),
            new_content.splitlines(keepends=True),
            fromfile=old_label, tofile=new_label,
        ))
        if not diff:
            continue
        patch_parts.append(diff)
        file_reports.append({
            "path": relative,
            "operation": operation,
            "base_sha256": actual,
            "proposed_sha256": _sha256(encoded),
            "added_or_updated_bytes": len(encoded),
        })
    patch = "".join(patch_parts)
    if not patch:
        raise WorkbenchError("The proposal contains no source changes.")
    if len(patch) > MAX_PATCH_CHARS:
        raise WorkbenchError("The generated patch exceeds the 300 KB limit.")
    return {
        "proposal_id": str(uuid.uuid4()),
        "requested_by_agent": requester,
        "version": VERSION,
        "file_count": len(file_reports),
        "files": file_reports,
        "unified_diff": patch,
        "status": "proposal_only",
        "requires_owner_review": True,
        "requires_tests_before_acceptance": True,
        "repository_mutated": False,
        "committed": False,
        "executed": False,
        "deployed": False,
    }
