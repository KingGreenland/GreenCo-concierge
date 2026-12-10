"""Encrypted, integrity-checked archive packing for Clone Librarian storage.

Keys are injected by the caller from a managed secret provider. This module never
stores or logs key material. Restore is staged and published only after all member
paths, sizes and hashes have been verified.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

MAGIC = b"GCARCH1\x00"
MANIFEST_NAME = "__greenco_archive_manifest__.json"
MAX_MEMBERS = 1000
MAX_MEMBER_BYTES = 20 * 1024 * 1024
MAX_TOTAL_BYTES = 100 * 1024 * 1024
MAX_ARCHIVE_BYTES = 128 * 1024 * 1024
MAX_EXPANSION_RATIO = 100


class ArchiveError(ValueError):
    """Raised when an archive cannot be safely packed or restored."""


def _key_ok(key: bytes) -> None:
    if not isinstance(key, bytes) or len(key) != 32:
        raise ArchiveError("AES-256-GCM key must be exactly 32 bytes")


def _safe_name(name: str) -> str:
    if not isinstance(name, str) or not name or "\\" in name or "\x00" in name:
        raise ArchiveError("invalid archive member path")
    path = PurePosixPath(name)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise ArchiveError("unsafe archive member path")
    normalized = path.as_posix()
    if normalized == MANIFEST_NAME:
        raise ArchiveError("reserved archive member path")
    return normalized


def _read_source(root: Path, relative: str) -> bytes:
    name = _safe_name(relative)
    candidate = root
    parts = PurePosixPath(name).parts
    try:
        for index, part in enumerate(parts):
            candidate = candidate / part
            info = candidate.lstat()
            if stat.S_ISLNK(info.st_mode):
                raise ArchiveError("source path contains a symlink")
            if index < len(parts) - 1 and not stat.S_ISDIR(info.st_mode):
                raise ArchiveError("source path parent is not a directory")
    except OSError as exc:
        raise ArchiveError("source member missing or unreadable") from exc
    if not stat.S_ISREG(info.st_mode):
        raise ArchiveError("source member must be a regular non-symlink file")
    if info.st_size <= 0 or info.st_size > MAX_MEMBER_BYTES:
        raise ArchiveError("source member size outside allowed bounds")
    try:
        fd = os.open(candidate, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as stream:
            raw = stream.read(MAX_MEMBER_BYTES + 1)
    except OSError as exc:
        raise ArchiveError("source member could not be safely opened") from exc
    if len(raw) != info.st_size or len(raw) > MAX_MEMBER_BYTES:
        raise ArchiveError("source member changed or exceeded size limit")
    return raw


def pack_archive(*, source_root: str | os.PathLike, members: list[dict[str, str]],
                 output_path: str | os.PathLike, key: bytes, key_ref: str,\n                 archive_id: str) -> dict[str, Any]:
    """Pack approved files into an authenticated encrypted archive.

    Each descriptor requires path, document_id and version_id. The caller must
    supply only Librarian-approved content. The output path must not exist.
    """
    _key_ok(key)
    if not isinstance(key_ref, str) or not key_ref.strip() or len(key_ref) > 240:
        raise ArchiveError("managed encryption key reference is required")
    if not isinstance(archive_id, str) or not archive_id.strip() or len(archive_id) > 160:
        raise ArchiveError("archive_id is required")
    if not isinstance(members, list) or not 1 <= len(members) <= MAX_MEMBERS:
        raise ArchiveError("member count outside allowed bounds")
    root = Path(source_root).resolve(strict=True)
    if not root.is_dir():
        raise ArchiveError("source_root must be a directory")
    output = Path(output_path).absolute()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists() or output.is_symlink():
        raise ArchiveError("archive destination already exists")

    seen: set[str] = set()
    manifest_members = []
    payloads: list[tuple[str, bytes]] = []
    total = 0
    for item in members:
        if not isinstance(item, dict):
            raise ArchiveError("member descriptor must be an object")
        name = _safe_name(item.get("path"))
        if name in seen:
            raise ArchiveError("duplicate archive member path")
        seen.add(name)
        document_id, version_id = item.get("document_id"), item.get("version_id")
        if not all(isinstance(v, str) and v.strip() and len(v) <= 200
                   for v in (document_id, version_id)):
            raise ArchiveError("document_id and version_id are required")
        raw = _read_source(root, name)
        total += len(raw)
        if total > MAX_TOTAL_BYTES:
            raise ArchiveError("total uncompressed size exceeds limit")
        manifest_members.append({
            "path": name, "document_id": document_id, "version_id": version_id,
            "source_id": item.get("source_id"),
            "retention_class": item.get("retention_class", "knowledge"),
            "size": len(raw), "sha256": hashlib.sha256(raw).hexdigest()
        })
        payloads.append((name, raw))

    manifest = {
        "format": "greenco-librarian-archive", "format_version": 1,
        "archive_id": archive_id, "compression": "ZIP_DEFLATED",
        "encryption": "AES-256-GCM", "key_ref": key_ref,
        "archive_created_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "member_count": len(payloads),
        "total_uncompressed_bytes": total, "members": manifest_members
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        zf.writestr(MANIFEST_NAME, json.dumps(
            manifest, sort_keys=True, separators=(",", ":")).encode("utf-8"))
        for name, raw in payloads:
            zf.writestr(name, raw)
    plaintext = buffer.getvalue()
    if len(plaintext) > MAX_ARCHIVE_BYTES:
        raise ArchiveError("compressed archive exceeds size limit")

    nonce = os.urandom(12)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, MAGIC)
    envelope = MAGIC + nonce + ciphertext
    if len(envelope) > MAX_ARCHIVE_BYTES:
        raise ArchiveError("encrypted archive exceeds size limit")

    fd, temp_name = tempfile.mkstemp(prefix=".greenco-pack-", dir=str(output.parent))
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(envelope)
            stream.flush()
            os.fsync(stream.fileno())
        # Hard-link publication is atomic and refuses to overwrite a path created concurrently.
        os.link(temp_name, output)
        os.unlink(temp_name)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise

    return {
        "archive_id": archive_id, "archive_path": str(output),
        "archive_sha256": hashlib.sha256(envelope).hexdigest(),
        "encrypted_bytes": len(envelope), "uncompressed_bytes": total,
        "member_count": len(payloads), "manifest": manifest
    }


def _decode_archive(archive_path: str | os.PathLike, key: bytes) -> tuple[dict, dict[str, bytes]]:
    _key_ok(key)
    path = Path(archive_path)
    try:
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
            raise ArchiveError("archive must be a regular non-symlink file")
        if info.st_size <= len(MAGIC) + 12 + 16 or info.st_size > MAX_ARCHIVE_BYTES:
            raise ArchiveError("archive size outside allowed bounds")
        envelope = path.read_bytes()
    except OSError as exc:
        raise ArchiveError("archive missing or unreadable") from exc
    if not envelope.startswith(MAGIC):
        raise ArchiveError("unknown archive format")
    nonce = envelope[len(MAGIC):len(MAGIC) + 12]
    ciphertext = envelope[len(MAGIC) + 12:]
    try:
        plaintext = AESGCM(key).decrypt(nonce, ciphertext, MAGIC)
    except Exception as exc:
        raise ArchiveError("archive authentication failed") from exc

    try:
        with zipfile.ZipFile(io.BytesIO(plaintext), "r") as zf:
            infos = zf.infolist()
            names = [entry.filename for entry in infos]
            if len(names) != len(set(names)) or MANIFEST_NAME not in names:
                raise ArchiveError("archive has duplicate paths or no manifest")
            if len(infos) > MAX_MEMBERS + 1:
                raise ArchiveError("archive member count exceeds limit")
            for entry in infos:
                if entry.filename != MANIFEST_NAME:
                    _safe_name(entry.filename)
                mode = (entry.external_attr >> 16) & 0xFFFF
                file_type = stat.S_IFMT(mode)
                if stat.S_ISLNK(mode) or file_type not in (0, stat.S_IFREG, stat.S_IFDIR):
                    raise ArchiveError("archive contains a link or special file")
                if entry.file_size > MAX_MEMBER_BYTES or entry.file_size > max(
                    1, entry.compress_size
                ) * MAX_EXPANSION_RATIO:
                    raise ArchiveError("archive member exceeds size or expansion limit")

            manifest = json.loads(zf.read(MANIFEST_NAME).decode("utf-8"))
            if manifest.get("format") != "greenco-librarian-archive" or manifest.get("format_version") != 1:
                raise ArchiveError("unsupported archive manifest")
            expected = manifest.get("members")
            if not isinstance(expected, list) or len(expected) != manifest.get("member_count"):
                raise ArchiveError("manifest member list is invalid")
            if len(expected) > MAX_MEMBERS:
                raise ArchiveError("manifest member count exceeds limit")
            actual_names = set(names) - {MANIFEST_NAME}
            expected_names: set[str] = set()
            verified: dict[str, bytes] = {}
            total = 0
            for item in expected:
                if not isinstance(item, dict):
                    raise ArchiveError("invalid manifest member descriptor")
                name = _safe_name(item.get("path"))
                if name in expected_names or name not in actual_names:
                    raise ArchiveError("manifest has duplicate or missing member")
                expected_names.add(name)
                raw = zf.read(name)
                if len(raw) != item.get("size") or hashlib.sha256(raw).hexdigest() != item.get("sha256"):
                    raise ArchiveError("member integrity check failed")
                total += len(raw)
                if total > MAX_TOTAL_BYTES:
                    raise ArchiveError("archive total size exceeds limit")
                verified[name] = raw
            if expected_names != actual_names or total != manifest.get("total_uncompressed_bytes"):
                raise ArchiveError("archive contents do not match manifest")
            return manifest, verified
    except ArchiveError:
        raise
    except Exception as exc:
        raise ArchiveError("archive structure or manifest is invalid") from exc


def read_archive_member(*, archive_path: str | os.PathLike,
                        member_path: str, key: bytes) -> bytes:
    """Return one member only after authenticating and verifying the whole archive."""
    name = _safe_name(member_path)
    _, members = _decode_archive(archive_path, key)
    if name not in members:
        raise ArchiveError("requested member is not present")
    return members[name]


def unpack_archive(*, archive_path: str | os.PathLike,
                   destination: str | os.PathLike, key: bytes) -> dict[str, Any]:
    """Verify all members, stage restore, then atomically publish a new directory.

    Destination must not exist, preventing accidental overwrite of a known-good
    restore. The caller can inspect the returned manifest before adopting it.
    """
    manifest, members = _decode_archive(archive_path, key)
    target = Path(destination).absolute()
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() or target.is_symlink():
        raise ArchiveError("restore destination already exists")
    stage = Path(tempfile.mkdtemp(prefix=".greenco-restore-", dir=str(target.parent)))
    try:
        for name, raw in members.items():
            output = stage.joinpath(*PurePosixPath(name).parts)
            output.parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                         getattr(os, "O_NOFOLLOW", 0), 0o600)
            with os.fdopen(fd, "wb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
        if target.exists() or target.is_symlink():
            raise ArchiveError("restore destination appeared during operation")
        os.replace(stage, target)
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    return {
        "archive_id": manifest["archive_id"], "destination": str(target),
        "member_count": len(members),
        "total_uncompressed_bytes": manifest["total_uncompressed_bytes"],
        "verified": True, "manifest": manifest
    }
