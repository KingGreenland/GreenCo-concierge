"""Versioned, fail-closed extension registry for GreenCo Concierge.

Manifests are metadata only. This module never imports, downloads, evaluates, or
executes extension code. Trusted handlers must be registered by application code
and remain disabled until an administrator explicitly approves and enables them.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any, Callable, Mapping

EXTENSION_API_VERSION = "1.0"
EXTENSION_ID = re.compile(r"^[a-z][a-z0-9_]{1,63}$")
SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-[0-9A-Za-z.-]+)?$")
ALLOWED_PERMISSIONS = frozenset({
    "profile.read", "profile.write", "files.read", "files.write",
    "network.http", "browser.control", "database.read", "database.write",
    "payments.read", "payments.write", "investments.read", "investments.trade",
    "device.read", "device.control", "plant.telemetry.read", "plant.control",
})


class ExtensionError(ValueError):
    """Base error for invalid or unavailable extensions."""


class ExtensionPermissionError(ExtensionError):
    """Raised when an extension lacks approval or a granted permission."""


@dataclass(frozen=True)
class ExtensionManifest:
    extension_id: str
    name: str
    version: str
    api_version: str
    description: str
    capabilities: tuple[str, ...] = ()
    permissions: tuple[str, ...] = ()
    dependencies: Mapping[str, str] | None = None

    @classmethod
    def from_mapping(cls, raw: Mapping[str, Any]) -> "ExtensionManifest":
        if not isinstance(raw, Mapping):
            raise ExtensionError("Extension manifest must be an object.")
        extension_id = raw.get("id")
        if not isinstance(extension_id, str) or not EXTENSION_ID.fullmatch(extension_id):
            raise ExtensionError("Extension id must be lowercase snake_case (2-64 characters).")
        name = _bounded_text(raw.get("name"), "name", 100, required=True)
        description = _bounded_text(raw.get("description", ""), "description", 1000)
        version = _bounded_text(raw.get("version"), "version", 64, required=True)
        api_version = _bounded_text(raw.get("api_version"), "api_version", 32, required=True)
        if not SEMVER.fullmatch(version):
            raise ExtensionError("Extension version must use semantic versioning (MAJOR.MINOR.PATCH).")
        if api_version != EXTENSION_API_VERSION:
            raise ExtensionError(f"Unsupported extension API version: {api_version}.")
        capabilities = _string_tuple(raw.get("capabilities", ()), "capabilities", 40, 80)
        permissions = _string_tuple(raw.get("permissions", ()), "permissions", 40, 80)
        unknown = set(permissions) - ALLOWED_PERMISSIONS
        if unknown:
            raise ExtensionError("Unknown permissions: " + ", ".join(sorted(unknown)))
        dependencies = raw.get("dependencies", {})
        if not isinstance(dependencies, Mapping) or len(dependencies) > 30:
            raise ExtensionError("dependencies must be an object with at most 30 entries.")
        clean_dependencies = {}
        for dependency_id, minimum in dependencies.items():
            if not isinstance(dependency_id, str) or not EXTENSION_ID.fullmatch(dependency_id):
                raise ExtensionError("Dependency ids must be valid extension ids.")
            if not isinstance(minimum, str) or not SEMVER.fullmatch(minimum):
                raise ExtensionError(f"Dependency {dependency_id} must specify a semantic version.")
            clean_dependencies[dependency_id] = minimum
        return cls(extension_id, name, version, api_version, description,
                   capabilities, permissions, clean_dependencies)


def _bounded_text(value: Any, field: str, limit: int, required: bool = False) -> str:
    if not isinstance(value, str):
        raise ExtensionError(f"{field} must be text.")
    value = value.strip()
    if required and not value:
        raise ExtensionError(f"{field} is required.")
    if len(value) > limit:
        raise ExtensionError(f"{field} exceeds {limit} characters.")
    return value


def _string_tuple(value: Any, field: str, count_limit: int, length_limit: int) -> tuple[str, ...]:
    if not isinstance(value, (list, tuple)) or len(value) > count_limit:
        raise ExtensionError(f"{field} must be a list of at most {count_limit} values.")
    result = []
    for item in value:
        if not isinstance(item, str) or not item.strip() or len(item.strip()) > length_limit:
            raise ExtensionError(f"Each {field} entry must be non-empty short text.")
        cleaned = item.strip()
        if cleaned not in result:
            result.append(cleaned)
    return tuple(result)


def _version_tuple(value: str) -> tuple[int, int, int]:
    match = SEMVER.fullmatch(value)
    if not match:
        raise ExtensionError("Invalid semantic version.")
    return tuple(int(part) for part in match.groups())


class ExtensionRegistry:
    """In-memory registry. Persistence and admin authentication are host concerns."""

    def __init__(self, api_version: str = EXTENSION_API_VERSION):
        self.api_version = api_version
        self._manifests: dict[str, ExtensionManifest] = {}
        self._approved_by: dict[str, str] = {}
        self._enabled: dict[str, frozenset[str]] = {}
        self._handlers: dict[tuple[str, str], Callable[..., Any]] = {}

    def register_manifest(self, raw: Mapping[str, Any] | ExtensionManifest) -> ExtensionManifest:
        manifest = raw if isinstance(raw, ExtensionManifest) else ExtensionManifest.from_mapping(raw)
        if manifest.api_version != self.api_version:
            raise ExtensionError("Extension API version is incompatible with this Concierge.")
        existing = self._manifests.get(manifest.extension_id)
        if existing and _version_tuple(manifest.version) <= _version_tuple(existing.version):
            raise ExtensionError("An upgrade must use a strictly newer extension version.")
        if manifest.extension_id in self._enabled:
            raise ExtensionError("Disable the current extension version before upgrading it.")
        self._manifests[manifest.extension_id] = manifest
        self._approved_by.pop(manifest.extension_id, None)
        return manifest

    def register_trusted_handler(self, extension_id: str, version: str,
                                 handler: Callable[..., Any]) -> None:
        if extension_id not in self._manifests:
            raise ExtensionError("Register the extension manifest before its handler.")
        if self._manifests[extension_id].version != version:
            raise ExtensionError("Handler version must exactly match the registered manifest.")
        if not callable(handler):
            raise ExtensionError("Extension handler must be callable.")
        self._handlers[(extension_id, version)] = handler

    def approve(self, extension_id: str, approved_by: str) -> None:
        if extension_id not in self._manifests:
            raise ExtensionError("Unknown extension.")
        approver = _bounded_text(approved_by, "approved_by", 120, required=True)
        self._approved_by[extension_id] = approver

    def enable(self, extension_id: str, granted_permissions: tuple[str, ...] | list[str] = ()) -> None:
        manifest = self._require_manifest(extension_id)
        if extension_id not in self._approved_by:
            raise ExtensionPermissionError("Extension requires explicit administrator approval.")
        handler_key = (extension_id, manifest.version)
        if handler_key not in self._handlers:
            raise ExtensionError("No trusted application handler is registered for this version.")
        granted = frozenset(_string_tuple(granted_permissions, "granted_permissions", 40, 80))
        if not granted.issubset(set(manifest.permissions)):
            raise ExtensionPermissionError("Granted permissions must be declared in the manifest.")
        for dependency_id, minimum in (manifest.dependencies or {}).items():
            dependency = self._require_manifest(dependency_id)
            if dependency_id not in self._enabled:
                raise ExtensionError(f"Required extension is not enabled: {dependency_id}.")
            if _version_tuple(dependency.version) < _version_tuple(minimum):
                raise ExtensionError(f"Dependency {dependency_id} does not meet minimum version {minimum}.")
        self._enabled[extension_id] = granted

    def disable(self, extension_id: str) -> None:
        self._require_manifest(extension_id)
        self._enabled.pop(extension_id, None)

    def invoke(self, extension_id: str, *, required_permissions: tuple[str, ...] = (),
               context: Mapping[str, Any] | None = None, **kwargs: Any) -> Any:
        manifest = self._require_manifest(extension_id)
        granted = self._enabled.get(extension_id)
        if granted is None:
            raise ExtensionPermissionError("Extension is not enabled.")
        missing = set(required_permissions) - granted
        if missing:
            raise ExtensionPermissionError("Missing granted permissions: " + ", ".join(sorted(missing)))
        handler = self._handlers.get((extension_id, manifest.version))
        if handler is None:
            raise ExtensionError("Trusted handler is unavailable.")
        return handler(context=dict(context or {}), **kwargs)

    def status(self, extension_id: str) -> dict[str, Any]:
        manifest = self._require_manifest(extension_id)
        return {
            "id": manifest.extension_id,
            "name": manifest.name,
            "version": manifest.version,
            "api_version": manifest.api_version,
            "approved": extension_id in self._approved_by,
            "enabled": extension_id in self._enabled,
            "granted_permissions": sorted(self._enabled.get(extension_id, ())),
            "capabilities": list(manifest.capabilities),
        }

    def list_extensions(self) -> list[dict[str, Any]]:
        return [self.status(extension_id) for extension_id in sorted(self._manifests)]

    def _require_manifest(self, extension_id: str) -> ExtensionManifest:
        try:
            return self._manifests[extension_id]
        except KeyError as exc:
            raise ExtensionError(f"Unknown extension: {extension_id}.") from exc
