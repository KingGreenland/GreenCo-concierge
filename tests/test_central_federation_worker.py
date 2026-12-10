import unittest
import uuid
from unittest.mock import Mock, patch

import central_federation_worker as worker


class FakeStore:
    def __init__(self, items=None):
        self.items = list(items or [])
        self.delivered = []
        self.retries = []
        self.replies = {}
        self.acks = []

    def enqueue(self, company_id, payload, max_attempts):
        key = (company_id, payload["message_id"])
        existing = self.replies.get(("queue", key))
        if existing:
            return existing
        result = {"message_id": payload["message_id"], "status": "queued"}
        self.replies[("queue", key)] = result
        return result

    def claim_next(self, lease_seconds):
        if not self.items:
            return None
        return self.items.pop(0)

    def mark_delivered(self, queue_id):
        self.delivered.append(queue_id)

    def schedule_retry(self, queue_id, attempts, max_attempts, delay_seconds, error_code):
        self.retries.append((queue_id, attempts, max_attempts, delay_seconds, error_code))
        return "dead_letter" if attempts >= max_attempts else "queued"

    def persist_reply(self, company_id, message_id, payload):
        key = (company_id, message_id)
        created = key not in self.replies
        self.replies[key] = payload
        return created

    def mark_reply_acknowledged(self, company_id, message_id):
        self.acks.append((company_id, message_id))

    def list_deliveries(self, status, limit):
        return [{"status": status, "limit": limit}]

    def retry_dead_letter(self, company_id, message_id):
        return {"company_id": company_id, "message_id": message_id, "status": "queued"}


class FakePeerProvider:
    def __init__(self, peers):
        self.peers = peers

    def list_peers(self):
        return self.peers


class FakeSecretProvider(worker.SecretProvider):
    def get_secret(self, name):
        return "gcf_" + "x" * 64


class FakeConnector:
    def __init__(self, base_url, token, *, allowed_hosts):
        self.base_url = base_url
        self.token = token
        self.allowed_hosts = allowed_hosts
        self.sent = []
        self.acked = []

    def send_message(self, company_id, concierge_id, payload):
        self.sent.append((company_id, concierge_id, payload))
        return {"received": True}

    def poll_replies(self, company_id):
        return []

    def acknowledge_reply(self, company_id, message_id):
        self.acked.append((company_id, message_id))
        return {"acknowledged": True}


class ConnectorFactory:
    def __init__(self, replies=None, fail_send=False, fail_ack=False):
        self.replies = replies or []
        self.fail_send = fail_send
        self.fail_ack = fail_ack
        self.instances = []

    def __call__(self, base_url, token, *, allowed_hosts):
        instance = FakeConnector(base_url, token, allowed_hosts=allowed_hosts)
        instance.poll_replies = lambda company_id: self.replies
        if self.fail_send:
            def fail(*args, **kwargs):
                raise worker.ConnectorError("Peer connection failed.")
            instance.send_message = fail
        if self.fail_ack:
            def fail_acknowledge(*args, **kwargs):
                raise worker.ConnectorError("Peer acknowledgement failed.")
            instance.acknowledge_reply = fail_acknowledge
        self.instances.append(instance)
        return instance


