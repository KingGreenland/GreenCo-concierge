"""Create a secret-safe source export of the GreenCo Clone program.

This exports source, knowledge, website client assets, tests, and the local
progress ledger when it is inside the package root. It never connects to a
database, exports Master records, or claims to be a complete data migration.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

import greenco_portability

MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_ARCHIVE_BYTES = 250 * 1024 * 1024
EXCLUDED_PARTS = {
    ".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".mypy_cache",
    "node_modules", ".render", ".idea", ".vscode",
}
SECRET_NAMES = {
    ".env", ".env.local", ".env.production", "credentials.json",
    "service-account.json", "secrets.json",
}
SECRET_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".keystore"}


class CloneExportError(RuntimeError):
    """Raised when a safe Clone source export cannot be created."""


def _safe_relative(value: str) -> Path:
    candidate = PurePosixPath(value)
    if candidate.is_absolute() or not candidate.parts or any(part in {"..", "."} for part in candidate.parts):
        raise CloneExportError("Manifest contains an unsafe package path.")
    return Path(*candidate.parts)


def _is_secret_path(path: Path) -> bool:
    lowered = path.name.lower()
    return (
        lowered in SECRET_NAMES
        or lowered.startswith(".env.")
        or path.suffix.lower() in SECRET_SUFFIXES
        or any(part.lower() in {"secrets", "credentials", "private_keys"} for part in path.parts)
    )


def _collect_files(root: Path, manifest: dict) -> list[Path]:
    selected: set[Path] = set()
    for key in (
        "core_files", "website_branch_assets", "deployment_adapters",
        "legacy_master_compatibility_modules",
    ):
        for value in manifest.get(key, []):
            if not isinstance(value, str):
                raise CloneExportError("Manifest file lists must contain only paths.")
            selected.add(_safe_relative(value))

    for root_name in manifest.get("knowledge_roots", []):
        if not isinstance(root_name, str):
            raise CloneExportError("Knowledge roots must be path strings.")
        relative = _safe_relative(root_name.rstrip("/"))
        folder = root / relative
        if folder.is_dir():
            for item in folder.rglob("*"):
                if item.is_file():
                    selected.add(item.relative_to(root))

    for folder_name in ("tests", "browser_tests", "docs"):
        folder = root / folder_name
        if folder.is_dir():
            for item in folder.rglob("*"):
                if item.is_file():
                    selected.add(item.relative_to(root))

    workflow_folder = root / ".github" / "workflows"
    if workflow_folder.is_dir():
        for item in workflow_folder.rglob("*"):
            if item.is_file():
                selected.add(item.relative_to(root))

    selected.add(Path("config/clone-portability-manifest.json"))
    selected.add(Path("render.yaml"))
    selected.add(Path("openapi-clone-interface.yaml"))

    result = []
    total = 0
    for relative in sorted(selected, key=lambda item: item.as_posix()):
        if _is_secret_path(relative) or any(part in EXCLUDED_PARTS for part in relative.parts):
            continue
        source = (root / relative).resolve()
        try:
            source.relative_to(root)
        except ValueError:
            raise CloneExportError("A selected source path resolves outside the Clone package.")
        if not source.is_file():
            raise CloneExportError("Required Clone source file is missing: " + relative.as_posix())
        size = source.stat().st_size
        if size > MAX_FILE_BYTES:
            raise CloneExportError("Source file exceeds the safe export size limit: " + relative.as_posix())
        total += size
        if total > MAX_ARCHIVE_BYTES:
            raise CloneExportError("Clone source package exceeds the safe export size limit.")
        result.append(relative)
    return result


def build_source_export(root: str | Path, output_path: str | Path,
                        environ: dict | None = None) -> dict:
    """Write a checksummed source archive without database access or secret values."""
    package_root = Path(root).resolve()
    env = os.environ if environ is None else environ
    identity = greenco_portability._clone_identity_status(env)
    if not identity.get("recognized") or identity.get("scope") != "clone":
        raise CloneExportError("Export is restricted to an explicitly identified Clone runtime.")

    manifest_path = package_root / greenco_portability.MANIFEST_RELATIVE_PATH
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CloneExportError("Clone portability manifest is missing or invalid.") from exc

    files = _collect_files(package_root, manifest)
    output = Path(output_path).expanduser().resolve()
    if output == package_root or package_root in output.parents:
        raise CloneExportError("Export archive must be written outside the source package.")
    output.parent.mkdir(parents=True, exist_ok=True)

    included = []
    legacy_modules = list(manifest.get("legacy_master_compatibility_modules", []))
    blockers = [
        "Database contents and Matrix records are not included; database isolation remains unverified.",
        "Legacy Master compatibility source modules are included because the shared app still imports them; they are not active Clone identities and must be removed after the app is fully separated.",
        "Persistent storage and a full backup/restore have not been verified.",
        "Provider secret values must be transferred separately through a secure secret manager.",
        "A source export is not proof that the restored Clone starts or that every agent passes acceptance.",
    ]
    progress_path = Path(env.get("GREENCO_INTERNAL_PROGRESS_LOG_PATH", "data/operations/internal_progress.jsonl"))
    if not progress_path.is_absolute():
        progress_path = package_root / progress_path
    progress_path = progress_path.resolve()
    try:
        progress_path.relative_to(package_root)
        if progress_path.is_file() and not _is_secret_path(progress_path):
            relative = progress_path.relative_to(package_root)
            if relative not in files:
                files.append(relative)
    except ValueError:
        blockers.append("The configured progress ledger is outside the source root and was not copied into this archive.")

    checksum_map = {}
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(prefix="greenco-clone-export-", suffix=".zip",
                                         dir=output.parent, delete=False) as temp:
            temp_path = Path(temp.name)
        with zipfile.ZipFile(temp_path, "w", compression=zipfile.ZIP_DEFLATED,
                             compresslevel=6) as archive:
            for relative in sorted(set(files), key=lambda item: item.as_posix()):
                source = (package_root / relative).resolve()
                try:
                    source.relative_to(package_root)
                except ValueError:
                    continue
                if not source.is_file() or _is_secret_path(relative):
                    continue
                data = source.read_bytes()
                digest = hashlib.sha256(data).hexdigest()
                checksum_map[relative.as_posix()] = digest
                archive.writestr(relative.as_posix(), data)
                included.append(relative.as_posix())

            export_manifest = {
                "schema_version": "1.0",
                "package_id": greenco_portability.CLONE_ID,
                "program_role": "portable_concierge_brain",
                "created_at": datetime.now(timezone.utc).isoformat(),
                "runtime_scope": "clone",
                "master_included": False,
                "legacy_master_compatibility_code_included": bool(legacy_modules),
                "legacy_master_compatibility_modules": legacy_modules,
                "database_export_included": False,
                "matrix_export_included": False,
                "secrets_included": False,
                "included_file_count": len(included),
                "included_files": included,
                "sha256": checksum_map,
                "blockers": blockers,
                "restore_acceptance_required": True,
            }
            archive.writestr(
                "EXPORT-MANIFEST.json",
                json.dumps(export_manifest, indent=2, sort_keys=True) + "\n",
            )
        if temp_path.stat().st_size > MAX_ARCHIVE_BYTES:
            raise CloneExportError("Compressed export exceeds the safe archive size limit.")
        os.replace(temp_path, output)
        archive_hash = hashlib.sha256(output.read_bytes()).hexdigest()
        return {
            "status": "source_export_created",
            "path": str(output),
            "included_file_count": len(included),
            "archive_bytes": output.stat().st_size,
            "archive_sha256": archive_hash,
            "database_export_included": False,
            "secrets_included": False,
            "master_included": False,
            "legacy_master_compatibility_code_included": bool(legacy_modules),
            "blockers": blockers,
        }
    except Exception:
        if temp_path and temp_path.exists():
            temp_path.unlink()
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a secret-safe GreenCo Clone source export.")
    parser.add_argument("--output", required=True, help="Destination ZIP path outside the source tree.")
    args = parser.parse_args()
    result = build_source_export(Path(__file__).resolve().parent, args.output)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
