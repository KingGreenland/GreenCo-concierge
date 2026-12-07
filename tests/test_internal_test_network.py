import socket
import unittest
from unittest.mock import Mock

import internal_test_network as network


class InternalTestNetworkTests(unittest.TestCase):
    def test_owner_and_environment_gates_block_before_dns(self):
        resolver = Mock()
        result = network.probe_explicit_target(
            "matrix.internal", 5432, resolver=resolver,
            allowed_targets={"matrix.internal"}, allowed_ports={5432},
        )
        self.assertEqual(result["status"], "blocked")
        resolver.assert_not_called()

    def test_exact_host_and_port_allowlists_are_required(self):
        resolver = Mock()
        base = {"owner_approved": True, "environment_verified": True,
                "resolver": resolver, "allowed_targets": {"matrix.internal"},
                "allowed_ports": {5432}}
        wrong_host = network.probe_explicit_target("other.internal", 5432, **base)
        wrong_port = network.probe_explicit_target("matrix.internal", 5433, **base)
        self.assertEqual(wrong_host["reason"], "host_not_allowlisted")
        self.assertEqual(wrong_port["reason"], "port_not_allowlisted")
        resolver.assert_not_called()

    def test_public_ip_is_blocked_without_connection(self):
        resolver = Mock(return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", 5432))])
        connector = Mock()
        result = network.probe_explicit_target(
            "matrix.internal", 5432, owner_approved=True, environment_verified=True,
            allowed_targets={"matrix.internal"}, allowed_ports={5432},
            resolver=resolver, connector=connector,
        )
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["reason"], "target_did_not_resolve_to_private_address")
        connector.assert_not_called()

    def test_private_target_performs_exactly_one_bounded_tcp_connect(self):
        resolver = Mock(return_value=[
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.8", 5432)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.9", 5432)),
        ])
        connection = Mock()
        connector = Mock(return_value=connection)
        result = network.probe_explicit_target(
            "matrix.internal", 5432, owner_approved=True, environment_verified=True,
            allowed_targets={"matrix.internal"}, allowed_ports={5432},
            timeout=1.5, resolver=resolver, connector=connector,
        )
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["connections_attempted"], 1)
        self.assertFalse(result["payload_sent"])
        connector.assert_called_once_with(("10.0.0.8", 5432), timeout=1.5)
        connection.close.assert_called_once()

    def test_timeout_cannot_exceed_two_seconds(self):
        resolver = Mock()
        result = network.probe_explicit_target(
            "matrix.internal", 5432, owner_approved=True, environment_verified=True,
            allowed_targets={"matrix.internal"}, allowed_ports={5432},
            timeout=30, resolver=resolver,
        )
        self.assertEqual(result["reason"], "timeout_out_of_bounds")
        resolver.assert_not_called()


if __name__ == "__main__":
    unittest.main()
