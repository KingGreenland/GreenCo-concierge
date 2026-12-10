import json
import os
import unittest
from unittest.mock import patch

import video_worker_client as client


class FakeResponse:
    def __init__(self, body, headers):
        self.body = body
        self.headers = headers

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, limit):
        return self.body[:limit]

class FakeOpener:
    def __init__(self, response):
        self.response = response
        self.request = None
        self.timeout = None
    def open(self, request, timeout):
        self.request = request
        self.timeout = timeout
        return self.response


class VideoWorkerClientTests(unittest.TestCase):
    def test_clone_worker_registers_bounded_video_domain_adapter(self):
        from coordinator_work_orders import build_default_adapters
        adapters = build_default_adapters()
        self.assertTrue(callable(adapters["video"]))
        job = {
            "work_order_id": "11111111-1111-4111-8111-111111111111",
            "objective": "Create a short video plan",
            "payload": {"operation": "create_video_plan", "message": "A simple two-scene storyboard"},
        }
        with patch("video_evolution.create_video_project", return_value={"project_id": "plan-1"}) as create:
            result = adapters["video"](job)
        self.assertEqual(result["completion_kind"], "video_production_plan")
        self.assertFalse(result["rendering_enabled"])
        self.assertFalse(result["publishing_enabled"])
        create.assert_called_once()


    def setUp(self):
        self.env = patch.dict(os.environ, {
            "GREENCO_VIDEO_WORKER_URL": "https://video-worker.example",
            "GREENCO_VIDEO_WORKER_ALLOWED_HOST": "video-worker.example",
            "GREENCO_VIDEO_WORKER_SECRET": "x" * 48,
        })
        self.env.start()

    def tearDown(self):
        self.env.stop()

    def test_dispatch_sends_signed_request_and_verifies_signed_result(self):
        job = {
            "work_order_id": "11111111-1111-4111-8111-111111111111",
            "payload": {"project_id": "project-1", "scenes": [
                {"image_path": "scene.ppm", "duration_seconds": 2, "usage_rights_confirmed": True}
            ], "profile": "preview", "external_processing_approved": True, "data_sensitivity": "synthetic"},
        }
        result = {
            "work_order_id": job["work_order_id"], "status": "rendered",
            "artifact_ref": "video-worker://project-1/job.mp4", "sha256": "a" * 64,
            "metadata": {"video_codec": "h264"},
            "quality_report": {"passed": True}, "renderer_version": "greenco.ffmpeg-renderer.v1",
            "published": False,
        }
        body = json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
        timestamp = "1893456000"
        signature = client._signature("x" * 48, timestamp, body)
        response = FakeResponse(body, {
            "X-GreenCo-Response-Timestamp": timestamp,
            "X-GreenCo-Response-Signature": signature,
        })
        opener = FakeOpener(response)
        with patch("video_worker_client.time.time", return_value=1893456000), \
             patch("video_worker_client.urllib.request.build_opener", return_value=opener):
            actual = client.dispatch_video_job(job)
        self.assertTrue(actual["verified"])
        self.assertEqual(actual["artifact_ref"], result["artifact_ref"])
        request = opener.request
        self.assertEqual(request.full_url, "https://video-worker.example/v1/render")
        self.assertTrue(any(key.lower() == "x-greenco-signature" for key in request.headers))
        self.assertEqual(opener.timeout, 900)

    def test_connection_smoke_test_uses_only_bundled_synthetic_assets(self):
        expected = {"verified": True, "completion_kind": "isolated_video_render"}
        with patch.object(client, "dispatch_video_job", return_value=expected) as dispatch:
            result = client.run_connection_smoke_test()
        self.assertEqual(result, expected)
        job = dispatch.call_args.args[0]
        self.assertEqual(job["work_order_id"], "22222222-2222-4222-8222-222222222222")
        self.assertEqual(job["payload"]["project_id"], "clone-smoke")
        self.assertEqual(len(job["payload"]["scenes"]), 2)
        self.assertTrue(all(scene["usage_rights_confirmed"] for scene in job["payload"]["scenes"]))

    def test_missing_connection_fails_closed(self):
        with patch.dict(os.environ, {"GREENCO_VIDEO_WORKER_URL": "", "GREENCO_VIDEO_WORKER_ALLOWED_HOST": "", "GREENCO_VIDEO_WORKER_SECRET": ""}):
            with self.assertRaises(client.VideoWorkerError):
                client.dispatch_video_job({
                    "work_order_id": "11111111-1111-4111-8111-111111111111",
                    "payload": {"project_id": "p", "scenes": [{"image_path": "scene.ppm", "duration_seconds": 2, "usage_rights_confirmed": True}], "external_processing_approved": True, "data_sensitivity": "synthetic"},
                })

    def test_insecure_worker_url_is_rejected(self):
        with patch.dict(os.environ, {"GREENCO_VIDEO_WORKER_URL": "http://video-worker.example"}):
            with self.assertRaises(client.VideoWorkerError):
                client.dispatch_video_job({
                    "work_order_id": "11111111-1111-4111-8111-111111111111",
                    "payload": {"project_id": "p", "scenes": [{}]},
                })

    def test_worker_url_must_match_exact_approved_origin(self):
        for url in (
            "https://other.example",
            "https://video-worker.example/other",
            "https://user:pass@video-worker.example",
            "https://video-worker.example:444",
            "https://video-worker.example?token=bad",
            "https://video-worker.example:invalid",
            "https://127.0.0.1",
            "https://video-worker.example.internal",
        ):
            with self.subTest(url=url), patch.dict(os.environ, {"GREENCO_VIDEO_WORKER_URL": url}):
                with self.assertRaises(client.VideoWorkerError):
                    client._worker_origin()

    def test_worker_host_approval_is_mandatory(self):
        with patch.dict(os.environ, {"GREENCO_VIDEO_WORKER_ALLOWED_HOST": ""}):
            with self.assertRaises(client.VideoWorkerError):
                client._worker_origin()

    def test_worker_redirect_handler_refuses_redirects(self):
        handler = client._RejectRedirects()
        request = client.urllib.request.Request("https://video-worker.example/v1/render")
        self.assertIsNone(handler.redirect_request(
            request, None, 302, "Found", {"Location": "https://evil.example/collect"},
            "https://evil.example/collect"
        ))

    def test_unverified_quality_result_is_rejected(self):
        job = {
            "work_order_id": "11111111-1111-4111-8111-111111111111",
            "payload": {"project_id": "p", "scenes": [{}]},
        }
        result = {"work_order_id": job["work_order_id"], "status": "rendered",
                  "artifact_ref": "ref", "quality_report": {"passed": False}}
        body = json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
        timestamp = "1893456000"
        response = FakeResponse(body, {
            "X-GreenCo-Response-Timestamp": timestamp,
            "X-GreenCo-Response-Signature": client._signature("x" * 48, timestamp, body),
        })
        opener = FakeOpener(response)
        with patch("video_worker_client.time.time", return_value=1893456000), \
             patch("video_worker_client.urllib.request.build_opener", return_value=opener):
            with self.assertRaises(client.VideoWorkerError):
                client.dispatch_video_job(job)


    def test_private_or_unapproved_video_inputs_never_leave_clone(self):
        base = {
            "work_order_id": "11111111-1111-4111-8111-111111111111",
            "payload": {
                "project_id": "private-project",
                "scenes": [{"image_path": "private-record.png"}],
                "external_processing_approved": True,
                "data_sensitivity": "private",
            },
        }
        with patch("video_worker_client.urllib.request.build_opener") as open_url:
            with self.assertRaisesRegex(client.VideoWorkerError, "Only synthetic or explicitly public"):
                client.dispatch_video_job(base)
            denied = dict(base)
            denied["payload"] = dict(base["payload"], data_sensitivity="public",
                                     external_processing_approved=False)
            with self.assertRaisesRegex(client.VideoWorkerError, "Explicit approval"):
                client.dispatch_video_job(denied)
        open_url.assert_not_called()


    def test_worker_manifest_rejects_record_payloads_paths_and_urls(self):
        base = {
            "work_order_id": "11111111-1111-4111-8111-111111111111",
            "payload": {
                "project_id": "project-1",
                "scenes": [{"image_path": "scene.ppm", "duration_seconds": 2,
                            "usage_rights_confirmed": True}],
                "external_processing_approved": True,
                "data_sensitivity": "public",
            },
        }
        unsafe_scenes = [
            [{"image_path": "scene.ppm", "duration_seconds": 2,
              "usage_rights_confirmed": True, "customer_record": "private"}],
            [{"image_path": "../private-record.png", "duration_seconds": 2,
              "usage_rights_confirmed": True}],
            [{"image_path": "https://example.invalid/private.png", "duration_seconds": 2,
              "usage_rights_confirmed": True}],
            [{"image_path": "scene.ppm", "duration_seconds": 2,
              "usage_rights_confirmed": False}],
        ]
        with patch("video_worker_client.urllib.request.build_opener") as open_url:
            for scenes in unsafe_scenes:
                job = dict(base, payload=dict(base["payload"], scenes=scenes))
                with self.subTest(scenes=scenes), self.assertRaises(client.VideoWorkerError):
                    client.dispatch_video_job(job)
        open_url.assert_not_called()


if __name__ == "__main__":
    unittest.main()