class CentralFederationWorkerTests(unittest.TestCase):
    def setUp(self):
        self.company_id = str(uuid.uuid4())
        self.message_id = str(uuid.uuid4())
        self.peer = {
            self.company_id: {
                "base_url": "https://peer.example",
                "allowed_hosts": ["peer.example"],
                "concierge_id": "bizconcierge-" + self.company_id,
                "secret_name": "GREENCO_FEDERATION_TOKEN_" + self.company_id.replace("-", "").upper(),
            }
        }
        self.payload = {
            "message_id": self.message_id,
            "message_type": "capability_query",
            "reference_id": "project-1",
            "summary": "Request available capacity",
            "requested_action": "Return a capability summary",
        }
        self.item = {
            "queue_id": 7, "company_id": self.company_id,
            "message_id": self.message_id, "payload": self.payload,
            "attempts": 1, "max_attempts": 8,
        }

    def test_federation_worker_retries_after_transient_database_failure(self):
        with (
            patch.dict("os.environ", {worker.WORKER_ENABLED_ENV: "true"}),
            patch.object(worker, "initialize", side_effect=[RuntimeError("temporary"), None]) as initialize,
            patch.object(worker, "run_once", return_value={}) as run_once,
            patch.object(worker.time, "sleep", side_effect=[None, KeyboardInterrupt]),
        ):
            with self.assertRaises(KeyboardInterrupt):
                worker.run_forever(interval_seconds=5)
        self.assertEqual(initialize.call_count, 2)
        self.assertEqual(run_once.call_count, 1)

    def test_validate_delivery_normalizes_and_rejects_unknown_fields(self):
        clean = worker.validate_delivery(self.company_id, self.payload)
        self.assertEqual(clean["message_id"], self.message_id)
        with self.assertRaises(worker.FederationWorkerError):
            worker.validate_delivery(self.company_id, dict(self.payload, machine_command="start"))

    def test_federation_handoff_contract_produces_worker_compatible_message(self):
        handoff = worker.business_concierge_federation.build_handoff(
            company_id=self.company_id,
            concierge_id="bizconcierge-" + self.company_id,
            handoff_type="production_opportunity",
            reference_id="opportunity-1",
            payload_summary="Review a customer production opportunity.",
            requested_action="Return a capability and quote proposal."
        )
        payload = worker.business_concierge_federation.to_transport_message(handoff)
        normalized = worker.validate_delivery(self.company_id, payload)
        self.assertEqual(normalized["message_type"], "production_opportunity")
        self.assertEqual(normalized["message_id"], handoff["message_id"])

    def test_enqueue_is_idempotent_by_company_and_message(self):
        store = FakeStore()
        first = worker.enqueue_delivery(self.company_id, self.payload, store=store)
        second = worker.enqueue_delivery(self.company_id, self.payload, store=store)
        self.assertEqual(first, second)
        self.assertEqual(first["status"], "queued")

    def test_peer_registration_normalizes_exact_allowlisted_host(self):
        peer = worker.validate_peer_registration(
            self.company_id, "https://PEER.EXAMPLE/", ["peer.example."]
        )
        self.assertEqual(peer["base_url"], "https://peer.example")
        self.assertEqual(peer["allowed_hosts"], ["peer.example"])
        self.assertEqual(peer["concierge_id"], "bizconcierge-" + self.company_id)
        self.assertTrue(peer["secret_name"].startswith("GREENCO_FEDERATION_TOKEN_"))

    def test_peer_registration_rejects_unapproved_or_internal_hosts(self):
        with self.assertRaises(worker.FederationWorkerError):
            worker.validate_peer_registration(self.company_id, "https://peer.example",
                                               ["other.example"])
        with self.assertRaises(worker.FederationWorkerError):
            worker.validate_peer_registration(self.company_id, "https://127.0.0.1",
                                               ["127.0.0.1"])
        with self.assertRaises(worker.FederationWorkerError):
            worker.validate_peer_registration(self.company_id, "https://localhost",
                                               ["localhost"])

    def test_peer_registration_requires_preconfigured_secret_before_database_write(self):
        class MissingSecretProvider(worker.SecretProvider):
            def get_secret(self, name):
                raise worker.FederationWorkerError("missing")
        with self.assertRaises(worker.FederationWorkerError):
            worker.register_peer(
                self.company_id, "https://peer.example", ["peer.example"],
                "owner@greenco.example", secret_provider=MissingSecretProvider()
            )

    def test_queue_admin_helpers_validate_filters_and_retry_ids(self):
        store = FakeStore()
        rows = worker.list_deliveries("dead_letter", 25, store=store)
        self.assertEqual(rows, [{"status": "dead_letter", "limit": 25}])
        with self.assertRaises(worker.FederationWorkerError):
            worker.list_deliveries("unknown", 25, store=store)
        retried = worker.retry_dead_letter(self.company_id, self.message_id, store=store)
        self.assertEqual(retried["status"], "queued")
        with self.assertRaises(worker.FederationWorkerError):
            worker.retry_dead_letter("bad-company", self.message_id, store=store)

    def test_secret_provider_only_resolves_namespaced_environment_secrets(self):
        provider = worker.EnvironmentSecretProvider()
        with self.assertRaises(worker.FederationWorkerError):
            provider.get_secret("DATABASE_URL")

    def test_delivery_marks_queue_item_delivered(self):
        store = FakeStore([self.item.copy()])
        factory = ConnectorFactory()
        result = worker.deliver_one(store=store, peer_provider=FakePeerProvider(self.peer),
                                    secret_provider=FakeSecretProvider(), connector_factory=factory)
        self.assertEqual(result["status"], "delivered")
        self.assertEqual(store.delivered, [7])
        self.assertEqual(factory.instances[0].sent[0][0], self.company_id)

    def test_delivery_failure_schedules_bounded_retry(self):
        store = FakeStore([self.item.copy()])
        factory = ConnectorFactory(fail_send=True)
        result = worker.deliver_one(store=store, peer_provider=FakePeerProvider(self.peer),
                                    secret_provider=FakeSecretProvider(), connector_factory=factory)
        self.assertEqual(result["status"], "queued")
        self.assertEqual(store.retries[0][3], 5)
        self.assertEqual(store.retries[0][4], "connector_error")

    def test_delivery_failure_dead_letters_at_attempt_limit(self):
        item = dict(self.item, attempts=8, max_attempts=8)
        store = FakeStore([item])
        factory = ConnectorFactory(fail_send=True)
        result = worker.deliver_one(store=store, peer_provider=FakePeerProvider(self.peer),
                                    secret_provider=FakeSecretProvider(), connector_factory=factory)
        self.assertEqual(result["status"], "dead_letter")

    def test_missing_peer_configuration_does_not_drop_message(self):
        store = FakeStore([self.item.copy()])
        result = worker.deliver_one(store=store, peer_provider=FakePeerProvider({}),
                                    secret_provider=FakeSecretProvider(), connector_factory=ConnectorFactory())
        self.assertEqual(result["status"], "queued")
        self.assertEqual(store.retries[0][4], "worker_error")

    def test_poll_persists_allowlisted_reply_before_acknowledging(self):
        reply_id = str(uuid.uuid4())
        reply = {
            "message_id": reply_id, "message_type": "capability_response",
            "reference_id": "project-1", "summary": "Capacity available",
            "requested_action": "Review the attached proposal",
            "machine_command": "start",
        }
        factory = ConnectorFactory(replies=[reply])
        store = FakeStore()
        stats = worker.poll_peer_replies(store=store, peer_provider=FakePeerProvider(self.peer),
                                         secret_provider=FakeSecretProvider(), connector_factory=factory)
        self.assertEqual(stats["received"], 1)
        self.assertEqual(stats["acknowledged"], 1)
        self.assertNotIn("machine_command", store.replies[(self.company_id, reply_id)])
        self.assertEqual(store.acks, [(self.company_id, reply_id)])

    def test_invalid_peer_reply_is_not_acknowledged(self):
        reply = {"message_id": "not-a-uuid", "message_type": "capability_response"}
        factory = ConnectorFactory(replies=[reply])
        store = FakeStore()
        stats = worker.poll_peer_replies(store=store, peer_provider=FakePeerProvider(self.peer),
                                         secret_provider=FakeSecretProvider(), connector_factory=factory)
        self.assertEqual(stats["errors"], 1)
        self.assertEqual(store.acks, [])

    def test_poll_defaults_to_database_peer_registry(self):
        store = FakeStore()
        with patch.object(worker.DatabasePeerConfigProvider, "list_peers", return_value={}):
            stats = worker.poll_peer_replies(store=store)
        self.assertEqual(stats, {"peers": 0, "received": 0, "acknowledged": 0, "errors": 0})

    def test_worker_is_disabled_by_default(self):
        self.assertFalse(worker.capability_report()["worker_default_enabled"])


    def test_clone_federation_delivery_and_reply_polling_are_disabled_by_default(self):
        with patch.dict("os.environ", {
            "RENDER_SERVICE_ID": worker.database.CLONE_SERVICE_ID,
        }, clear=True):
            store = Mock()
            peer_provider = Mock()
            result = worker.deliver_one(store=store, peer_provider=peer_provider)
            self.assertEqual(result["status"], "clone_federation_egress_disabled")
            store.claim_next.assert_not_called()
            peer_provider.list_peers.assert_not_called()

            poll = worker.poll_peer_replies(store=store, peer_provider=peer_provider)
            self.assertEqual(poll["status"], "clone_federation_egress_disabled")
            peer_provider.list_peers.assert_not_called()

    def test_clone_federation_requires_both_owner_approval_and_explicit_egress_switch(self):
        with patch.dict("os.environ", {
            "RENDER_SERVICE_ID": worker.database.CLONE_SERVICE_ID,
            "GREENCO_CLONE_INTERNAL_TEST_OWNER_APPROVED": "true",
            "GREENCO_CLONE_FEDERATION_EGRESS_ENABLED": "true",
        }, clear=True):
            self.assertTrue(worker.clone_federation_egress_enabled())


if __name__ == "__main__":
    unittest.main()
