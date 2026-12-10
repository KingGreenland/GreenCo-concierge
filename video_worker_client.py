"""Authenticated transport from the isolated clone Concierge to the separate Video Evolution worker.

No credentials are accepted in work-order payloads. The worker URL and shared
secret are server-side environment variables. The adapter fails closed if absent.
"""
from __future__ import annotations

import hashlib
import ipaddress
import hmac
import json
import os
import re
import ssl
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit


class VideoWorkerError(RuntimeError):
    pass


class _RejectRedirects(urllib.request.HTTPRedirectHandler):
    """Refuse redirects so worker credentials never cross to another host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _worker_origin() -> str:
    raw_url = os.environ.get("GREENCO_VIDEO_WORKER_URL", "").strip()
    approved_host = os.environ.get("GREENCO_VIDEO_WORKER_ALLOWED_HOST", "").strip().lower().rstrip(".")
    if not raw_url or not approved_host:
        raise VideoWorkerError("An exact owner-approved video worker host and URL are required.")
    try:
        parsed = urlsplit(raw_url)
        host = (parsed.hostname or "").encode("idna").decode("ascii").lower().rstrip(".")
        port = parsed.port
    except (ValueError, UnicodeError, AttributeError):
        raise VideoWorkerError("The configured video worker destination is invalid.") from None
    try:
        ipaddress.ip_address(host)
        is_ip_literal = True
    except ValueError:
        is_ip_literal = False
    if is_ip_literal:
        raise VideoWorkerError("Video worker destinations must use an approved DNS hostname.")
    try:
        approved = approved_host.encode("idna").decode("ascii").lower().rstrip(".")
    except UnicodeError:
        raise VideoWorkerError("The approved video worker hostname is invalid.") from None
    if (parsed.scheme.lower() != "https" or host != approved
            or parsed.username or parsed.password or parsed.query or parsed.fragment
            or port not in (None, 443) or parsed.path not in ("", "/")
            or host in {"localhost", "localhost.localdomain"}
            or host.endswith((".localhost", ".local", ".internal"))):
        raise VideoWorkerError("Video worker URL must match the exact approved HTTPS origin.")
    return "https://" + host


def _signature(secret: str, timestamp: str, body: bytes) -> str:
    return hmac.new(secret.encode("utf-8"), timestamp.encode("ascii") + b"\n" + body,
                    hashlib.sha256).hexdigest()


def dispatch_video_job(job: dict) -> dict:
    if not isinstance(job, dict) or not isinstance(job.get("payload"), dict):
        raise VideoWorkerError("Invalid video work order.")
    payload = job["payload"]
    if payload.get("external_processing_approved") is not True:
        raise VideoWorkerError("Explicit approval for sending this render manifest to the separate worker is required.")
    if payload.get("data_sensitivity") not in {"synthetic", "public"}:
        raise VideoWorkerError("Only synthetic or explicitly public render inputs may leave the Clone service.")
    project_id = payload.get("project_id")
    scenes = payload.get("scenes")
    profile = payload.get("profile", "preview")
    if not isinstance(project_id, str) or not project_id or len(project_id) > 80:
        raise VideoWorkerError("A staged video project_id is required.")
    if not isinstance(job.get("work_order_id"), str) or not re.fullmatch(r"[0-9a-fA-F-]{36}", job["work_order_id"]):
        raise VideoWorkerError("A valid work-order identifier is required.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", project_id or ""):
        raise VideoWorkerError("A safe staged project identifier is required.")
    if not isinstance(scenes, list) or not 1 <= len(scenes) <= 24:
        raise VideoWorkerError("A staged scene manifest is required.")
    for scene in scenes:
        if not isinstance(scene, dict) or set(scene) != {"image_path", "duration_seconds", "usage_rights_confirmed"}:
            raise VideoWorkerError("Only the minimal staged image manifest may be sent to the separate worker.")
        image_path = scene.get("image_path")
        duration = scene.get("duration_seconds")
        if not isinstance(image_path, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", image_path):
            raise VideoWorkerError("Scene asset names must be safe staged filenames, not paths or URLs.")
        if isinstance(duration, bool) or not isinstance(duration, (int, float)) or not 1 <= duration <= 300:
            raise VideoWorkerError("Scene duration is outside the allowed range.")
        if scene.get("usage_rights_confirmed") is not True:
            raise VideoWorkerError("Every staged scene requires confirmed usage rights.")
    if profile not in {"preview", "standard", "cinema"}:
        raise VideoWorkerError("Unsupported video render profile.")
    base_url = _worker_origin()
    secret = os.environ.get("GREENCO_VIDEO_WORKER_SECRET", "")
    if len(secret) < 32:
        raise VideoWorkerError("The authenticated video worker connection is not configured.")
    body = json.dumps({
        "work_order_id": job["work_order_id"],
        "project_id": project_id,
        "scenes": scenes,
        "profile": profile,
    }, sort_keys=True, separators=(",", ":")).encode("utf-8")
    timestamp = str(int(time.time()))
    signature = _signature(secret, timestamp, body)
    request = urllib.request.Request(
        base_url + "/v1/render", data=body, method="POST",
        headers={
            "Content-Type": "application/json",
            "X-GreenCo-Timestamp": timestamp,
            "X-GreenCo-Signature": signature,
        },
    )
    try:
        client = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            urllib.request.HTTPSHandler(context=ssl.create_default_context()),
            _RejectRedirects(),
        )
        with client.open(request, timeout=900) as response:
            response_body = response.read(256_001)
            response_timestamp = response.headers.get("X-GreenCo-Response-Timestamp", "")
            response_signature = response.headers.get("X-GreenCo-Response-Signature", "")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise VideoWorkerError("Video worker transport failed.") from exc
    if len(response_body) > 256_000:
        raise VideoWorkerError("Video worker response exceeded the size limit.")
    expected = _signature(secret, response_timestamp, response_body) if response_timestamp.isdigit() else ""
    if (not expected or abs(int(time.time()) - int(response_timestamp)) > 300
            or not hmac.compare_digest(expected, response_signature)):
        raise VideoWorkerError("Video worker response authentication failed.")
    try:
        result = json.loads(response_body)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise VideoWorkerError("Video worker returned invalid JSON.") from exc
    if result.get("work_order_id") != job["work_order_id"] or result.get("status") != "rendered":
        raise VideoWorkerError("Video worker did not verify a completed render.")
    if result.get("quality_report", {}).get("passed") is not True:
        raise VideoWorkerError("Video render failed its technical quality gate.")
    return {
        "verified": True,
        "completion_kind": "isolated_video_render",
        "evidence_ref": result["artifact_ref"],
        "artifact_ref": result["artifact_ref"],
        "sha256": result["sha256"],
        "metadata": result["metadata"],
        "quality_report": result["quality_report"],
        "renderer_version": result["renderer_version"],
        "published": False,
    }

def run_connection_smoke_test() -> dict:
    """Render one original synthetic sample through the isolated worker without queue dispatch."""
    return dispatch_video_job({
        "work_order_id": "22222222-2222-4222-8222-222222222222",
        "payload": {
            "project_id": "clone-smoke",
            "scenes": [
                {"image_path": "scene1.ppm", "duration_seconds": 2,
                 "usage_rights_confirmed": True},
                {"image_path": "scene2.ppm", "duration_seconds": 2,
                 "usage_rights_confirmed": True},
            ],
            "profile": "preview",
            "external_processing_approved": True,
            "data_sensitivity": "synthetic",
        },
    })
