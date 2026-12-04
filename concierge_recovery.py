"""Encrypted member Concierge recovery archives and adaptive execution planning."""
import base64
import hashlib
import io
import json
import math
import re
import secrets
import uuid
import zipfile
from datetime import datetime, timedelta, timezone
from cryptography.fernet import Fernet, InvalidToken

FORMAT_MAGIC = b"GCR1"
FORMAT_VERSION = 1
SNAPSHOT_INTERVAL_DAYS = 90
MAX_PACKAGE_BYTES = 64 * 1024 * 1024
MAX_STATE_BYTES = 48 * 1024 * 1024
SENSITIVE_KEY = re.compile(r"(password|passwd|secret|token|api.?key|private.?key|session|cookie|payment.?card|bank.?account|biometric|face.?template|fingerprint.?template|webauthn.?credential|credential.?private)", re.I)


class RecoveryError(ValueError):
    pass


def _uuid(value, label):
    try:
        return str(uuid.UUID(str(value)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise RecoveryError(f"A valid {label} is required.") from exc


def _json_safe(value, depth=0):
    if depth > 24:
        raise RecoveryError("Recovery data is nested too deeply.")
    if isinstance(value, float) and not math.isfinite(value):
        raise RecoveryError("Recovery data contains a non-finite number.")
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            if not isinstance(key, str) or len(key) > 120 or SENSITIVE_KEY.search(key):
                continue
            result[key] = _json_safe(item, depth + 1)
        return result
    if isinstance(value, (list, tuple)):
        if len(value) > 100000:
            raise RecoveryError("Recovery data contains too many entries.")
        return [_json_safe(item, depth + 1) for item in value]
    if hasattr(value, "isoformat"):
        return value.isoformat()
    raise RecoveryError("Recovery data contains an unsupported value.")


def _derive_fernet_key(recovery_secret, salt):
    if not isinstance(recovery_secret, str) or not 16 <= len(recovery_secret) <= 256:
        raise RecoveryError("Use a recovery secret between 16 and 256 characters.")
    raw = hashlib.scrypt(recovery_secret.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return Fernet(base64.urlsafe_b64encode(raw))


def create_package(user_id, concierge_id, state, recovery_secret, created_at=None):
    """Create an encrypted ZIP; the recovery secret is never stored."""
    user_id = _uuid(user_id, "member User ID")
    concierge_id = _uuid(concierge_id, "Concierge ID")
    if not isinstance(state, dict):
        raise RecoveryError("Recovery state must be an object.")
    state_bytes = json.dumps(_json_safe(state), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    if len(state_bytes) > MAX_STATE_BYTES:
        raise RecoveryError("Recovery state exceeds the package size limit.")
    timestamp = created_at or datetime.now(timezone.utc)
    if timestamp.tzinfo is None:
        raise RecoveryError("Snapshot time must include a timezone.")
    manifest = {
        "format": "greenco-concierge-recovery",
        "format_version": FORMAT_VERSION,
        "user_id": user_id,
        "concierge_id": concierge_id,
        "created_at": timestamp.astimezone(timezone.utc).isoformat(),
        "state_sha256": hashlib.sha256(state_bytes).hexdigest(),
        "encryption": "fernet+scrypt",
        "contains_passwords_or_private_credentials": False,
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest, sort_keys=True))
        archive.writestr("state.json", state_bytes)
    salt = secrets.token_bytes(16)
    package = FORMAT_MAGIC + salt + _derive_fernet_key(recovery_secret, salt).encrypt(buffer.getvalue())
    if len(package) > MAX_PACKAGE_BYTES:
        raise RecoveryError("Encrypted recovery package exceeds the size limit.")
    return package, manifest


def _decrypt_package(package, recovery_secret):
    if not isinstance(package, (bytes, bytearray)) or len(package) > MAX_PACKAGE_BYTES:
        raise RecoveryError("Recovery package is missing or exceeds the size limit.")
    package = bytes(package)
    if len(package) < 52 or package[:4] != FORMAT_MAGIC:
        raise RecoveryError("This is not a supported GreenCo recovery package.")
    try:
        zip_bytes = _derive_fernet_key(recovery_secret, package[4:20]).decrypt(package[20:])
    except (InvalidToken, ValueError) as exc:
        raise RecoveryError("Recovery secret is incorrect or the archive was altered.") from exc
    try:
        with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as archive:
            names = archive.namelist()
            if len(names) != 2 or set(names) != {"manifest.json", "state.json"}:
                raise RecoveryError("Recovery archive contains unexpected or duplicate files.")
            if any(item.file_size > MAX_STATE_BYTES for item in archive.infolist()):
                raise RecoveryError("Recovery archive contains an oversized file.")
            manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
            state_bytes = archive.read("state.json")
            state = json.loads(state_bytes.decode("utf-8"))
    except RecoveryError:
        raise
    except Exception as exc:
        raise RecoveryError("Recovery archive is corrupt or incomplete.") from exc
    if not isinstance(manifest, dict):
        raise RecoveryError("Recovery archive manifest must be an object.")
    if (manifest.get("format") != "greenco-concierge-recovery"
            or manifest.get("format_version") != FORMAT_VERSION
            or manifest.get("state_sha256") != hashlib.sha256(state_bytes).hexdigest()
            or not isinstance(state, dict)):
        raise RecoveryError("Recovery archive integrity or version check failed.")
    manifest["user_id"] = _uuid(manifest.get("user_id"), "archive User ID")
    manifest["concierge_id"] = _uuid(manifest.get("concierge_id"), "archive Concierge ID")
    return manifest, state


def quarterly_snapshot_due(last_snapshot_at, now=None):
    if last_snapshot_at is None:
        return True
    if isinstance(last_snapshot_at, str):
        try:
            last_snapshot_at = datetime.fromisoformat(last_snapshot_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise RecoveryError("Last snapshot timestamp is invalid.") from exc
    if not isinstance(last_snapshot_at, datetime) or last_snapshot_at.tzinfo is None:
        raise RecoveryError("Last snapshot timestamp must include a timezone.")
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise RecoveryError("Current time must include a timezone.")
    return now - last_snapshot_at >= timedelta(days=SNAPSHOT_INTERVAL_DAYS)


def assess_device(profile):
    if not isinstance(profile, dict):
        raise RecoveryError("A device capability report is required.")
    def number(name, minimum, maximum):
        value = profile.get(name)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value < minimum or value > maximum:
            raise RecoveryError(f"Device report contains an invalid {name}.")
        return float(value)
    return {
        "available_ram_mb": int(number("available_ram_mb", 128, 2_000_000)),
        "available_storage_mb": int(number("available_storage_mb", 64, 10_000_000)),
        "logical_cores": int(number("logical_cores", 1, 512)),
        "network_available": profile.get("network_available") is True,
        "platform": str(profile.get("platform", "unknown"))[:80],
    }


def plan_execution(device_profile, workloads):
    device = assess_device(device_profile)
    if not isinstance(workloads, list) or len(workloads) > 200:
        raise RecoveryError("A bounded workload list is required.")
    plans = []
    for item in workloads:
        if not isinstance(item, dict):
            raise RecoveryError("Each workload must be an object.")
        name = item.get("name")
        if not isinstance(name, str) or not 1 <= len(name) <= 100:
            raise RecoveryError("Each workload needs a valid name.")
        ram, storage = item.get("minimum_ram_mb", 256), item.get("minimum_storage_mb", 0)
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0 for v in (ram, storage)):
            raise RecoveryError("Workload resource requirements must be non-negative numbers.")
        preferred = item.get("preferred_execution", "local")
        if preferred not in {"local", "cloud", "either"}:
            raise RecoveryError("Unsupported execution preference.")
        fits = ram <= device["available_ram_mb"] and storage <= device["available_storage_mb"]
        if fits and preferred in {"local", "either"}:
            mode, reason = "local", "Device resources meet the workload requirements."
        elif device["network_available"]:
            mode, reason = "cloud", "Delegate to the authorized cloud runtime."
        else:
            mode, reason = "deferred", "Insufficient local resources and no network connection."
        plans.append({"name": name, "mode": mode, "reason": reason})
    return {"device": device, "workloads": plans}


def restore_package(package, recovery_secret, expected_user_id, device_confirmed, device_profile, workloads=None):
    """Validate and stage an archive; never overwrites live data or changes licenses."""
    if device_confirmed is not True:
        raise RecoveryError("Confirm the user's device and identity before recovery.")
    expected_user_id = _uuid(expected_user_id, "signed-in member User ID")
    manifest, state = _decrypt_package(package, recovery_secret)
    if not secrets.compare_digest(manifest["user_id"], expected_user_id):
        raise RecoveryError("This recovery package belongs to a different member.")
    return {
        "verified": True,
        "staged_only": True,
        "manifest": manifest,
        "state": state,
        "execution_plan": plan_execution(device_profile, workloads or []),
        "requires_explicit_restore_approval": True,
    }


class CloudArchiveStore:
    """Provider adapter contract; connect only after the member chooses and authorizes a provider."""
    def upload(self, user_id, filename, encrypted_package):
        raise NotImplementedError("Connect an explicitly authorized customer cloud provider.")

    def download(self, user_id, filename):
        raise NotImplementedError("Connect an explicitly authorized customer cloud provider.")
