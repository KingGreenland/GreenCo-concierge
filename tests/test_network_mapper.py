import unittest
from unittest.mock import patch

import network_mapper


class NetworkMapperTests(unittest.TestCase):
    def test_missing_database_is_reported_without_claiming_live_connectivity(self):
        result = network_mapper.build_network_map(environ={})
        db = next(n for n in result["nodes"] if n["id"] == "primary_database")
        self.assertEqual(db["status"], "missing")
        self.assertTrue(all(e["status"] == "unverified" for e in result["edges"]))

    def test_primary_database_uses_read_only_probe(self):
        env = {"DATABASE_URL": "postgresql://user:secret@example.invalid:5432/greenco"}
        probe = unittest.mock.Mock(return_value="reachable")
        result = network_mapper.build_network_map(environ=env, postgres_probe=probe)
        probe.assert_called_once_with(env["DATABASE_URL"])
        self.assertEqual(next(n for n in result["nodes"] if n["id"] == "primary_database")["status"], "reachable")
        self.assertNotIn("secret", repr(result))
        self.assertNotIn("example.invalid", repr(result))

    def test_optional_endpoint_presence_does_not_claim_code_uses_it(self):
        env = {"REDIS_URL": "redis://user:secret@cache.invalid:6379/0"}
        result = network_mapper.build_network_map(environ=env, tcp_probe=lambda host, port: True)
        edge = next(e for e in result["edges"] if e["to"] == "optional_redis_url")
        self.assertIn("does not prove", edge["note"])
        self.assertNotIn("secret", repr(result))
        self.assertNotIn("cache.invalid", repr(result))

    def test_component_nodes_are_not_claimed_as_running_workers(self):
        result = network_mapper.build_network_map(environ={})
        component = next(n for n in result["nodes"] if n["id"] == "ai_registry")
        self.assertEqual(component["status"], "code_declared_not_independently_running")


if __name__ == "__main__":
    unittest.main()
