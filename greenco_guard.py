"""GreenCo Guard: integrity, quarantine and verified application recovery.

This is a defense-in-depth component, not a replacement for host EDR, OS patching,
network controls, backups or human incident response. It never executes scanned
content. Recovery storage must be a private, durable mount outside the application
tree. A 32+ byte GREENCO_GUARD_KEY is required for authenticated manifests.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import shutil
import stat
import tempfile
import time

import file_scanner

MAX_PROTECTED_FILE_BYTES = 25 * 1024 * 1024
MANIFEST_VERSION = 1


class GuardError(ValueError):
    """Raised when a path, snapshot or recovery operation is unsafe."""


def _key():
    value = os.environ.get("GREENCO_GUARD_KEY", "")
    if len(value.encode("utf-8")) < 32:
        raise GuardError("GreenCo Guard requires a 32-byte-or-longer secret key.")
    return value.encode("utf-8")


def _safe_root(path):
    root = Path(path)
    if root.is_symlink():
        raise GuardError("Guard storage roots cannot be symbolic links.")
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    resolved = root.resolve(strict=True)
    if not resolved.is_dir():
        raise GuardError("Guard storage root must be a directory.")
    try:
        os.chmod(resolved, 0o700)
    except OSError:
        pass
    return resolved


def _inside(path, root):
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def _protected_path(file_path, trusted_root):
    root = Path(trusted_root)
    if root.is_symlink():
        raise GuardError("Trusted root cannot be a symbolic link.")
    root = root.resolve(strict=True)
    candidate = Path(file_path)
    if candidate.is_symlink():
        raise GuardError("Symbolic links are not eligible for protection.")
    resolved = candidate.resolve(strict=True)
    if not _inside(resolved, root) or resolved == root:
        raise GuardError("Target must be an existing file inside the trusted root.")
    if not resolved.is_file():
        raise GuardError("Only regular files can be protected.")
    # Reject symlinks in every path component, including intermediate directories.
    cursor = candidate.absolute()
    for part in (cursor, *cursor.parents):
        if part.exists() and part.is_symlink():
            raise GuardError("Symbolic links are not eligible for protection.")
        if part == Path(trusted_root).absolute():
            break
    info = resolved.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_PROTECTED_FILE_BYTES:
        raise GuardError("Target file is not regular or exceeds the protection size limit.")
    return root, resolved


def _atomic_write(destination, data, mode=0o600):
    destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, temporary = tempfile.mkstemp(prefix=".greenco-guard-", dir=str(destination.parent))
    try:
        with os.fdopen(fd, "wb") as handle:
            os.fchmod(handle.fileno(), mode)
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, destination)
        try:
            dir_fd = os.open(str(destination.parent), os.O_DIRECTORY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        except (AttributeError, OSError):
            pass
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def _manifest_signature(payload, key):
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hmac.new(key, canonical, hashlib.sha256).hexdigest()


def _snapshot_paths(recovery_root):
    root = _safe_root(recovery_root)
    blobs = _safe_root(root / "blobs")
    manifests = _safe_root(root / "manifests")
    quarantine = _safe_root(root / "quarantine")
    return root, blobs, manifests, quarantine


def scan_and_snapshot(file_path, trusted_root, recovery_root):
    """Scan a protected file; quarantine suspicious bytes or snapshot clean bytes."""
    root, target = _protected_path(file_path, trusted_root)
    data = target.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    scan = file_scanner.scan_bytes(data)
    storage, blobs, manifests, quarantine = _snapshot_paths(recovery_root)

    if scan.get("status") != "clean":
        quarantine_id = secrets.token_hex(16)
        quarantine_path = quarantine / (quarantine_id + ".bin")
        _atomic_write(quarantine_path, data)
        return {
            "status": "quarantined" if scan.get("status") != "rejected" else "rejected",
            "sha256": digest,
            "scanner": scan.get("engine", "unknown"),
            "quarantine_id": quarantine_id,
            "detail": scan.get("detail", "File was not cleared by the scanner."),
        }

    key = _key()
    snapshot_id = secrets.token_hex(16)
    blob_path = blobs / (digest + ".bin")
    if not blob_path.exists():
        _atomic_write(blob_path, data)
    payload = {
        "version": MANIFEST_VERSION,
        "snapshot_id": snapshot_id,
        "relative_path": target.relative_to(root).as_posix(),
        "sha256": digest,
        "size": len(data),
        "created_at": int(time.time()),
        "scanner": scan.get("engine", "unknown"),
    }
    signed = dict(payload, signature=_manifest_signature(payload, key))
    _atomic_write(manifests / (snapshot_id + ".json"),
                  json.dumps(signed, sort_keys=True).encode("utf-8"))
    return {"status": "protected", "snapshot_id": snapshot_id, "sha256": digest,
            "size": len(data), "scanner": scan.get("engine", "unknown")}


def verify_snapshot(snapshot_id, recovery_root):
    """Authenticate the manifest and verify the stored recovery blob digest."""
    if not isinstance(snapshot_id, str) or len(snapshot_id) != 32 or any(
        c not in "0123456789abcdef" for c in snapshot_id
    ):
        raise GuardError("Snapshot identifier is invalid.")
    _, blobs, manifests, _ = _snapshot_paths(recovery_root)
    manifest_path = manifests / (snapshot_id + ".json")
    if manifest_path.is_symlink():
        raise GuardError("Snapshot manifest cannot be a symbolic link.")
    try:
        signed = json.loads(manifest_path.read_text("utf-8"))
        signature = signed.pop("signature")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise GuardError("Snapshot manifest is missing or unreadable.") from exc
    if not hmac.compare_digest(str(signature), _manifest_signature(signed, _key())):
        raise GuardError("Snapshot manifest authentication failed.")
    if signed.get("version") != MANIFEST_VERSION or signed.get("snapshot_id") != snapshot_id:
        raise GuardError("Snapshot manifest version or identity is invalid.")
    digest = signed.get("sha256", "")
    if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise GuardError("Snapshot digest is invalid.")
    blob = blobs / (digest + ".bin")
    if blob.is_symlink() or not blob.is_file():
        raise GuardError("Recovery blob is missing or unsafe.")
    data = blob.read_bytes()
    if len(data) != signed.get("size") or not hmac.compare_digest(
        hashlib.sha256(data).hexdigest(), digest
    ):
        raise GuardError("Recovery blob integrity verification failed.")
    return signed, data


def restore_snapshot(snapshot_id, trusted_root, recovery_root):
    """Restore only an authenticated, digest-valid snapshot that scans clean."""
    manifest, data = verify_snapshot(snapshot_id, recovery_root)
    root = Path(trusted_root).resolve(strict=True)
    relative = Path(manifest["relative_path"])
    if relative.is_absolute() or ".." in relative.parts:
        raise GuardError("Snapshot target path is invalid.")
    target = root / relative
    parent = target.parent.resolve(strict=True)
    if not _inside(parent, root) or target.is_symlink():
        raise GuardError("Restore target is outside the trusted root or is a symbolic link.")
    if target.exists() and not target.is_file():
        raise GuardError("Restore target is not a regular file.")
    scan = file_scanner.scan_bytes(data)
    if scan.get("status") != "clean":
        raise GuardError("Recovery content did not pass the current malware scan.")
    _atomic_write(target, data)
    return {"status": "restored", "relative_path": relative.as_posix(),
            "sha256": manifest["sha256"], "size": len(data)}


def check_integrity(file_path, trusted_root, expected_sha256):
    """Compare a live file with an independently recorded trusted digest."""
    _, target = _protected_path(file_path, trusted_root)
    if not isinstance(expected_sha256, str) or len(expected_sha256) != 64:
        raise GuardError("Expected SHA-256 digest is invalid.")
    actual = hashlib.sha256(target.read_bytes()).hexdigest()
    return {"status": "intact" if hmac.compare_digest(actual, expected_sha256) else "changed",
            "expected_sha256": expected_sha256, "actual_sha256": actual}


def health_status(recovery_root=None):
    """Report capability/configuration without exposing secret material."""
    configured = len(os.environ.get("GREENCO_GUARD_KEY", "").encode("utf-8")) >= 32
    storage_ready = False
    if recovery_root:
        try:
            _snapshot_paths(recovery_root)
            storage_ready = True
        except (OSError, GuardError):
            storage_ready = False
    scanner = file_scanner.capability_status()
    return {
        "component": "GreenCo Guard",
        "manifest_authentication_configured": configured,
        "recovery_storage_ready": storage_ready,
        "scanner_configured": scanner["configured"],
        "fail_closed": True,
        "automatic_restore": False,
        "automatic_delete": False,
        "execution_of_scanned_files": False,
        "release_gate_ready": configured and storage_ready and scanner["configured"],
    }
