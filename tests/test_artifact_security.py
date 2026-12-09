import hashlib
import os
import socket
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
                self.wfile.write(b"stream: OK\x00")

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
            self.assertEqual(received["command"], b"zINSTREAM\0")
            self.assertEqual(received["payload"], b"protocol-test")
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_clamd_nul_terminated_malware_reply_is_detected(self):
        class FakeConnection:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def settimeout(self, value):
                self.timeout = value
            def sendall(self, data):
                pass
            def recv(self, size):
                return b"stream: Eicar-Signature FOUND\x00"

        fake = FakeConnection()
        with (
            patch.dict(os.environ, {"CLAMD_HOST": "scanner.internal", "CLAMD_PORT": "3310"}),
            patch.object(guard.socket, "getaddrinfo", return_value=[
                (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.20.30.40", 3310))
            ]),
            patch.object(guard.socket, "create_connection", return_value=fake),
        ):
            with self.assertRaises(guard.MalwareDetected):
                guard.scan_with_clamd(b"synthetic-test")


    def test_public_or_mixed_dns_targets_are_rejected_before_connect(self):
        for addresses in (
            [("8.8.8.8", 3310)],
            [("10.0.0.8", 3310), ("1.1.1.1", 3310)],
        ):
            rows = [
                (socket.AF_INET, socket.SOCK_STREAM, 6, "", address)
                for address in addresses
            ]
            with self.subTest(addresses=addresses), patch.dict(
                os.environ, {"CLAMD_HOST": "scanner.internal", "CLAMD_PORT": "3310"}
            ), patch.object(guard.socket, "getaddrinfo", return_value=rows), patch.object(
                guard.socket, "create_connection"
            ) as connect:
                with self.assertRaises(guard.ScannerUnavailable):
                    guard.scan_with_clamd(b"must not leave private network")
                connect.assert_not_called()

    def test_unresolvable_scanner_host_fails_closed(self):
        with patch.dict(os.environ, {"CLAMD_HOST": "scanner.internal", "CLAMD_PORT": "3310"}), patch.object(
            guard.socket, "getaddrinfo", side_effect=OSError("dns")
        ), patch.object(guard.socket, "create_connection") as connect:
            with self.assertRaises(guard.ScannerUnavailable):
                guard.scan_with_clamd(b"sample")
            connect.assert_not_called()


    def test_scanner_self_test_requires_reachable_daemon_and_eicar_detection(self):
        with patch("artifact_security.scanner_status", return_value={
            "configured": True, "reachable": True, "status": "healthy", "fail_closed": True,
        }), patch("artifact_security.scan_with_clamd", side_effect=guard.MalwareDetected("EICAR detected")) as scan:
            result = guard.scanner_self_test()
        self.assertTrue(result["ready"])
        self.assertEqual(result["reason"], "eicar_signature_detected")
        scan.assert_called_once_with(guard.EICAR_TEST_BYTES)

    def test_scanner_self_test_rejects_clean_result_for_eicar(self):
        with patch("artifact_security.scanner_status", return_value={
            "configured": True, "reachable": True, "status": "healthy", "fail_closed": True,
        }), patch("artifact_security.scan_with_clamd", return_value="clean"):
            result = guard.scanner_self_test()
        self.assertFalse(result["ready"])
        self.assertEqual(result["reason"], "eicar_signature_not_detected")

    def test_scanner_self_test_does_not_scan_when_daemon_is_unhealthy(self):
        with patch("artifact_security.scanner_status", return_value={
            "configured": False, "reachable": False, "status": "not_configured", "fail_closed": True,
        }), patch("artifact_security.scan_with_clamd") as scan:
            result = guard.scanner_self_test()
        self.assertFalse(result["ready"])
        scan.assert_not_called()

    def test_scanner_status_reports_fail_closed_when_unconfigured(self):
        with patch.dict(os.environ, {"CLAMD_HOST": ""}, clear=False):
            status = guard.scanner_status()
        self.assertFalse(status["configured"])
        self.assertTrue(status["fail_closed"])
        self.assertFalse(status["uploads_allowed_without_scan"])

    def test_scanner_status_pings_daemon_before_reporting_healthy(self):
        class FakeConnection:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def settimeout(self, value):
                self.timeout = value
            def sendall(self, data):
                self.command = data
            def recv(self, size):
                return b"PONG\0"

        fake = FakeConnection()
        with (
            patch.dict(os.environ, {"CLAMD_HOST": "scanner.internal", "CLAMD_PORT": "3310"}),
            patch.object(guard.socket, "getaddrinfo", return_value=[
                (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.20.30.40", 3310))
            ]),
            patch.object(guard.socket, "create_connection", return_value=fake),
        ):
            status = guard.scanner_status()
        self.assertTrue(status["configured"])
        self.assertTrue(status["reachable"])
        self.assertEqual(status["status"], "healthy")
        self.assertEqual(fake.command, b"zPING\0")


    def test_scanner_status_rejects_public_dns_target_without_connecting(self):
        rows = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", 3310))]
        with patch.dict(os.environ, {"CLAMD_HOST": "scanner.example", "CLAMD_PORT": "3310"}), patch.object(
            guard.socket, "getaddrinfo", return_value=rows
        ), patch.object(guard.socket, "create_connection") as connect:
            status = guard.scanner_status()
        self.assertTrue(status["configured"])
        self.assertFalse(status["reachable"])
        self.assertTrue(status["fail_closed"])
        connect.assert_not_called()

    def test_scanner_status_reports_unreachable_daemon(self):
        with (
            patch.dict(os.environ, {"CLAMD_HOST": "scanner.internal", "CLAMD_PORT": "3310"}),
            patch.object(guard.socket, "getaddrinfo", return_value=[
                (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.20.30.40", 3310))
            ]),
            patch.object(guard.socket, "create_connection", side_effect=OSError("offline")),
        ):
            status = guard.scanner_status()
        self.assertTrue(status["configured"])
        self.assertFalse(status["reachable"])
        self.assertEqual(status["status"], "unreachable")
        self.assertTrue(status["fail_closed"])


if __name__ == "__main__":
    unittest.main()
