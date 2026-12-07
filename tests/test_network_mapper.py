import unittest
from unittest.mock import Mock

import network_mapper


class NetworkMapperTests(unittest.TestCase):
    def test_missing_database_is_reported_without_claiming_live_connectivity(self):
        result = network_mapper.build_network_map(environ={})
        db = next(n for n in result["nodes"] if n["id"] == "primary_database")
        self.assertEqual(db["status"], "missing")
        self.assertTrue(all(e["status"] == "unverified" for e in result["edges"] if e["to"] == "primary_database"))

    def test_primary_database_uses_read_only_probe_and_reports_reachability(self):
        env = {"DATABASE_URL": "postgresql://user:secret@example.invalid:5432/greenco"}
        probe = Mock(return_value="reachable")
        result = network_mapper.build_network_map(environ=env, postgres_probe=probe)
        probe.assert_called_once_with(env["DATABASE_URL"])
        db = next(n for n in result["nodes"] if n["id"] == "primary_database")
        self.assertEqual(db["status"], "reachable")
        self.assertNotIn("secret", repr(result))
        self.assertNotIn("example.invalid", repr(result))

    def test_failed_primary_probe_is_not_mislabeled_as_configured_connection(self):
        env = {"DATABASE_URL": "postgresql://user:secret@example.invalid/greenco"}
        result = network_mapper.build_network_map(environ=env, postgres_probe=lambda _: "unreachable")
        db = next(n for n in result["nodes"] if n["id"] == "primary_database")
        edge = next(e for e in result["edges"] if e["to"] == "primary_database" and e["from"] == "knowledge_matrix")
        self.assertEqual(db["status"], "unreachable")
        self.assertEqual(edge["status"], "unreachable")

    def test_discovers_custom_matrix_database_url_without_exposing_value(self):
        env = {"GREENCO_MATRIX_DATABASE_URL": "postgresql://user:secret@matrix.invalid/greenco"}
        result = network_mapper.build_network_map(environ=env, postgres_probe=lambda _: "reachable")
        node = next(n for n in result["nodes"] if n.get("environment_key") == "GREENCO_MATRIX_DATABASE_URL")
        self.assertEqual(node["status"], "reachable")
        self.assertNotIn("secret", repr(result))
        self.assertNotIn("matrix.invalid", repr(result))

    def test_redis_endpoint_is_tcp_probed_but_not_claimed_as_used(self):
        env = {"REDIS_URL": "redis://user:secret@cache.invalid:6379/0"}
        result = network_mapper.build_network_map(environ=env, tcp_probe=lambda host, port: True)
        edge = next(e for e in result["edges"] if e["to"] == "configured_endpoint_redis_url")
        self.assertEqual(edge["status"], "tcp_reachable")
        self.assertIn("do not prove", edge["note"])
        self.assertNotIn("secret", repr(result))
        self.assertNotIn("cache.invalid", repr(result))

    def test_component_nodes_are_not_claimed_as_running_workers(self):
        result = network_mapper.build_network_map(environ={})
        component = next(n for n in result["nodes"] if n["id"] == "ai_registry")
        self.assertEqual(component["status"], "code_declared_not_independently_running")


if __name__ == "__main__":
    unittest.main()
