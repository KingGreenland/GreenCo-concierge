"""Offline integrity verifier for a portable GreenCo Clone source bundle.

This checks only the source bundle and runtime declaration. It does not install
packages, access networks/databases, read secrets, execute project code, or deploy.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "greenco.clone-runtime-manifest.v1"
DEFAULT_ROOT = Path(__file__).resolve().parents[1]
MAX_MANIFEST_BYTES = 1_000_000
MAX_REQUIRED_FILES = 500
MAX_REQUIRED_FILE_BYTES = 5_000_000
MAX_TOTAL_BUNDLE_BYTES = 50_000_000

_EMBEDDED_SECRET_PATTERNS = (
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\b(?:sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16})\b"),
    re.compile(r"""(?i)\b(?:api[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret|secret[_-]?key|password)\s*[:=]\s*['"][^'"]{24,}['"]"""),
    re.compile(r"""(?i)authorization\s*[:=]\s*['"]?bearer\s+[A-Za-z0-9._~+/-]{24,}"""),
)


def _contains_embedded_credentials(content: str) -> bool:
    return any(pattern.search(content) for pattern in _EMBEDDED_SECRET_PATTERNS)


def _matches_exclusion(relative_path: str, patterns: list[str]) -> bool:
    parts = relative_path.split("/")
    for pattern in patterns:
        if not isinstance(pattern, str) or not pattern:
            continue
        if pattern.endswith("/"):
            prefix = pattern.rstrip("/")
            if relative_path == prefix or relative_path.startswith(prefix + "/"):
                return True
        if fnmatch.fnmatchcase(relative_path, pattern):
            return True
        if "/" not in pattern and any(fnmatch.fnmatchcase(part, pattern) for part in parts):
            return True
    return False




def _safe_relative_path(value: Any) -> str | None:
    if not isinstance(value, str) or not value or len(value) > 300:
        return None
    if "\x00" in value or "\\" in value or value.startswith("/"):
        return None
    parts = value.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        return None
    if re.match(r"^[A-Za-z]:", value):
        return None
    excluded_dirs = {"data", "uploads", "user_uploads", "customer_data", "private",
                     "secrets", "program-artifacts", ".git", ".venv", "venv",
                     "__pycache__", "node_modules", ".pytest_cache", ".mypy_cache",
                     ".ruff_cache", "coverage", "dist", "build", "member_data", "database_backups"}
    if any(part.startswith(".") and part != ".github" for part in parts[:-1]):
        return None
    if any(part.lower() in excluded_dirs for part in parts[:-1]):
        return None
    filename = parts[-1].lower()
    sensitive_name = any(
        marker in filename for marker in (
            "secret", "credential", "private_key", "id_rsa", "id_ed25519",
            "password", "api_key", "apikey",
        )
    ) or bool(re.search(r"(?:^|[._-])token(?:[._-]|$)", filename))
    if ".env" in filename or sensitive_name:
        return None
    approved_migration_source = (
        len(parts) == 2 and parts[0] == "migrations"
        and re.fullmatch(r"\\d{8}_[a-z0-9_]+\\.sql", filename) is not None
    )
    if filename.endswith((".pem", ".key", ".p12", ".pfx", ".crt", ".cer", ".db", ".sqlite", ".sqlite3", ".log", ".zip", ".tar", ".gz", ".bak", ".dump")):
        return None
    if filename.endswith(".sql") and not approved_migration_source:
        return None
    return value


def _version_tuple(value: str) -> tuple[int, ...] | None:
    if not isinstance(value, str):
        return None
    match = re.match(r"^(\d+)\.(\d+)(?:\.(\d+))?", value.strip())
    if not match:
        return None
    return tuple(int(part or 0) for part in match.groups())


def _contained_file(root: Path, relative: str) -> Path | None:
    safe = _safe_relative_path(relative)
    if safe is None:
        return None
    candidate = root.joinpath(*safe.split("/"))
    cursor = root
    for part in safe.split("/"):
        cursor = cursor / part
        if cursor.is_symlink():
            return None
    try:
        resolved = candidate.resolve(strict=True)
    except OSError:
        return None
    if root not in resolved.parents or not resolved.is_file():
        return None
    return resolved


def verify_bundle(repository_root: str | Path = DEFAULT_ROOT,
                  manifest_path: str | Path | None = None) -> dict:
    root_input = Path(repository_root)
    root = root_input.resolve()
    manifest_candidate = Path(manifest_path) if manifest_path else Path("CLONE_RUNTIME_MANIFEST.json")
    if not manifest_candidate.is_absolute():
        manifest_candidate = root / manifest_candidate
    errors: list[str] = []
    warnings: list[str] = []
    if root_input.is_symlink() or not root.is_dir():
        return {
            "schema_version": "greenco.clone-bundle-verification.v1",
            "integrity_passed": False,
            "errors": ["repository_root_invalid"],
            "warnings": [],
            "network_accessed": False,
            "database_accessed": False,
            "project_code_executed": False,
        }
    if (manifest_candidate.is_symlink() or not manifest_candidate.is_file()
            or root not in manifest_candidate.resolve().parents):
        return {
            "schema_version": "greenco.clone-bundle-verification.v1",
            "integrity_passed": False,
            "errors": ["manifest_missing_or_outside_bundle"],
            "warnings": [],
            "network_accessed": False,
            "database_accessed": False,
            "project_code_executed": False,
        }
    try:
        if manifest_candidate.stat().st_size > MAX_MANIFEST_BYTES:
            raise ValueError("manifest exceeds size limit")
        manifest = json.loads(manifest_candidate.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
        return {
            "schema_version": "greenco.clone-bundle-verification.v1",
            "integrity_passed": False,
            "errors": ["manifest_invalid_json_or_encoding"],
            "warnings": [],
            "network_accessed": False,
            "database_accessed": False,
            "project_code_executed": False,
        }

    if not isinstance(manifest, dict):
        errors.append("manifest_root_must_be_object")
        manifest = {}
    if manifest.get("schema_version") != SCHEMA_VERSION:
        errors.append("manifest_schema_version_mismatch")
    if manifest.get("service_scope") != "clone":
        errors.append("service_scope_not_clone")
    if manifest.get("entrypoint") != "app.py":
        errors.append("entrypoint_mismatch")

    authority = manifest.get("authority") or {}
    if not isinstance(authority, dict):
        errors.append("authority_section_invalid")
        authority = {}
    if authority.get("no_master_fallback") is not True:
        errors.append("master_fallback_must_be_disabled")
    if authority.get("master_resources_included") is not False:
        errors.append("master_resources_must_be_excluded")
    if authority.get("secrets_included") is not False:
        errors.append("secrets_must_be_excluded")
    if authority.get("production_deployment_authorized") is not False:
        errors.append("production_deployment_must_remain_disabled")
    if authority.get("paid_infrastructure_authorized") is not False:
        errors.append("paid_infrastructure_must_remain_disabled")
    if authority.get("public_release_authorized") is not False:
        errors.append("public_release_must_remain_disabled")
    if authority.get("repository_mutation_by_workbench") is not False:
        errors.append("workbench_repository_mutation_must_remain_disabled")
    if authority.get("code_execution_by_workbench") is not False:
        errors.append("workbench_code_execution_must_remain_disabled")

    required_files = manifest.get("required_files")
    if not isinstance(required_files, list) or not required_files:
        errors.append("required_files_missing")
        required_files = []
    if len(required_files) > MAX_REQUIRED_FILES:
        errors.append("required_files_exceeds_limit")
        required_files = required_files[:MAX_REQUIRED_FILES]
    if any(not isinstance(item, str) for item in required_files):
        errors.append("required_files_must_be_strings")
        required_files = [item for item in required_files if isinstance(item, str)]
    if len(required_files) != len(set(required_files)):
        errors.append("required_files_contains_duplicates")
    excluded_paths = manifest.get("excluded_paths", [])
    if not isinstance(excluded_paths, list) or len(excluded_paths) > 200:
        errors.append("excluded_paths_invalid")
        excluded_paths = []
    else:
        excluded_paths = [item for item in excluded_paths if isinstance(item, str) and item]

    verified_files = []
    missing_files = []
    total_verified_bytes = 0
    for relative in required_files:
        if _matches_exclusion(relative, excluded_paths):
            missing_files.append(relative)
            errors.append("required_file_matches_exclusion:" + relative)
            continue
        target = _contained_file(root, relative)
        if target is None:
            missing_files.append(relative if _safe_relative_path(relative) else "<invalid-path>")
            continue
        size = target.stat().st_size
        if size > MAX_REQUIRED_FILE_BYTES or total_verified_bytes + size > MAX_TOTAL_BUNDLE_BYTES:
            missing_files.append(relative)
            errors.append("required_file_size_limit_exceeded:" + relative)
            continue
        raw = target.read_bytes()
        total_verified_bytes += len(raw)
        try:
            decoded = raw.decode("utf-8")
        except UnicodeDecodeError:
            errors.append("required_file_not_utf8:" + relative)
            continue
        if _contains_embedded_credentials(decoded):
            errors.append("embedded_credential_detected:" + relative)
            continue
        verified_files.append({
            "path": relative,
            "size_bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        })
    if missing_files:
        errors.append("required_files_missing_or_unsafe")

    runtime = manifest.get("python_runtime") or {}
    if not isinstance(runtime, dict):
        errors.append("python_runtime_section_invalid")
        runtime = {}
    minimum = _version_tuple(runtime.get("minimum", "3.11"))
    recommended = runtime.get("recommended")
    runtime_compatible = minimum is not None and tuple(sys.version_info[:2]) >= minimum[:2]
    if not runtime_compatible:
        errors.append("current_python_runtime_below_minimum")
    version_file = runtime.get("version_file", ".python-version")
    version_path = _contained_file(root, version_file)
    if version_path is None:
        errors.append("python_version_file_missing_or_unsafe")
    else:
        pinned_python = version_path.read_text(encoding="utf-8").strip()
        if recommended and pinned_python != recommended:
            errors.append("python_version_pin_mismatch")

    dependency_manifest = manifest.get("dependency_manifest", "requirements.txt")
    dependency_pins = manifest.get("required_dependency_pins") or {}
    if not isinstance(dependency_pins, dict):
        errors.append("dependency_pins_section_invalid")
        dependency_pins = {}
    dependency_path = _contained_file(root, dependency_manifest)
    if dependency_path is None:
        errors.append("dependency_manifest_missing_or_unsafe")
    else:
        dependency_text = dependency_path.read_text(encoding="utf-8")
        for package, version in dependency_pins.items():
            if not isinstance(package, str) or not isinstance(version, str):
                errors.append("dependency_pin_invalid")
                continue
            if not re.search(
                r"(?im)^\s*" + re.escape(package) + r"\s*==\s*" + re.escape(version) + r"\s*$",
                dependency_text,
            ):
                errors.append("dependency_pin_mismatch:" + package)

    portability = manifest.get("portability") or {}
    if not isinstance(portability, dict):
        errors.append("portability_section_invalid")
        portability = {}
    acceptance = {
        "clean_install_test": portability.get("clean_install_test", "pending"),
        "full_test_suite": portability.get("full_test_suite", "pending"),
        "runtime_acceptance": portability.get("runtime_acceptance", "pending"),
    }
    evidence_refs = portability.get("evidence_refs") or {}
    if not isinstance(evidence_refs, dict):
        errors.append("acceptance_evidence_section_invalid")
        evidence_refs = {}
    evidence_validated = {}
    for gate, state in acceptance.items():
        if state not in {"pending", "passed", "blocked", "failed"}:
            errors.append("acceptance_state_invalid:" + gate)
        if state == "passed":
            refs = evidence_refs.get(gate)
            if not isinstance(refs, list) or not refs:
                errors.append("acceptance_evidence_missing:" + gate)
                evidence_validated[gate] = False
                continue
            valid_refs = all(_contained_file(root, ref) is not None for ref in refs)
            evidence_validated[gate] = valid_refs
            if not valid_refs:
                errors.append("acceptance_evidence_invalid:" + gate)
        else:
            evidence_validated[gate] = False
    if any(value != "passed" for value in acceptance.values()):
        warnings.append("bundle_integrity_is_not_clean_install_or_runtime_acceptance")

    integrity_passed = not errors
    release_ready = (
        integrity_passed
        and all(value == "passed" for value in acceptance.values())
        and all(evidence_validated.values())
    )
    return {
        "schema_version": "greenco.clone-bundle-verification.v1",
        "service_scope": manifest.get("service_scope"),
        "service_id": manifest.get("service_id"),
        "source_branch": manifest.get("source_branch"),
        "integrity_passed": integrity_passed,
        "release_ready": release_ready,
        "required_file_count": len(required_files),
        "verified_file_count": len(verified_files),
        "total_verified_bytes": total_verified_bytes,
        "missing_or_unsafe_files": missing_files,
        "verified_files": verified_files,
        "runtime": {
            "current_python": ".".join(str(part) for part in sys.version_info[:3]),
            "minimum_python": runtime.get("minimum"),
            "recommended_python": recommended,
            "compatible": runtime_compatible,
        },
        "acceptance": acceptance,
        "acceptance_evidence_validated": evidence_validated,
        "errors": errors,
        "warnings": warnings,
        "network_accessed": False,
        "database_accessed": False,
        "secrets_read": False,
        "project_code_executed": False,
        "repository_mutated": False,
        "deployment_performed": False,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Verify the GreenCo Clone source bundle without executing project code.")
    parser.add_argument("--root", default=str(DEFAULT_ROOT), help="Path to the extracted Clone source bundle.")
    parser.add_argument("--manifest", default=None, help="Optional manifest path inside the bundle.")
    args = parser.parse_args(argv)
    report = verify_bundle(args.root, args.manifest)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["integrity_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
