import unittest
from unittest.mock import patch
import connection_checker_store as cc


class CheckerStorePolicyTests(unittest.TestCase):
    def test_only_https_and_public_destination_syntax(self):
        self.assertEqual(cc.validate_url("https://example.org/report"),"https://example.org/report")
        for value in ("http://example.org","https://localhost/x","https://127.0.0.1/x","https://10.0.0.1/x","https://user:pw@example.org"):
            with self.subTest(value=value), self.assertRaises(cc.CheckerError): cc.validate_url(value)

    def test_auto_close_waits_for_seal_and_every_transfer(self):
        # Exercise database transition contract with a fake connection transaction.
        class Result:
            def __init__(self,row=None): self.row=row
            def fetchone(self): return self.row
        class Fake:
            def __init__(self): self.calls=[]; self.session={"status":"active","sealed":True}
            def execute(self,q,args=()):
                self.calls.append((q,args))
                if "SELECT * FROM connection_checker_sessions" in q: return Result(self.session)
                if "SELECT COUNT(*) AS n" in q: return Result({"n":1})
                return Result({})
        fake=Fake()
        cc._auto_close(fake,"sid")
        self.assertFalse(any("session_auto_closed" in str(c) for c in fake.calls))
        fake.calls=[]; fake.execute=lambda q,args=(): Result({"n":0}) if "COUNT(*)" in q else Result(fake.session)
        cc._auto_close(fake,"sid")
        self.assertTrue(any("UPDATE connection_checker_sessions SET status='closed'" in q for q,_ in fake.calls))


if __name__=="__main__": unittest.main()
