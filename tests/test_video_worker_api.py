import unittest
from unittest.mock import patch

import video_worker_api


class VideoWorkerAuthenticationTests(unittest.TestCase):
    def test_signed_request_is_accepted_with_configured_secret(self):
        body = b'{"job":"test"}'
        timestamp = "1893456000"
        with patch.dict("os.environ", {"GREENCO_VIDEO_WORKER_SECRET": "s" * 48}), \
             patch("video_worker_api.time.time", return_value=1893456000):
            signature = video_worker_api._signature(timestamp, body)
            self.assertTrue(video_worker_api._verify(timestamp, signature, body))

    def test_modified_body_is_rejected(self):
        timestamp = "1893456000"
        with patch.dict("os.environ", {"GREENCO_VIDEO_WORKER_SECRET": "s" * 48}), \
             patch("video_worker_api.time.time", return_value=1893456000):
            signature = video_worker_api._signature(timestamp, b"original")
            self.assertFalse(video_worker_api._verify(timestamp, signature, b"modified"))

    def test_stale_request_is_rejected(self):
        with patch.dict("os.environ", {"GREENCO_VIDEO_WORKER_SECRET": "s" * 48}), \
             patch("video_worker_api.time.time", return_value=1893456000):
            signature = video_worker_api._signature("1893450000", b"payload")
            self.assertFalse(video_worker_api._verify("1893450000", signature, b"payload"))


if __name__ == "__main__":
    unittest.main()
