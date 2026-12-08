"""Small authenticated HTTP worker for the separate GreenCo Video Evolution Engine.

Run as a standalone service in its own isolated deployment. Asset files must be
pre-staged beneath GREENCO_VIDEO_ASSET_ROOT; request paths cannot select a root.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from video_renderer import render_video

MAX_BODY = 1_000_000
MAX_CLOCK_SKEW = 300


def _secret() -> str:
    value = os.environ.get("GREENCO_VIDEO_WORKER_SECRET", "")
    if len(value) < 32:
        raise RuntimeError("GREENCO_VIDEO_WORKER_SECRET must contain at least 32 characters.")
    return value


def _signature(timestamp: str, body: bytes) -> str:
    return hmac.new(_secret().encode("utf-8"), timestamp.encode("ascii") + b"\n" + body,
                    hashlib.sha256).hexdigest()


def _verify(timestamp: str, signature: str, body: bytes) -> bool:
    if not timestamp.isdigit() or abs(int(time.time()) - int(timestamp)) > MAX_CLOCK_SKEW:
        return False
    return hmac.compare_digest(_signature(timestamp, body), signature)


class Handler(BaseHTTPRequestHandler):
    server_version = "GreenCoVideoWorker/1"

    def _send(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        timestamp = str(int(time.time()))
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-GreenCo-Response-Timestamp", timestamp)
        self.send_header("X-GreenCo-Response-Signature", _signature(timestamp, body))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in {"/", "/health"}:
            self._send(200, {"status": "ok", "service": "greenco-video-worker"})
            return
        self._send(404, {"error": "not_found"})

    def do_POST(self):
        if self.path != "/v1/render":
            self._send(404, {"error": "not_found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length < 1 or length > MAX_BODY:
            self._send(413, {"error": "invalid_body_size"})
            return
        body = self.rfile.read(length)
        timestamp = self.headers.get("X-GreenCo-Timestamp", "")
        signature = self.headers.get("X-GreenCo-Signature", "")
        try:
            if not _verify(timestamp, signature, body):
                self._send(401, {"error": "authentication_failed"})
                return
        except RuntimeError:
            self._send(503, {"error": "worker_secret_not_configured"})
            return
        try:
            task = json.loads(body.decode("utf-8"))
            work_id = task.get("work_order_id")
            project_id = task.get("project_id")
            scenes = task.get("scenes")
            profile = task.get("profile", "preview")
            if not isinstance(work_id, str) or not re.fullmatch(r"[0-9a-fA-F-]{36}", work_id):
                raise ValueError("invalid_work_order_id")
            if not isinstance(project_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", project_id):
                raise ValueError("invalid_project_id")
            if profile not in {"preview", "standard", "cinema"}:
                raise ValueError("invalid_profile")
            asset_root = Path(os.environ.get("GREENCO_VIDEO_ASSET_ROOT", "/var/data/video-assets")).resolve()
            project_root = (asset_root / project_id).resolve()
            if not project_root.is_relative_to(asset_root) or not project_root.is_dir():
                raise ValueError("staged_project_assets_not_found")
            output_root = Path(os.environ.get("GREENCO_VIDEO_OUTPUT_ROOT", "/var/data/video-output")).resolve()
            output_root.mkdir(parents=True, exist_ok=True)
            output_name = "job-" + work_id + ".mp4"
            receipt_path = output_root / (output_name + ".json")
            output_path = output_root / output_name
            if receipt_path.is_file() and output_path.is_file():
                receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
                if receipt.get("work_order_id") == work_id:
                    self._send(200, receipt)
                    return
            result = render_video(scenes, asset_root=project_root, output_dir=output_root,
                                  output_name=output_name, profile=profile)
            output = Path(result["output_file"]).resolve(strict=True)
            digest = hashlib.sha256(output.read_bytes()).hexdigest()
            receipt = {
                "work_order_id": work_id,
                "status": result["status"],
                "artifact_ref": "video-worker://" + project_id + "/" + output_name,
                "sha256": digest,
                "metadata": result["metadata"],
                "quality_report": result["quality_report"],
                "renderer_version": result["version"],
                "published": False,
            }
            receipt_path.write_text(json.dumps(receipt, sort_keys=True), encoding="utf-8")
            self._send(200, receipt)
        except (ValueError, KeyError, TypeError, OSError) as exc:
            self._send(400, {"error": "render_request_rejected", "detail": str(exc)[:160]})
        except Exception as exc:
            self._send(500, {"error": "render_failed", "detail": type(exc).__name__})

    def log_message(self, fmt, *args):
        # Never log request bodies, signatures, or secrets.
        print("video-worker " + (fmt % args)[:200])


def _run_startup_smoke_test(port: int) -> None:
    """Exercise the signed local render path using only bundled synthetic assets."""
    import urllib.request
    try:
        time.sleep(1)
        payload = {
            "work_order_id": "11111111-1111-4111-8111-111111111111",
            "project_id": "clone-smoke",
            "profile": "preview",
            "scenes": [
                {"image_path": "scene1.ppm", "duration_seconds": 2,
                 "usage_rights_confirmed": True},
                {"image_path": "scene2.ppm", "duration_seconds": 2,
                 "usage_rights_confirmed": True},
            ],
        }
        body = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        timestamp = str(int(time.time()))
        request = urllib.request.Request(
            "http://127.0.0.1:%s/v1/render" % port, data=body, method="POST",
            headers={
                "Content-Type": "application/json",
                "X-GreenCo-Timestamp": timestamp,
                "X-GreenCo-Signature": _signature(timestamp, body),
            },
        )
        with urllib.request.urlopen(request, timeout=180) as response:
            response_body = response.read(MAX_BODY + 1)
            response_timestamp = response.headers.get("X-GreenCo-Response-Timestamp", "")
            response_signature = response.headers.get("X-GreenCo-Response-Signature", "")
        if len(response_body) > MAX_BODY or not response_timestamp.isdigit():
            raise RuntimeError("invalid_signed_response")
        expected = _signature(response_timestamp, response_body)
        if (abs(int(time.time()) - int(response_timestamp)) > MAX_CLOCK_SKEW
                or not hmac.compare_digest(expected, response_signature)):
            raise RuntimeError("response_signature_invalid")
        result = json.loads(response_body.decode("utf-8"))
        if (result.get("work_order_id") != payload["work_order_id"]
                or result.get("status") != "rendered"
                or result.get("quality_report", {}).get("passed") is not True
                or result.get("published") is not False):
            raise RuntimeError("render_acceptance_failed")
        print("GREENCO_VIDEO_WORKER_SMOKE_TEST: PASS (HMAC request/response, FFmpeg render, quality gate, unpublished)", flush=True)
    except Exception as exc:
        print("GREENCO_VIDEO_WORKER_SMOKE_TEST: FAIL (%s)" % type(exc).__name__, flush=True)


def main():
    _secret()
    host = "0.0.0.0"
    port = int(os.environ.get("PORT", "10000"))
    server = ThreadingHTTPServer((host, port), Handler)
    if os.environ.get("GREENCO_VIDEO_WORKER_SELF_TEST", "").strip().lower() == "true":
        import threading
        threading.Thread(
            target=_run_startup_smoke_test, args=(port,),
            name="greenco-video-worker-smoke", daemon=True,
        ).start()
    server.serve_forever()


if __name__ == "__main__":
    main()
