"""Build a portable, source-only GreenCo Clone bundle from the runtime manifest.

The builder packages only manifest-listed files after integrity verification. It
never includes secrets, user data, databases, .git history, or paid resources.
It does not install dependencies, execute project code, access a network, or deploy.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import tempfile
import zipfile
from pathlib import Path
from typing import Any

try:
    from scripts.verify_clone_bundle import verify_bundle, _contained_file
except ModuleNotFoundError:
    from verify_clone_bundle import verify_bundle, _contained_file

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_NAME = "greenco-clone-source-bundle.zip"


class BundleBuildError(RuntimeError):
    pass


def build_bundle(repository_root: str | Path = DEFAULT_ROOT,
                 output_path: str | Path | None = None,
                 *, overwrite: bool = False) -> dict:
    root = Path(repository_root)
    if root.is_symlink() or not root.is_dir():
        raise BundleBuildError("Clone repository root is invalid.")
    root = root.resolve()
    report = verify_bundle(root)
    if report.get("integrity_passed") is not True:
        raise BundleBuildError("Source bundle integrity failed: " + ",".join(report.get("errors", [])))

    verified_by_path = {
        item.get("path"): item for item in report.get("verified_files", [])
        if isinstance(item, dict) and isinstance(item.get("path"), str)
    }
    manifest_path = _contained_file(root, "CLONE_RUNTIME_MANIFEST.json")
    expected_manifest = verified_by_path.get("CLONE_RUNTIME_MANIFEST.json")
    if manifest_path is None or expected_manifest is None:
        raise BundleBuildError("Portable runtime manifest is missing or absent from the verified inventory.")
    manifest_bytes = manifest_path.read_bytes()
    if (len(manifest_bytes) != expected_manifest.get("size_bytes")
            or hashlib.sha256(manifest_bytes).hexdigest() != expected_manifest.get("sha256")):
        raise BundleBuildError("Portable manifest changed during bundle creation.")
    manifest = json.loads(manifest_bytes.decode("utf-8"))
    required_files = manifest.get("required_files")
    if not isinstance(required_files, list) or not required_files:
        raise BundleBuildError("Portable manifest has no required source inventory.")

    if output_path is None:
        output = Path(tempfile.gettempdir()) / DEFAULT_OUTPUT_NAME
    else:
        output = Path(output_path)
    if output.is_symlink():
        raise BundleBuildError("Bundle output path cannot be a symlink.")
    if output.name in {"", ".", ".."} or output.suffix.lower() != ".zip":
        raise BundleBuildError("Bundle output must be a named .zip file.")
    output_parent = output.parent.resolve()
    if not output_parent.is_dir():
        raise BundleBuildError("Bundle output directory must already exist.")
    output = output_parent / output.name
    if output == root or root in output.parents:
        raise BundleBuildError("Bundle output must be outside the source repository.")
    if output.exists() and not overwrite:
        raise BundleBuildError("Bundle output already exists; choose a new path or explicitly allow overwrite.")

    files = []
    for relative in sorted(set(required_files)):
        source = _contained_file(root, relative)
        if source is None:
            raise BundleBuildError("Manifest-listed file became missing or unsafe: " + str(relative))
        content = source.read_bytes()
        expected = verified_by_path.get(relative)
        if (expected is None or len(content) != expected.get("size_bytes")
                or hashlib.sha256(content).hexdigest() != expected.get("sha256")):
            raise BundleBuildError("Source changed after integrity verification: " + str(relative))
        files.append((relative, content))

    manifest_sha = hashlib.sha256(manifest_bytes).hexdigest()
    build_report = {
        "schema_version": "greenco.clone-bundle-build-report.v1",
        "service_scope": "clone",
        "source_branch": manifest.get("source_branch"),
        "manifest_sha256": manifest_sha,
        "file_count": len(files),
        "release_ready": report.get("release_ready") is True,
        "integrity_passed": True,
        "acceptance": report.get("acceptance", {}),
        "secrets_included": False,
        "user_data_included": False,
        "database_contents_included": False,
        "git_history_included": False,
        "project_code_executed": False,
        "network_accessed": False,
        "database_accessed": False,
        "deployment_performed": False,
    }
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix=".greenco-clone-bundle-", suffix=".tmp",
            dir=str(output_parent), delete=False,
        ) as temp_file:
            temp_path = Path(temp_file.name)
        with zipfile.ZipFile(temp_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for relative, content in files:
                info = zipfile.ZipInfo(relative, date_time=(2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                archive.writestr(info, content)
            info = zipfile.ZipInfo("BUNDLE_BUILD_REPORT.json", date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, json.dumps(build_report, indent=2, sort_keys=True) + "\n")
        if output.exists() and overwrite:
            output.unlink()
        os.replace(temp_path, output)
        temp_path = None
    finally:
        if temp_path is not None:
            try:
                temp_path.unlink()
            except OSError:
                pass

    bundle_bytes = output.read_bytes()
    return {
        **build_report,
        "output_path": str(output),
        "size_bytes": len(bundle_bytes),
        "bundle_sha256": hashlib.sha256(bundle_bytes).hexdigest(),
        "repository_mutated": False,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Build a source-only portable GreenCo Clone ZIP.")
    parser.add_argument("--root", default=str(DEFAULT_ROOT), help="Path to the Clone source repository.")
    parser.add_argument("--output", default=None, help="ZIP output path outside the repository.")
    parser.add_argument("--overwrite", action="store_true", help="Allow replacing an existing output ZIP.")
    args = parser.parse_args(argv)
    try:
        report = build_bundle(args.root, args.output, overwrite=args.overwrite)
    except (BundleBuildError, OSError, ValueError) as exc:
        print(json.dumps({"built": False, "error": str(exc)[:300]}, indent=2))
        return 1
    print(json.dumps({"built": True, **report}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
