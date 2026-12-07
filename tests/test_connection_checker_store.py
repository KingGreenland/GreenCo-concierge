import unittest
import connection_checker_store as cc


class CheckerStorePolicyTests(unittest.TestCase):
    def test_only_https_and_public_destination_syntax(self):
        self.assertEqual(cc.validate_url("https://example.org/report"), "https://example.org/report")
        for value in ("http://example.org", "https://localhost/x", "https://127.0.0.1/x",
                      "https://10.0.0.1/x", "https://user:pw@example.org"):
            with self.subTest(value=value), self.assertRaises(cc.CheckerError):
                cc.validate_url(value)

    def test_auto_close_waits_for_seal_and_every_transfer(self):
        class Result:
            def __init__(self, row=None): self.row = row
            def fetchone(self): return self.row
        class Fake:
            def __init__(self, pending):
                self.calls = []
                self.pending = pending
                self.session = {"status": "active", "sealed": True}
            def execute(self, query, args=()):
                self.calls.append((query, args))
                if "SELECT * FROM connection_checker_sessions" in query:
                    return Result(self.session)
                if "SELECT COUNT(*) AS n" in query:
                    return Result({"n": self.pending})
                return Result({})
        with_pending = Fake(1)
        cc._auto_close(with_pending, "sid")
        self.assertFalse(any("session_auto_closed" in str(call) for call in with_pending.calls))
        self.assertFalse(any("SET status='closed'" in query for query, _ in with_pending.calls))
        drained = Fake(0)
        cc._auto_close(drained, "sid")
        self.assertTrue(any("UPDATE connection_checker_sessions SET status='closed'" in query
                            for query, _ in drained.calls))
        self.assertTrue(any(len(args) > 2 and args[2] == "session_auto_closed" for query, args in drained.calls))


if __name__ == "__main__":
    unittest.main()
