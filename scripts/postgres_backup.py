"""Encrypted, non-destructive PostgreSQL backup and restore helper for GreenCo.

Backup requires Clone service identity, isolated database attestation, exact
owner-verified source host/name/port, and a separate operation approval:
  RENDER_SERVICE_ID=srv-dc9j8jou01pc73a9sa10
  GREENCO_CLONE_DB_ISOLATED=true
  GREENCO_CLONE_BACKUP_OWNER_APPROVED=true
  GREENCO_CLONE_DATABASE_HOST=<verified-host>
  GREENCO_CLONE_DATABASE_NAME=<verified-database>
  GREENCO_CLONE_DATABASE_PORT=5432
  DATABASE_URL=<matching-Clone-URL>
  BACKUP_ENCRYPTION_KEY=<urlsafe-base64-32-byte-key>
  python scripts/postgres_backup.py backup --output /secure/path/greenco.gcbak

Restore additionally requires a separate, owner-verified non-production target:
  GREENCO_CLONE_RESTORE_OWNER_APPROVED=true
  GREENCO_CLONE_RESTORE_TARGET_HOST=<verified-target-host>
  GREENCO_CLONE_RESTORE_TARGET_NAME=<verified-target-database>
  GREENCO_CLONE_RESTORE_TARGET_PORT=5432
  RESTORE_DATABASE_URL=<matching-target-URL>
  RESTORE_TARGET_LABEL=non-production
  RESTORE_TARGET_CONFIRMATION=NON_PRODUCTION_RESTORE_TARGET
  python scripts/postgres_backup.py restore --input /secure/path/greenco.gcbak

The helper never opens database firewall rules, never overwrites an existing
backup, and never uses pg_restore --clean. The target must be separate and
non-production. These environment settings are gates, not proof of runtime
isolation; verify the exact target independently before owner approval.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

CLONE_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"
MAGIC = b"GCBK1"
NONCE_BYTES = 12
TAG_BYTES = 16
CHUNK_BYTES = 1024 * 1024
MAX_MANIFEST_BYTES = 64 * 1024
RESTORE_CONFIRMATION = "NON_PRODUCTION_RESTORE_TARGET"


class BackupError(RuntimeError):
    pass


def _key() -> bytes:
    raw = os.environ.get("BACKUP_ENCRYPTION_KEY", "").strip()
    if not raw:
        raise BackupError("BACKUP_ENCRYPTION_KEY is required.")
    try:
        key = base64.urlsafe_b64decode(raw.encode("ascii"))
    except Exception:
        raise BackupError("BACKUP_ENCRYPTION_KEY must be URL-safe base64.") from None
    if len(key) != 32:
        raise BackupError("BACKUP_ENCRYPTION_KEY must decode to exactly 32 bytes.")
    return key


def _database_parts(url: str) -> dict:
    try:
        parsed = urlsplit(url)
        if parsed.scheme not in {"postgres", "postgresql"} or not parsed.hostname or not parsed.path.strip("/"):
            raise ValueError
        return {
            "host": (parsed.hostname or "").lower().rstrip("."),
            "port": str(parsed.port or 5432),
            "user": unquote(parsed.username or ""),
            "password": unquote(parsed.password or ""),
            "database": unquote(parsed.path.lstrip("/")),
        }
    except Exception:
        raise BackupError("A valid PostgreSQL connection URL is required.") from None



def _require_clone_runtime(owner_gate: str) -> None:
    if os.environ.get("RENDER_SERVICE_ID", "").strip() != CLONE_SERVICE_ID:
        raise BackupError("PostgreSQL backup/restore is restricted to the isolated Clone service.")
    if os.environ.get("GREENCO_CLONE_DB_ISOLATED", "").strip().lower() != "true":
        raise BackupError("Clone database isolation must be explicitly verified before backup/restore.")
    if os.environ.get(owner_gate, "").strip().lower() != "true":
        raise BackupError("Separate owner approval for this Clone backup/restore operation is required.")


def _expected_database(prefix: str) -> dict:
    host = os.environ.get(prefix + "_HOST", "").strip().lower().rstrip(".")
    name = os.environ.get(prefix + "_NAME", "").strip()
    port_raw = os.environ.get(prefix + "_PORT", "").strip()
    if (not host or not name or not port_raw
            or not all(part and part[0].isalnum() and part[-1].isalnum()
                       and all(ch.isalnum() or ch in ".-" for ch in part)
                       for part in host.split("."))
            or not all(ch.isalnum() or ch in "_.-" for ch in name)):
        raise BackupError("Owner-verified Clone database host, name and port are required.")
    try:
        port = int(port_raw)
    except ValueError:
        raise BackupError("Owner-verified Clone database port is invalid.") from None
    if not 1 <= port <= 65535:
        raise BackupError("Owner-verified Clone database port is invalid.")
    return {"host": host, "database": name, "port": str(port)}


def _require_exact_database(url: str, prefix: str) -> dict:
    parts = _database_parts(url)
    expected = _expected_database(prefix)
    if any(parts[key] != expected[key] for key in ("host", "database", "port")):
        raise BackupError("Database URL does not match the owner-verified Clone database target.")
    return parts

def _pg_env(parts: dict) -> dict:
    # Pass only PostgreSQL connection settings to pg_dump/pg_restore. In
    # particular, never leak DATABASE_URL or BACKUP_ENCRYPTION_KEY to child tools.
    env = {
        "PATH": os.environ.get("PATH", ""),
        "PGPASSWORD": parts["password"],
        "PGSSLMODE": os.environ.get("PGSSLMODE", "require"),
        "PGCONNECT_TIMEOUT": "10",
    }
    for key in (
        "HOME", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "LANG", "LC_ALL",
        "PGSSLROOTCERT", "PGSSLCERT", "PGSSLKEY", "PGSSLCRL", "PGSSLCRLDIR",
        "PGAPPNAME",
    ):
        value = os.environ.get(key)
        if value:
            env[key] = value
    return env


def _run_pg_dump(url: str, output: Path) -> dict:
    executable = shutil.which("pg_dump")
    if not executable:
        raise BackupError("pg_dump is not installed in this environment.")
    parts = _database_parts(url)
    command = [
        executable, "--format=custom", "--no-owner", "--no-acl",
        "--file", str(output), "--host", parts["host"], "--port", parts["port"],
        "--username", parts["user"], "--dbname", parts["database"],
    ]
    result = subprocess.run(command, env=_pg_env(parts), stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                            timeout=600, check=False)
    if result.returncode != 0:
        raise BackupError("pg_dump failed; no backup was published.")
    if not output.is_file() or output.stat().st_size == 0:
        raise BackupError("pg_dump produced an empty archive.")
    return parts


def _verify_archive(path: Path) -> None:
    executable = shutil.which("pg_restore")
    if not executable:
        raise BackupError("pg_restore is not installed in this environment.")
    result = subprocess.run([executable, "--list", str(path)], stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                            timeout=120, check=False)
    if result.returncode != 0:
        raise BackupError("The PostgreSQL archive failed its integrity listing check.")


def _encrypt(plaintext: Path, destination: Path, key: bytes) -> None:
    nonce = os.urandom(NONCE_BYTES)
    encryptor = Cipher(algorithms.AES(key), modes.GCM(nonce)).encryptor()
    fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with plaintext.open("rb") as source, os.fdopen(fd, "wb") as target:
        target.write(MAGIC + nonce)
        while chunk := source.read(CHUNK_BYTES):
            target.write(encryptor.update(chunk))
        target.write(encryptor.finalize())
        target.write(encryptor.tag)


def _decrypt(source_path: Path, plaintext_path: Path, key: bytes) -> None:
    size = source_path.stat().st_size
    if size < len(MAGIC) + NONCE_BYTES + TAG_BYTES:
        raise BackupError("Encrypted backup is truncated.")
    with source_path.open("rb") as source:
        if source.read(len(MAGIC)) != MAGIC:
            raise BackupError("Backup format is not recognized.")
        nonce = source.read(NONCE_BYTES)
        source.seek(-TAG_BYTES, os.SEEK_END)
        tag = source.read(TAG_BYTES)
        source.seek(len(MAGIC) + NONCE_BYTES)
        remaining = size - len(MAGIC) - NONCE_BYTES - TAG_BYTES
        decryptor = Cipher(algorithms.AES(key), modes.GCM(nonce, tag)).decryptor()
        try:
            with plaintext_path.open("xb") as target:
                while remaining:
                    chunk = source.read(min(CHUNK_BYTES, remaining))
                    if not chunk:
                        raise BackupError("Encrypted backup is truncated.")
                    remaining -= len(chunk)
                    target.write(decryptor.update(chunk))
                target.write(decryptor.finalize())
        except InvalidTag:
            plaintext_path.unlink(missing_ok=True)
            raise BackupError("Backup authentication failed; the key or file is incorrect.") from None


def backup(output: Path) -> dict:
    _require_clone_runtime("GREENCO_CLONE_BACKUP_OWNER_APPROVED")
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        raise BackupError("DATABASE_URL is not configured.")
    parts = _require_exact_database(url, "GREENCO_CLONE_DATABASE")
    key = _key()
    output = output.expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise BackupError("Backup output already exists; choose a new path.")
    with tempfile.TemporaryDirectory(prefix="greenco-pg-backup-") as temp:
        root = Path(temp)
        archive = root / "database.dump"
        dumped_parts = _run_pg_dump(url, archive)
        if dumped_parts != parts:
            raise BackupError("Backup source identity changed during the operation.")
        _verify_archive(archive)
        archive_size = archive.stat().st_size
        digest = hashlib.sha256()
        with archive.open("rb") as source:
            for chunk in iter(lambda: source.read(CHUNK_BYTES), b""):
                digest.update(chunk)
        manifest = json.dumps({
            "format": "greenco-postgres-custom",
            "version": 1,
            "source_database": parts["database"],
            "source_host": parts["host"],
            "source_port": parts["port"],
            "source_service_id": CLONE_SERVICE_ID,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "archive_size": archive_size,
            "archive_sha256": digest.hexdigest(),
        }, separators=(",", ":")).encode("utf-8")
        if len(manifest) > MAX_MANIFEST_BYTES:
            raise BackupError("Backup manifest is unexpectedly large.")
        plaintext = root / "backup.payload"
        with plaintext.open("xb") as target, archive.open("rb") as source:
            target.write(len(manifest).to_bytes(4, "big"))
            target.write(manifest)
            shutil.copyfileobj(source, target, length=CHUNK_BYTES)
        try:
            _encrypt(plaintext, output, key)
            os.chmod(output, 0o600)
        except Exception:
            output.unlink(missing_ok=True)
            raise
    return {"backup_path": str(output), "encrypted": True, "format": "GCBK1",
            "source_database": parts["database"], "archive_sha256": digest.hexdigest(),
            "archive_size": archive_size}


def restore(source_path: Path) -> dict:
    _require_clone_runtime("GREENCO_CLONE_RESTORE_OWNER_APPROVED")
    url = os.environ.get("RESTORE_DATABASE_URL", "").strip()
    if not url:
        raise BackupError("RESTORE_DATABASE_URL must point to a separate non-production Clone database.")
    target_parts = _require_exact_database(url, "GREENCO_CLONE_RESTORE_TARGET")
    if os.environ.get("RESTORE_TARGET_LABEL", "").strip().lower() != "non-production":
        raise BackupError("Set RESTORE_TARGET_LABEL=non-production after verifying the target.")
    if os.environ.get("RESTORE_TARGET_CONFIRMATION", "") != RESTORE_CONFIRMATION:
        raise BackupError("Explicit non-production restore confirmation is required.")
    key = _key()
    source_expected = _expected_database("GREENCO_CLONE_DATABASE")
    source_url = os.environ.get("DATABASE_URL", "").strip()
    if source_url:
        source_parts = _require_exact_database(source_url, "GREENCO_CLONE_DATABASE")
    else:
        source_parts = source_expected
    if (source_parts["host"], source_parts["database"], source_parts["port"]) == (
            target_parts["host"], target_parts["database"], target_parts["port"]):
            raise BackupError("Refusing to restore over the configured source database.")
    with tempfile.TemporaryDirectory(prefix="greenco-pg-restore-") as temp:
        root = Path(temp)
        plaintext = root / "backup.payload"
        archive = root / "database.dump"
        _decrypt(source_path.expanduser().resolve(), plaintext, key)
        with plaintext.open("rb") as payload:
            length_bytes = payload.read(4)
            if len(length_bytes) != 4:
                raise BackupError("Backup manifest is missing.")
            length = int.from_bytes(length_bytes, "big")
            if length < 2 or length > MAX_MANIFEST_BYTES:
                raise BackupError("Backup manifest length is invalid.")
            try:
                manifest = json.loads(payload.read(length).decode("utf-8"))
            except Exception:
                raise BackupError("Backup manifest is invalid.") from None
            if manifest.get("format") != "greenco-postgres-custom" or manifest.get("version") != 1:
                raise BackupError("Backup format version is not supported.")
            if (manifest.get("source_service_id") != CLONE_SERVICE_ID
                    or manifest.get("source_host") != source_expected["host"]
                    or manifest.get("source_port") != source_expected["port"]
                    or manifest.get("source_database") != source_expected["database"]):
                raise BackupError("Backup archive is not attested as originating from the owner-approved Clone database.")
            with archive.open("xb") as target:
                shutil.copyfileobj(payload, target, length=CHUNK_BYTES)
        if target_parts["database"] == manifest.get("source_database"):
            raise BackupError("Restore target database name must differ from the source database.")
        digest = hashlib.sha256()
        with archive.open("rb") as source:
            for chunk in iter(lambda: source.read(CHUNK_BYTES), b""):
                digest.update(chunk)
        if archive.stat().st_size != manifest.get("archive_size") or digest.hexdigest() != manifest.get("archive_sha256"):
            raise BackupError("Backup archive checksum verification failed.")
        _verify_archive(archive)
        executable = shutil.which("pg_restore")
        if not executable:
            raise BackupError("pg_restore is not installed in this environment.")
        command = [
            executable, "--exit-on-error", "--no-owner", "--no-acl",
            "--single-transaction", "--host", target_parts["host"], "--port", target_parts["port"],
            "--username", target_parts["user"], "--dbname", target_parts["database"], str(archive),
        ]
        result = subprocess.run(command, env=_pg_env(target_parts), stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                                timeout=900, check=False)
        if result.returncode != 0:
            raise BackupError("Restore failed. The target was not cleaned or dropped; inspect the non-production target.")
    return {"restored": True, "target_database": target_parts["database"],
            "source_database": manifest["source_database"], "destructive_clean": False}


def main() -> int:
    parser = argparse.ArgumentParser(description="Encrypted GreenCo PostgreSQL backup/restore")
    sub = parser.add_subparsers(dest="action", required=True)
    backup_parser = sub.add_parser("backup")
    backup_parser.add_argument("--output", required=True, type=Path)
    restore_parser = sub.add_parser("restore")
    restore_parser.add_argument("--input", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = backup(args.output) if args.action == "backup" else restore(args.input)
    except (BackupError, OSError, subprocess.TimeoutExpired) as exc:
        parser.exit(2, "Backup/restore failed: " + str(exc) + "\n")
    print(json.dumps(result, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
