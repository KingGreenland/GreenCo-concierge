import hashlib
import os
import socketserver
import struct
import threading
import unittest
from unittest.mock import patch

import artifact_security as guard


class ArtifactSecurityTests(unittest.TestCase):
    def test_upload_requires_configured_scanner(self):
        with patch.dict(os.environ, {"CLAMD_HOST": ""}, clear=False):
            with self.assertRaises(guard.ScannerUnavailable):
                guard.scan_with_clamd(b"hello")

    def test_clean_upload_returns_integrity_manifest(self):
        raw = b"customer evidence"
        with patch("artifact_security.scan_with_clamd", return_value="clean"):
            result = guard.inspect_upload("receipt.txt", "text/plain", raw)
        self.assertEqual(result["filename"], "receipt.txt")
        self.assertEqual(result["byte_length"], len(raw))
        self.assertEqual(result["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(result["scan_status"], "clean")

    def test_malware_result_rejects_upload(self):
        with patch("artifact_security.scan_with_clamd", side_effect=guard.MalwareDetected("infected")):
            with self.assertRaises(guard.MalwareDetected):
                guard.inspect_upload("receipt.txt", "text/plain", b"evidence")

    def test_scanner_error_does_not_fail_open(self):
        with patch("artifact_security.scan_with_clamd", side_effect=guard.ScannerUnavailable("offline")):
            with self.assertRaises(guard.ScannerUnavailable):
                guard.inspect_upload("receipt.txt", "text/plain", b"evidence")

    def test_rejects_path_traversal_and_active_content_names(self):
        for name in ("../receipt.txt", "folder\\receipt.txt", "invoice.html", "payload.exe"):
            with self.subTest(name=name):
                with self.assertRaises(guard.ArtifactSecurityError):
                    guard.safe_filename(name)

    def test_rejects_declared_image_with_wrong_magic_bytes(self):
        with patch("artifact_security.scan_with_clamd", return_value="clean"):
            with self.assertRaisesRegex(guard.ArtifactSecurityError, "does not match"):
                guard.inspect_upload("photo.png", "image/png", b"not a png")


    def test_clamd_instream_protocol_sends_framed_content(self):
        received = {"command": b"", "payload": b""}

        class Handler(socketserver.StreamRequestHandler):
            def handle(self):
                received["command"] = self.rfile.read(10)
                chunks = []
                while True:
                    header = self.rfile.read(4)
                    if len(header) != 4:
                        break
                    size = struct.unpack("!I", header)[0]
                    if size == 0:
                        break
                    chunks.append(self.rfile.read(size))
                received["payload"] = b"".join(chunks)
                self.wfile.write(b"stream: OK\\n")

        class Server(socketserver.TCPServer):
            allow_reuse_address = True

        server = Server(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with patch.dict(os.environ, {
                "CLAMD_HOST": "127.0.0.1",
                "CLAMD_PORT": str(server.server_address[1]),
            }):
                self.assertEqual(guard.scan_with_clamd(b"protocol-test"), "clean")
            self.assertEqual(received["command"], b"zINSTREAM\\0")
            self.assertEqual(received["payload"], b"protocol-test")
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_scanner_status_reports_fail_closed_when_unconfigured(self):
        with patch.dict(os.environ, {"CLAMD_HOST": ""}, clear=False):
            status = guard.scanner_status()
        self.assertFalse(status["configured"])
        self.assertTrue(status["fail_closed"])
        self.assertFalse(status["uploads_allowed_without_scan"])


if __name__ == "__main__":
    unittest.main()
