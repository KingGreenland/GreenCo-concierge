import os
import unittest
from unittest.mock import patch

import greenco_clone_interface_client as client_module


class CloneInterfaceClientTests(unittest.TestCase):
    def test_default_render_clone_identity_remains_supported(self):
        with patch.dict(os.environ, {
            "GREENCO_CLONE_INTERFACE_TOKEN": "test-token",
            "RENDER_SERVICE_ID": client_module.DEFAULT_RENDER_SERVICE_ID,
            "GREENCO_CLONE_PUBLIC_HOST": "",
            "GREENCO_CLONE_PUBLIC_URL": "",
            "GREENCO_CLONE_SERVICE_ID": "incorrect-logical-id",
            "GREENCO_CLONE_ID": "",
        }, clear=True):
            client = client_module.CloneConciergeClient()
        self.assertEqual(client.expected_host, "greenco-concierge-evolution-test.onrender.com")
        self.assertEqual(client.expected_service_id, client_module.DEFAULT_RENDER_SERVICE_ID)

    def test_explicit_migrated_clone_host_and_identity_are_supported(self):
        with patch.dict(os.environ, {
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": "greenco-concierge-evolution-test",
            "GREENCO_CLONE_PUBLIC_HOST": "brain.example.org",
            "GREENCO_CLONE_PUBLIC_URL": "https://brain.example.org",
            "GREENCO_CLONE_SERVICE_ID": "greenco-concierge-evolution-test",
            "GREENCO_CLONE_INTERFACE_TOKEN": "test-token",
            "RENDER_SERVICE_ID": "",
        }, clear=True):
            client = client_module.CloneConciergeClient()
        self.assertEqual(client.expected_host, "brain.example.org")
        self.assertEqual(client.expected_service_id, "greenco-concierge-evolution-test")

    def test_arbitrary_host_is_rejected_without_explicit_owner_configuration(self):
        with patch.dict(os.environ, {
            "GREENCO_CLONE_INTERFACE_TOKEN": "test-token",
            "GREENCO_CLONE_PUBLIC_HOST": "",
            "GREENCO_CLONE_PUBLIC_URL": "",
            "GREENCO_CLONE_CONCIERGE_URL": "",
            "GREENCO_CLONE_SERVICE_ID": "",
            "RENDER_SERVICE_ID": "",
            "GREENCO_CLONE_ID": "",
        }, clear=True):
            with self.assertRaisesRegex(ValueError, "configured Clone host"):
                client_module.CloneConciergeClient(base_url="https://other.example.org")

    def test_status_requires_expected_clone_identity_and_host(self):
        with patch.dict(os.environ, {
            "GREENCO_CLONE_INTERFACE_TOKEN": "test-token",
            "RENDER_SERVICE_ID": client_module.DEFAULT_RENDER_SERVICE_ID,
            "GREENCO_CLONE_PUBLIC_HOST": "",
            "GREENCO_CLONE_PUBLIC_URL": "",
            "GREENCO_CLONE_SERVICE_ID": "",
            "GREENCO_CLONE_ID": "",
        }, clear=True):
            client = client_module.CloneConciergeClient()
        good = {
            "interface_id": client_module.EXPECTED_INTERFACE_ID,
            "status": "connected",
            "concierge": {
                "id": client_module.EXPECTED_CONCIERGE_ID,
                "service_id": client.expected_service_id,
                "url": "https://" + client.expected_host,
            },
            "master_concierge_connected": False,
        }
        with patch.object(client, "_request", return_value=good):
            self.assertEqual(client.status(), good)
        bad = dict(good)
        bad["concierge"] = dict(good["concierge"], service_id="master-service")
        with patch.object(client, "_request", return_value=bad):
            with self.assertRaisesRegex(client_module.CloneInterfaceError, "service identity"):
                client.status()


if __name__ == "__main__":
    unittest.main()
