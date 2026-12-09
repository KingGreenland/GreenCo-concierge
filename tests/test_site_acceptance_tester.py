import threading
import unittest

from greenco_site_acceptance_tester import (
    BUSY, DEGRADED, OFFLINE, READY, SiteAcceptanceTester,
    SiteAcceptanceTesterError,
)


class SiteAcceptanceTesterTests(unittest.TestCase):
    def test_runs_registered_checks_and_records_independent_history(self):
        tester = SiteAcceptanceTester()
        tester.register_check("identity", lambda context: context["clone"] is True)
        tester.register_check("safe_boundary", lambda context: {
            "passed": context["network"] is False,
            "detail": "network disabled",
            "evidence": {"mode": "offline"},
        })
        report = tester.run({"clone": True, "network": False})
        self.assertTrue(report["accepted"])
        self.assertEqual(report["state"], READY)
        self.assertEqual(report["summary"]["passed"], 2)
        self.assertFalse(report["safety"]["network_accessed"])
        self.assertFalse(report["safety"]["database_accessed"])
        self.assertEqual(tester.status()["history_count"], 1)
        self.assertEqual(len(tester.history()), 1)

    def test_failure_degrades_site_tester_without_hiding_check(self):
        tester = SiteAcceptanceTester()
        tester.register_check("boundary", lambda context: False)
        report = tester.run({})
        self.assertFalse(report["accepted"])
        self.assertEqual(report["state"], DEGRADED)
        self.assertEqual(report["results"][0]["status"], "failed")

    def test_check_exception_is_sanitized(self):
        tester = SiteAcceptanceTester()
        def broken(_context):
            raise RuntimeError("private detail must not leak")
        tester.register_check("broken", broken)
        report = tester.run({})
        self.assertEqual(report["results"][0]["status"], "error")
        self.assertEqual(report["results"][0]["detail"], "RuntimeError")
        self.assertNotIn("private detail", str(report))

    def test_instances_have_independent_state_and_history(self):
        first = SiteAcceptanceTester("site-a")
        second = SiteAcceptanceTester("site-b")
        first.register_check("pass", lambda _context: True)
        first.run({})
        self.assertEqual(first.state, READY)
        self.assertEqual(second.state, READY)
        self.assertEqual(len(first.history()), 1)
        self.assertEqual(len(second.history()), 0)

    def test_offline_tester_refuses_to_run(self):
        tester = SiteAcceptanceTester()
        tester.register_check("pass", lambda _context: True)
        tester.set_offline("maintenance")
        report = tester.run({})
        self.assertEqual(report["state"], OFFLINE)
        self.assertFalse(report["accepted"])

    def test_duplicate_checks_are_rejected(self):
        tester = SiteAcceptanceTester()
        tester.register_check("identity", lambda _context: True)
        with self.assertRaises(SiteAcceptanceTesterError):
            tester.register_check("identity", lambda _context: True)

    def test_concurrent_run_is_reported_busy(self):
        tester = SiteAcceptanceTester()
        entered = threading.Event()
        release = threading.Event()
        def wait_check(_context):
            entered.set()
            release.wait(2)
            return True
        tester.register_check("wait", wait_check)
        result = {}
        thread = threading.Thread(target=lambda: result.setdefault("report", tester.run({})))
        thread.start()
        self.assertTrue(entered.wait(1))
        concurrent = tester.run({})
        release.set()
        thread.join(2)
        self.assertEqual(concurrent["state"], BUSY)
        self.assertTrue(result["report"]["accepted"])


if __name__ == "__main__":
    unittest.main()
