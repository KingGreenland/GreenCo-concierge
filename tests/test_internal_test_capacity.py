import unittest
from types import SimpleNamespace
from unittest.mock import Mock

import internal_test_capacity as capacity


class FakeResponse:
    def __init__(self, status=200):
        self.status = status
    def read(self, limit):
        return b'{"status":"ok"}'


class FakeConnection:
    def __init__(self, status=200):
        self.status = status
        self.requests = []
        self.closed = False
    def request(self, method, path, headers=None):
        self.requests.append((method, path, headers))
    def getresponse(self):
        return FakeResponse(self.status)
    def close(self):
        self.closed = True


class InternalTestCapacityTests(unittest.TestCase):
    def test_owner_and_clone_identity_required_before_loopback_requests(self):
        factory = Mock()
        result = capacity.run_local_capacity_smoke(
            owner_approved=False,
            service_id=capacity.CLONE_SERVICE_ID,
            connection_factory=factory,
        )
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["requests_sent"], 0)
        factory.assert_not_called()

    def test_wrong_service_id_cannot_be_overridden_by_clone_name(self):
        factory = Mock()
        result = capacity.run_local_capacity_smoke(
            owner_approved=True, service_id="production-service",
            service_name="greenco-concierge-evolution-test",
            connection_factory=factory,
        )
        self.assertEqual(result["status"], "blocked")
        factory.assert_not_called()

    def test_smoke_is_bounded_to_five_loopback_health_gets(self):
        connections = []
        def factory(host, port, timeout):
            connection = FakeConnection()
            connections.append((host, port, timeout, connection))
            return connection
        ticks = iter([0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
        clock = lambda: next(ticks, 1.0)
        usage = Mock(side_effect=[
            SimpleNamespace(ru_utime=1.0, ru_stime=1.0, ru_maxrss=100),
            SimpleNamespace(ru_utime=1.1, ru_stime=1.1, ru_maxrss=101),
        ])
        result = capacity.run_local_capacity_smoke(
            owner_approved=True, service_id=capacity.CLONE_SERVICE_ID,
            port=10000, connection_factory=factory, clock=clock,
            usage_provider=usage,
        )
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["requests_sent"], 5)
        self.assertEqual(result["path"], "/health")
        self.assertTrue(all(item[0] == "127.0.0.1" for item in connections))
        self.assertTrue(all(item[2] == 1.5 for item in connections))
        self.assertTrue(all(item[3].requests[0][0:2] == ("GET", "/health") for item in connections))
        self.assertTrue(all(item[3].closed for item in connections))
        self.assertFalse(result["external_network"])
        self.assertFalse(result["payload_sent"])

    def test_smoke_stops_immediately_on_non_200(self):
        connections = []
        def factory(host, port, timeout):
            connection = FakeConnection(status=503)
            connections.append(connection)
            return connection
        result = capacity.run_local_capacity_smoke(
            owner_approved=True, service_id=capacity.CLONE_SERVICE_ID,
            port=10000, connection_factory=factory,
        )
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["requests_sent"], 1)
        self.assertEqual(len(connections), 1)


if __name__ == "__main__":
    unittest.main()
