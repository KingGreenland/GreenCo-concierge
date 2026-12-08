import unittest

from greenco_clone_command_client import (
    ALLOWED_COMMANDS, CloneCommandClient, CloneCommandClientError,
    DEFAULT_BASE_URL,
)


def status_payload(**identity_changes):
    identity = {
        "service_id": "srv-dc9j8jou01pc73a9sa10",
        "service_name": "greenco-concierge-evolution-test",
        "is_clone": True,
        "interface_version": "clone-command-interface/1.0",
        "master_target_configured": False,
        "fallback_target_configured": False,
    }
    identity.update(identity_changes)
    return {"status": "responding", "identity": identity, "command_scope": "clone_only"}


class FakeCloneClient(CloneCommandClient):
    def __init__(self, responses):
        super().__init__(base_url=DEFAULT_BASE_URL, token="t" * 40)
        self.responses = list(responses)
        self.calls = []

    def _request(self, method, path, payload=None):
        self.calls.append((method, path, payload))
        if not self.responses:
            raise AssertionError("Unexpected extra request")
        return self.responses.pop(0)


class CloneCommandClientTests(unittest.TestCase):
    def test_client_pins_exact_clone_host(self):
        with self.assertRaises(ValueError):
            CloneCommandClient(base_url="https://greenco-concierge.onrender.com", token="t" * 40)
        with self.assertRaises(ValueError):
            CloneCommandClient(base_url="http://greenco-concierge-evolution-test.onrender.com", token="t" * 40)
        with self.assertRaises(ValueError):
            CloneCommandClient(base_url="https://greenco-concierge-evolution-test.onrender.com/redirect", token="t" * 40)

    def test_client_requires_token(self):
        with self.assertRaises(ValueError):
            CloneCommandClient(token="short")

    def test_status_requires_exact_clone_identity_and_no_master_fallback(self):
        client = FakeCloneClient([status_payload()])
        self.assertEqual(client.status()["status"], "responding")
        for changes in (
            {"service_id": "srv-master"},
            {"is_clone": False},
            {"master_target_configured": True},
            {"fallback_target_configured": True},
            {"interface_version": "unexpected"},
        ):
            with self.subTest(changes=changes):
                client = FakeCloneClient([status_payload(**changes)])
                with self.assertRaises(CloneCommandClientError):
                    client.status()

    def test_command_checks_identity_before_sending_allowlisted_command(self):
        client = FakeCloneClient([
            status_payload(),
            {"ok": True, "result": {"agents": []}},
        ])
        self.assertEqual(client.roster(), {"agents": []})
        self.assertEqual(client.calls[0][0:2], ("GET", "/api/clone-interface/status"))
        self.assertEqual(client.calls[1][0:2], ("POST", "/api/clone-interface/commands"))
        self.assertEqual(client.calls[1][2]["command"], "get_roster")

    def test_unknown_command_is_rejected_before_network(self):
        client = FakeCloneClient([status_payload()])
        with self.assertRaises(ValueError):
            client.command("resume_master")
        self.assertEqual(client.calls, [])
        self.assertEqual(len(ALLOWED_COMMANDS), 6)

    def test_agent_registry_events_are_labeled_as_registry_events(self):
        client = FakeCloneClient([
            status_payload(),
            {"ok": True, "result": {"events": [], "log_scope": "agent-keyed registry events"}},
        ])
        result = client.agent_registry_events("greenco-librarian")
        self.assertEqual(result["log_scope"], "agent-keyed registry events")

    def test_work_order_cannot_cross_approval_boundary(self):
        client = FakeCloneClient([
            status_payload(),
            {"ok": True, "result": {
                "accepted": True, "approval_required": True,
                "execution_authorized": False, "deployment_authorized": False,
            }},
        ])
        result = client.submit_work_order(domain="research", objective="Index English volume")
        self.assertTrue(result["approval_required"])
        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["deployment_authorized"])

    def test_work_order_response_missing_approval_gate_is_rejected(self):
        client = FakeCloneClient([
            status_payload(),
            {"ok": True, "result": {
                "accepted": True, "approval_required": False,
                "execution_authorized": True, "deployment_authorized": False,
            }},
        ])
        with self.assertRaises(CloneCommandClientError):
            client.submit_work_order(domain="research", objective="Unsafe test")


if __name__ == "__main__":
    unittest.main()
