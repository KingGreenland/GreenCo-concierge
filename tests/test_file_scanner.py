import os
import socket
import unittest
from unittest.mock import patch

import file_scanner


class FakeSocket:
    def __init__(self, response):
        self.response = response
        self.sent = []
        self.connected = None
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def settimeout(self, value):
        self.timeout = value
    def connect(self, address):
        self.connected = address
    def sendall(self, data):
        self.sent.append(data)
    def recv(self, size):
        result, self.response = self.response[:size], self.response[size:]
        return result


class FileScannerTests(unittest.TestCase):
    def test_missing_scanner_keeps_file_quarantined(self):
        with patch.dict(os.environ, {"CLAMD_HOST": "", "CLAMD_PORT": "3310"}):
            result = file_scanner.scan_bytes(b"sample")
        self.assertEqual(result["status"], "quarantined")

    def test_rejects_public_scanner_address(self):
        record = (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", 3310))
        with patch.object(file_scanner.socket, "getaddrinfo", return_value=[record]):
            result = file_scanner.scan_bytes(b"sample")
        self.assertEqual(result["status"], "quarantined")
        self.assertFalse(result["status"] == "clean")

    def test_accepts_private_scanner_and_streams_in_chunks(self):
        record = (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.20.0.5", 3310))
        fake = FakeSocket(b"stream: OK\x00")
        with patch.dict(os.environ, {"CLAMD_HOST": "clamd-internal", "CLAMD_PORT": "3310"}), \
             patch.object(file_scanner.socket, "getaddrinfo", return_value=[record]), \
             patch.object(file_scanner.socket, "socket", return_value=fake):
            result = file_scanner.scan_bytes(b"hello")
        self.assertEqual(result["status"], "clean")
        self.assertEqual(fake.connected, ("10.20.0.5", 3310))
        self.assertEqual(fake.sent[0], b"zINSTREAM\x00")
        self.assertEqual(fake.sent[-1], (0).to_bytes(4, "big"))

    def test_malware_verdict_is_rejected(self):
        record = (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.20.0.5", 3310))
        fake = FakeSocket(b"stream: Eicar-Test-Signature FOUND\x00")
        with patch.dict(os.environ, {"CLAMD_HOST": "clamd-internal", "CLAMD_PORT": "3310"}), \
             patch.object(file_scanner.socket, "getaddrinfo", return_value=[record]), \
             patch.object(file_scanner.socket, "socket", return_value=fake):
            result = file_scanner.scan_bytes(b"sample")
        self.assertEqual(result["status"], "rejected")

    def test_invalid_port_fails_closed(self):
        with patch.dict(os.environ, {"CLAMD_HOST": "clamd-internal", "CLAMD_PORT": "not-a-port"}):
            result = file_scanner.scan_bytes(b"sample")
        self.assertEqual(result["status"], "quarantined")


if __name__ == "__main__":
    unittest.main()
