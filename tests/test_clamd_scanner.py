import socket
import struct
import unittest
from unittest.mock import patch

import clamd_scanner


class FakeSocket:
    def __init__(self, response=b"stream: OK\\x00"):
        self.response = response
        self.sent = []
        self.closed = False
    def settimeout(self, value):
        self.timeout = value
    def sendall(self, data):
        self.sent.append(data)
    def recv(self, size):
        if self.response:
            data, self.response = self.response[:size], self.response[size:]
            return data
        return b""
    def close(self):
        self.closed = True


class ClamDScannerTests(unittest.TestCase):
    def test_scanner_is_disabled_without_configuration(self):
        with patch.dict("os.environ", {"CLAMD_SOCKET_PATH": "", "CLAMD_HOSTPORT": ""}):
            self.assertFalse(clamd_scanner.is_configured())

    def test_tcp_scanner_rejects_public_ip(self):
        record = (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", 3310))
        with patch.object(clamd_scanner.socket, "getaddrinfo", return_value=[record]):
            with self.assertRaises(clamd_scanner.ScannerUnavailable):
                clamd_scanner._private_addresses("scanner.example", 3310)

    def test_tcp_scanner_accepts_private_ip(self):
        record = (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.20.0.5", 3310))
        with patch.object(clamd_scanner.socket, "getaddrinfo", return_value=[record]):
            self.assertEqual(clamd_scanner._private_addresses("clamd.internal", 3310), [record])

    def test_interprets_clean_and_infected_results(self):
        self.assertEqual(clamd_scanner._interpret_response(b"stream: OK\\x00")["status"], "clean")
        with self.assertRaises(clamd_scanner.MalwareDetected):
            clamd_scanner._interpret_response(b"stream: Test-Signature FOUND\\x00")
        with self.assertRaises(clamd_scanner.ScannerUnavailable):
            clamd_scanner._interpret_response(b"stream: ERROR\\x00")

    def test_streams_file_using_bounded_instream_chunks(self):
        fake = FakeSocket()
        with patch.object(clamd_scanner, "_connect", return_value=fake):
            result = clamd_scanner.scan_bytes(b"hello world")
        self.assertEqual(result["status"], "clean")
        self.assertEqual(fake.sent[0], b"zINSTREAM\\x00")
        self.assertEqual(fake.sent[1], struct.pack("!I", 11))
        self.assertEqual(fake.sent[2], b"hello world")
        self.assertEqual(fake.sent[3], b"\\x00\\x00\\x00\\x00")
        self.assertTrue(fake.closed)

    def test_rejects_empty_or_oversized_content(self):
        with self.assertRaises(ValueError):
            clamd_scanner.scan_bytes(b"")
        with self.assertRaises(ValueError):
            clamd_scanner.scan_bytes(b"x" * (clamd_scanner.MAX_SCAN_BYTES + 1))


if __name__ == "__main__":
    unittest.main()
