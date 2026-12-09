"""Read-only portability audit for the GreenCo Clone package.

This module checks source/config presence only. It never opens a database, writes
files, migrates data, contacts providers, or claims that persistence is durable.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Mapping

MANIFEST_RELATIVE_PATH = Path("config/clone-portability-manifest.json")
MASTER_RENDER_SERVICE_ID = "srv-dc83l9tg1s2s738k9cfg"
CLONE_RENDER_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"
CLONE_ID = "greenco-concierge-evolution-test"

# These checks cannot establish database ownership, durable storage, a restored
# backup, or live agent competency. They remain explicit migration acceptance gates.
UNVERIFIABLE_MIGRATION_GATES = (
    "Clone database isolation has not been independently proven.",
    "A Clone-only database export and restore have not been verified.",
    "Matrix contents, relationships, indexes and source provenance have not been export/restore tested.",
    "Persistent storage durability or an owner-controlled export/restore path has not been verified.",
    "All Clone agents have not passed individual post-restore acceptance tests.",
    "Website/client reconnection and rollback have not been tested on a clean host.",
)


def _clone_identity_status(env: Mapping[str, str]) -> dict:
    service_id = str(env.get("RENDER_SERVICE_ID", "")).strip()
    if service_id == MASTER_RENDER_SERVICE_ID:
        return {"recognized": False, "scope": "master", "reason": "master_identity_override"}
    if service_id == CLONE_RENDER_SERVICE_ID:
        return {"recognized": True, "scope": "clone", "reason": "known_render_clone"}
    explicit = (
        str(env.get("GREENCO_CLONE_INTERNAL_MODE", "")).strip().lower() == "true"
        and str(env.get("GREENCO_CLONE_ID", "")).strip() == CLONE_ID
    )
    return {
        "recognized": explicit,
        "scope": "clone" if explicit else "local",
        "reason": "explicit_migrated_clone_identity" if explicit else "clone_identity_not_configured",
    }


def inspect_package(root: str | Path | None = None,
                    environ: Mapping[str, str] | None = None) -> dict:
    """Return a secret-free source/config inventory and honest migration blockers."""
    package_root = Path(root or Path(__file__).resolve().parent).resolve()
    env = os.environ if environ is None else environ
    manifest_path = package_root / MANIFEST_RELATIVE_PATH
    if not manifest_path.is_file():
        return {
            "package_id": CLONE_ID,
            "manifest_present": False,
            "migration_ready": False,
            "blockers": ["Clone portability manifest is missing."],
            "secret_values_returned": False,
        }
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {
            "package_id": CLONE_ID,
            "manifest_present": True,
            "migration_ready": False,
            "blockers": ["Clone portability manifest could not be read as valid JSON."],
            "secret_values_returned": False,
        }

    core_files = manifest.get("core_files", [])
    knowledge_roots = manifest.get("knowledge_roots", [])
    missing_files = [
        item for item in core_files
        if not isinstance(item, str) or not (package_root / item).is_file()
    ]
    missing_roots = [
        item for item in knowledge_roots
        if not isinstance(item, str) or not (package_root / item.rstrip("/")).is_dir()
    ]
    website_assets = manifest.get("website_branch_assets", [])
    missing_website_assets = [
        item for item in website_assets
        if not isinstance(item, str) or not (package_root / item).is_file()
    ]
    deployment_adapters = manifest.get("deployment_adapters", [])
    missing_deployment_adapters = [
        item for item in deployment_adapters
        if not isinstance(item, str) or not (package_root / item).is_file()
    ]
    legacy_master_modules = manifest.get("legacy_master_compatibility_modules", [])
    missing_legacy_master_modules = [
        item for item in legacy_master_modules
        if not isinstance(item, str) or not (package_root / item).is_file()
    ]
    identity = _clone_identity_status(env)
    required_keys = (
        "DATABASE_URL", "GREENCO_CLONE_INTERFACE_TOKEN", "GREENCO_MATRIX_OWNER",
        "GREENCO_CLONE_MATRIX_ISOLATED", "GREENCO_CLONE_DATABASE_NAME",
        "GREENCO_INTERNAL_PROGRESS_LOG_PATH", "GREENCO_CLONE_PUBLIC_HOST",
        "GREENCO_CLONE_ALLOWED_ORIGINS",
    )
    missing_keys = [key for key in required_keys if not str(env.get(key, "")).strip()]
    matrix_owner_ready = str(env.get("GREENCO_MATRIX_OWNER", "")).strip().lower() == "clone"
    database_isolation_declared = str(env.get("GREENCO_CLONE_MATRIX_ISOLATED", "")).strip().lower() == "true"
    clone_database_name_configured = bool(str(env.get("GREENCO_CLONE_DATABASE_NAME", "")).strip())
    progress_path_configured = bool(str(env.get("GREENCO_INTERNAL_PROGRESS_LOG_PATH", "")).strip())
    storage_persistent_declared = str(env.get("GREENCO_STORAGE_PERSISTENT", "")).strip().lower() == "true"
    storage_restart_verified = str(env.get("GREENCO_STORAGE_PERSISTENCE_VERIFIED", "")).strip().lower() == "true"
    website_origin_ready = bool(str(env.get("GREENCO_CLONE_ALLOWED_ORIGINS", "")).strip())
    public_host_ready = bool(str(env.get("GREENCO_CLONE_PUBLIC_HOST", "")).strip())

    blockers = []
    if missing_files:
        blockers.append("Required program files are missing: " + ", ".join(missing_files))
    if missing_roots:
        blockers.append("Required knowledge roots are missing: " + ", ".join(missing_roots))
    if missing_website_assets:
        blockers.append("Website branch assets are missing: " + ", ".join(missing_website_assets))
    if missing_deployment_adapters:
        blockers.append("Deployment adapters are missing: " + ", ".join(missing_deployment_adapters))
    if missing_legacy_master_modules:
        blockers.append("Legacy compatibility modules imported by the shared app are missing: " + ", ".join(missing_legacy_master_modules))
    if not identity["recognized"]:
        blockers.append("Runtime is not positively identified as the Clone.")
    if missing_keys:
        blockers.append("Required configuration keys are not configured: " + ", ".join(missing_keys))
    if not matrix_owner_ready:
        blockers.append("GREENCO_MATRIX_OWNER must be set to clone before Matrix writes are enabled.")
    if not database_isolation_declared:
        blockers.append("GREENCO_CLONE_MATRIX_ISOLATED must be explicitly true before any Clone database access is enabled.")
    if not clone_database_name_configured:
        blockers.append("GREENCO_CLONE_DATABASE_NAME must identify the dedicated Clone database; each connection verifies current_database() before use.")
    if not progress_path_configured:
        blockers.append("A Clone-owned progress-ledger storage path has not been configured.")
    if not public_host_ready:
        blockers.append("GREENCO_CLONE_PUBLIC_HOST must identify the exact HTTPS Clone host.")
    if not website_origin_ready:
        blockers.append("GREENCO_CLONE_ALLOWED_ORIGINS must list the separate website origin before iframe embedding is enabled.")
    if not storage_persistent_declared:
        blockers.append("Persistent storage has not been explicitly declared; local ledger files may be lost when the host is replaced.")
    if not storage_restart_verified:
        blockers.append("Persistent storage has not passed a write, restart and read-back verification.")
    blockers.extend(UNVERIFIABLE_MIGRATION_GATES)

    return {
        "package_id": CLONE_ID,
        "manifest_present": True,
        "manifest_version": manifest.get("schema_version"),
        "source_inventory": {
            "required_file_count": len(core_files),
            "missing_files": missing_files,
            "knowledge_roots": knowledge_roots,
            "missing_knowledge_roots": missing_roots,
            "website_branch_assets": website_assets,
            "missing_website_branch_assets": missing_website_assets,
            "deployment_adapters": deployment_adapters,
            "missing_deployment_adapters": missing_deployment_adapters,
            "legacy_master_compatibility_modules": legacy_master_modules,
            "missing_legacy_master_compatibility_modules": missing_legacy_master_modules,
            "repository_checkout_required": bool(manifest.get("repository_checkout_required", True)),
            "complete": not missing_files and not missing_roots and not missing_website_assets and not missing_deployment_adapters and not missing_legacy_master_modules,
        },
        "runtime_identity": identity,
        "configuration": {
            "required_keys": list(required_keys),
            "missing_keys": missing_keys,
            "matrix_owner_ready": matrix_owner_ready,
            "database_isolation_declared": database_isolation_declared,
            "clone_database_name_configured": clone_database_name_configured,
            "progress_path_configured": progress_path_configured,
            "storage_persistent_declared": storage_persistent_declared,
            "storage_restart_verified": storage_restart_verified,
            "public_host_ready": public_host_ready,
            "website_origin_ready": website_origin_ready,
            "secret_values_returned": False,
        },
        "migration_ready": False,
        "blockers": blockers,
        "note": "Source/config inventory is not proof of a successful backup, restore, database boundary, persistent disk, or live agent operation.",
        "secret_values_returned": False,
    }
