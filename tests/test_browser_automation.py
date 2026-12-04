import unittest

import browser_automation as browser


class FakeDriver:
    def __init__(self):
        self.current_url = "https://example.com/"
        self.calls = []
        self.navigation_guard = None

    def set_navigation_guard(self, callback):
        self.navigation_guard = callback

    def goto(self, url):
        if self.navigation_guard:
            self.navigation_guard(url)
        self.current_url = url
        self.calls.append(("goto", url))

    def click(self, selector):
        self.calls.append(("click", selector))

    def fill(self, selector, value):
        self.calls.append(("fill", selector, value))

    def select(self, selector, value):
        self.calls.append(("select", selector, value))

    def read_text(self, selector):
        self.calls.append(("read_text", selector))
        return "sample"

    def wait_for(self, selector):
        self.calls.append(("wait_for", selector))

    def screenshot(self):
        self.calls.append(("screenshot",))


class BrowserAutomationTests(unittest.TestCase):
    def test_plan_requires_owner_allowlist_and_https(self):
        with self.assertRaises(browser.BrowserAutomationError):
            browser.build_browser_plan({"start_url": "http://example.com", "actions": [{"type": "read_text", "selector": "h1"}]}, allowed_hosts={"example.com"})

    def test_plan_blocks_unapproved_hosts_and_embedded_credentials(self):
        for url in ("https://evil.example/", "https://user:pass@example.com/", "https://127.0.0.1/", "https://[::1]/"):
            with self.subTest(url=url):
                with self.assertRaises(browser.BrowserAutomationError):
                    browser.build_browser_plan({"start_url": url, "actions": [{"type": "read_text", "selector": "h1"}]}, allowed_hosts={"example.com"})

    def test_plan_blocks_sensitive_fields_and_credential_values(self):
        base = {"start_url": "https://example.com", "actions": []}
        for action in (
            {"type": "fill", "selector": "#password", "field_name": "password", "value": "not-a-real-password", "human_approved": True, "approval_reason": "test"},
            {"type": "fill", "selector": "#key", "field_name": "api_key", "value": "sk_live_1234567890", "human_approved": True, "approval_reason": "test"},
        ):
            with self.subTest(action=action):
                with self.assertRaises(browser.BrowserAutomationError):
                    browser.build_browser_plan({**base, "actions": [action]}, allowed_hosts={"example.com"})

    def test_plan_blocks_financial_and_external_submission_actions(self):
        for kind in ("submit", "payment", "purchase", "download", "upload", "publish", "execute_script"):
            with self.subTest(kind=kind):
                with self.assertRaises(browser.BrowserAutomationError):
                    browser.build_browser_plan({
                        "start_url": "https://example.com",
                        "actions": [{"type": kind}],
                    }, allowed_hosts={"example.com"})

    def test_interactive_actions_require_per_step_human_approval(self):
        with self.assertRaisesRegex(browser.BrowserAutomationError, "explicit human approval"):
            browser.build_browser_plan({
                "start_url": "https://example.com",
                "actions": [{"type": "click", "selector": "button.open"}],
            }, allowed_hosts={"example.com"})

    def test_execution_requires_owner_user_and_isolated_runtime(self):
        plan = browser.build_browser_plan({
            "start_url": "https://example.com",
            "actions": [{"type": "read_text", "selector": "h1"}],
        }, allowed_hosts={"example.com"})
        with self.assertRaises(PermissionError):
            browser.execute_browser_plan(plan, FakeDriver(), owner_approved=True, user_approved=True, isolated_runtime=False, allowed_hosts={"example.com"})

    def test_safe_execution_uses_injected_driver_and_records_actions(self):
        plan = browser.build_browser_plan({
            "start_url": "https://example.com",
            "actions": [
                {"type": "navigate", "url": "https://example.com/docs"},
                {"type": "read_text", "selector": "h1"},
                {"type": "click", "selector": "a.help", "human_approved": True, "approval_reason": "Open documentation"},
            ],
        }, allowed_hosts={"example.com"})
        driver = FakeDriver()
        result = browser.execute_browser_plan(plan, driver, owner_approved=True, user_approved=True, isolated_runtime=True, allowed_hosts={"example.com"}, member_id="member-1", access_grant_id="grant-1", access_checker=lambda *args: True)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["actions_completed"], 4)
        self.assertFalse(result["payment_performed"])
        self.assertEqual(len(result["audit"]), 4)


    def test_execution_requires_member_specific_grant(self):
        plan = browser.build_browser_plan({
            "start_url": "https://example.com",
            "actions": [{"type": "read_text", "selector": "h1"}],
        }, allowed_hosts={"example.com"})
        driver = FakeDriver()
        with self.assertRaisesRegex(PermissionError, "member-specific"):
            browser.execute_browser_plan(plan, driver, owner_approved=True, user_approved=True,
                                         isolated_runtime=True, allowed_hosts={"example.com"})
        self.assertEqual(driver.calls, [])

    def test_execution_checks_member_grant_for_each_action(self):
        plan = browser.build_browser_plan({
            "start_url": "https://example.com",
            "actions": [{"type": "read_text", "selector": "h1"}],
        }, allowed_hosts={"example.com"})
        calls = []
        def checker(member_id, grant_id, resource_type, resource_ref, action):
            calls.append((member_id, grant_id, resource_type, resource_ref, action))
            return action == "read"
        result = browser.execute_browser_plan(
            plan, FakeDriver(), owner_approved=True, user_approved=True,
            isolated_runtime=True, allowed_hosts={"example.com"},
            member_id="member-1", access_grant_id="grant-1", access_checker=checker,
        )
        self.assertEqual(result["status"], "completed")
        self.assertEqual([x[-1] for x in calls], ["read", "read"])

    def test_member_grant_denial_stops_browser_before_unapproved_action(self):
        plan = browser.build_browser_plan({
            "start_url": "https://example.com",
            "actions": [{"type": "click", "selector": "a.help", "human_approved": True, "approval_reason": "Open help"}],
        }, allowed_hosts={"example.com"})
        driver = FakeDriver()
        def checker(member_id, grant_id, resource_type, resource_ref, action):
            return action == "read"
        with self.assertRaisesRegex(PermissionError, "has not authorized"):
            browser.execute_browser_plan(
                plan, driver, owner_approved=True, user_approved=True,
                isolated_runtime=True, allowed_hosts={"example.com"},
                member_id="member-1", access_grant_id="grant-1", access_checker=checker,
            )
        self.assertEqual([x[0] for x in driver.calls], ["goto"])


    def test_browser_driver_must_support_pre_request_authorization_guard(self):
        plan = browser.build_browser_plan({
            "start_url": "https://example.com",
            "actions": [{"type": "read_text", "selector": "h1"}],
        }, allowed_hosts={"example.com"})
        class UnguardedDriver:
            current_url = "https://example.com"
            def goto(self, url):
                raise AssertionError("Unguarded navigation must never run")
        with self.assertRaisesRegex(browser.BrowserRuntimeUnavailable, "before every navigation"):
            browser.execute_browser_plan(
                plan, UnguardedDriver(), owner_approved=True, user_approved=True,
                isolated_runtime=True, allowed_hosts={"example.com"},
                member_id="member-1", access_grant_id="grant-1",
                access_checker=lambda *args: True,
            )

    def test_click_selectors_for_submit_or_payment_are_blocked(self):
        for selector in ("button[type=submit]", "#checkout", "#delete-account"):
            with self.subTest(selector=selector):
                with self.assertRaises(browser.BrowserAutomationError):
                    browser.build_browser_plan({
                        "start_url": "https://example.com",
                        "actions": [{
                            "type": "click", "selector": selector,
                            "human_approved": True, "approval_reason": "test",
                        }],
                    }, allowed_hosts={"example.com"})

    def test_modified_plan_is_rejected_before_driver_execution(self):
        plan = browser.build_browser_plan({
            "start_url": "https://example.com",
            "actions": [{"type": "read_text", "selector": "h1"}],
        }, allowed_hosts={"example.com"})
        plan["actions"][0]["type"] = "payment"
        driver = FakeDriver()
        with self.assertRaises(browser.BrowserAutomationError):
            browser.execute_browser_plan(plan, driver, owner_approved=True, user_approved=True,
                                         isolated_runtime=True, allowed_hosts={"example.com"}, member_id="member-1", access_grant_id="grant-1", access_checker=lambda *args: True)
        self.assertEqual(driver.calls, [])

    def test_execution_cannot_widen_plan_allowlist(self):
        plan = browser.build_browser_plan({
            "start_url": "https://example.com",
            "actions": [{"type": "read_text", "selector": "h1"}],
        }, allowed_hosts={"example.com"})
        plan["actions"] = [{"type": "navigate", "url": "https://evil.example", "host": "evil.example"}]
        with self.assertRaises(browser.BrowserAutomationError):
            browser.execute_browser_plan(
                plan, FakeDriver(), owner_approved=True, user_approved=True,
                isolated_runtime=True, allowed_hosts={"example.com", "evil.example"},
                member_id="member-1", access_grant_id="grant-1", access_checker=lambda *args: True,
            )

    def test_execution_stops_if_driver_navigates_outside_allowlist(self):
        plan = browser.build_browser_plan({
            "start_url": "https://example.com",
            "actions": [{"type": "navigate", "url": "https://example.com/docs"}],
        }, allowed_hosts={"example.com"})

        class RedirectingDriver(FakeDriver):
            def goto(self, url):
                self.current_url = "https://evil.example/"
        with self.assertRaises(browser.BrowserAutomationError):
            browser.execute_browser_plan(plan, RedirectingDriver(), owner_approved=True, user_approved=True, isolated_runtime=True, allowed_hosts={"example.com"}, member_id="member-1", access_grant_id="grant-1", access_checker=lambda *args: True)


if __name__ == "__main__":
    unittest.main()
