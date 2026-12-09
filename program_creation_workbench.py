"""Versioned project analysis and compatibility manifests for Program Creation AI.

This module is deliberately deterministic and local-only. It uses the existing
Program Creation AI requirements planner, creates reproducible manifests, and
analyzes proposed upgrades. It does not call a model provider, write arbitrary
files, execute project code, mutate databases, or deploy.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import re
from typing import Any, Mapping

from program_creation_ai import build_program_request, create_program_plan

_SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-([0-9A-Za-z.-]+))?$")
_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_PATH = re.compile(r"^(?!/)(?!.*(?:^|/)\.\.(?:/|$))[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*$")
MAX_FILES = 200
MAX_FILE_BYTES = 1_000_000
MAX_TOTAL_BYTES = 5_000_000


class WorkbenchError(ValueError):
    """Raised when a project version or manifest is invalid."""


@dataclass(frozen=True)
class ProjectVersion:
    major: int
    minor: int
    patch: int
    prerelease: str | None = None

    @property
    def text(self) -> str:
        suffix = f"-{self.prerelease}" if self.prerelease else ""
        return f"{self.major}.{self.minor}.{self.patch}{suffix}"


def parse_version(value: str) -> ProjectVersion:
    if not isinstance(value, str):
        raise WorkbenchError("Version must be a semantic-version string.")
    match = _SEMVER.fullmatch(value)
    if not match:
        raise WorkbenchError("Version must follow MAJOR.MINOR.PATCH.")
    major, minor, patch, prerelease = match.groups()
    return ProjectVersion(int(major), int(minor), int(patch), prerelease)


def _safe_slug(value: str) -> str:
    if not isinstance(value, str) or not _SLUG.fullmatch(value):
        raise WorkbenchError("Project ID must be a lowercase hyphenated slug.")
    return value


def _safe_files(files: Mapping[str, str]) -> dict[str, str]:
    if not isinstance(files, Mapping) or not files or len(files) > MAX_FILES:
        raise WorkbenchError("Provide between 1 and 200 project files.")
    normalized = {}
    total = 0
    for path, content in files.items():
        if not isinstance(path, str) or not _PATH.fullmatch(path):
            raise WorkbenchError("Project file paths must be relative and traversal-free.")
        if not isinstance(content, str):
            raise WorkbenchError("Project file content must be UTF-8 text.")
        encoded = content.encode("utf-8")
        if len(encoded) > MAX_FILE_BYTES:
            raise WorkbenchError("A project file exceeds the 1 MB limit.")
        total += len(encoded)
        if total > MAX_TOTAL_BYTES:
            raise WorkbenchError("Project source exceeds the 5 MB manifest limit.")
        normalized[path] = content
    return dict(sorted(normalized.items()))


def analyze_project_request(payload: dict[str, Any]) -> dict:
    """Run the existing Program Creation AI analyzer and return its safe plan."""
    request = build_program_request(payload)
    plan = create_program_plan(payload)
    return {
        "request": asdict(request),
        "plan": asdict(plan),
        "analysis_status": "draft_for_review",
        "provider_called": False,
        "source_generated": False,
        "execution_enabled": False,
        "deployment_enabled": False,
    }


def create_version_manifest(*, project_id: str, title: str, version: str,
                             files: Mapping[str, str],
                             parent_version: str | None = None,
                             plan: dict | None = None) -> dict:
    """Create a content-addressed manifest without writing or running files."""
    project_id = _safe_slug(project_id)
    if not isinstance(title, str) or not title.strip() or len(title.strip()) > 160:
        raise WorkbenchError("Project title must contain 1 to 160 characters.")
    parsed = parse_version(version)
    if parent_version is not None:
        parent = parse_version(parent_version)
        if (parsed.major, parsed.minor, parsed.patch) <= (parent.major, parent.minor, parent.patch):
            raise WorkbenchError("A new version must be greater than its parent version.")
    safe_files = _safe_files(files)
    entries = [
        {"path": path, "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
         "bytes": len(content.encode("utf-8"))}
        for path, content in safe_files.items()
    ]
    return {
        "manifest_schema": "greenco-project-manifest-v1",
        "project_id": project_id,
        "title": title.strip(),
        "version": parsed.text,
        "parent_version": parent_version,
        "files": entries,
        "file_count": len(entries),
        "total_bytes": sum(item["bytes"] for item in entries),
        "plan_category": (plan or {}).get("request", {}).get("category"),
        "execution_enabled": False,
        "deployment_enabled": False,
    }


def _validated_manifest_files(manifest: dict) -> dict[str, str]:
    project_id = _safe_slug(manifest.get("project_id"))
    entries = manifest.get("files")
    if not isinstance(entries, list) or not entries or len(entries) > MAX_FILES:
        raise WorkbenchError("Manifest file inventory is invalid.")
    result = {}
    total = 0
    for entry in entries:
        if not isinstance(entry, dict):
            raise WorkbenchError("Manifest file entry is invalid.")
        path, digest, size = entry.get("path"), entry.get("sha256"), entry.get("bytes")
        if not isinstance(path, str) or not _PATH.fullmatch(path):
            raise WorkbenchError("Manifest contains an unsafe file path.")
        if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
            raise WorkbenchError("Manifest contains an invalid content digest.")
        if isinstance(size, bool) or not isinstance(size, int) or size < 0 or size > MAX_FILE_BYTES:
            raise WorkbenchError("Manifest contains an invalid file size.")
        if path in result:
            raise WorkbenchError("Manifest contains duplicate file paths.")
        result[path] = digest
        total += size
    if total > MAX_TOTAL_BYTES or manifest.get("file_count") != len(entries) or manifest.get("total_bytes") != total:
        raise WorkbenchError("Manifest file counts or size totals do not match.")
    return result


def analyze_upgrade(existing: dict, proposed: dict) -> dict:
    """Compare two manifests and report compatibility without applying changes."""
    if not isinstance(existing, dict) or not isinstance(proposed, dict):
        raise WorkbenchError("Both existing and proposed manifests are required.")
    if existing.get("manifest_schema") != "greenco-project-manifest-v1" or proposed.get("manifest_schema") != "greenco-project-manifest-v1":
        raise WorkbenchError("Unsupported project manifest schema.")
    if existing.get("project_id") != proposed.get("project_id"):
        raise WorkbenchError("Upgrade must target the same project identity.")
    _safe_slug(existing.get("project_id"))
    old_files = _validated_manifest_files(existing)
    new_files = _validated_manifest_files(proposed)
    old_version = parse_version(existing.get("version"))
    new_version = parse_version(proposed.get("version"))
    old_tuple = (old_version.major, old_version.minor, old_version.patch)
    new_tuple = (new_version.major, new_version.minor, new_version.patch)
    if new_tuple <= old_tuple:
        raise WorkbenchError("Upgrade version must be greater than the installed version.")
    if proposed.get("parent_version") != old_version.text:
        raise WorkbenchError("Proposed version must declare the installed version as its parent.")
    added = sorted(set(new_files) - set(old_files))
    removed = sorted(set(old_files) - set(new_files))
    changed = sorted(path for path in set(old_files) & set(new_files)
                     if old_files[path] != new_files[path])
    same_major = old_version.major == new_version.major
    compatibility = "candidate_backward_compatible" if same_major and not removed else "breaking_change_review_required"
    return {
        "project_id": existing["project_id"],
        "from_version": old_version.text,
        "to_version": new_version.text,
        "change_level": "major" if old_version.major != new_version.major else ("minor" if old_version.minor != new_version.minor else "patch"),
        "added_files": added,
        "changed_files": changed,
        "removed_files": removed,
        "compatibility_assessment": compatibility,
        "migration_required": bool(removed or (old_version.major != new_version.major)),
        "preserve_existing_data": True,
        "apply_performed": False,
        "execution_enabled": False,
        "deployment_enabled": False,
    }
