"""Read-only GreenCo service/database topology mapper.

Run: python network_mapper.py [--json]
The mapper never prints connection strings, passwords, hostnames, or query results.
PostgreSQL endpoints receive a read-only SELECT 1 probe; Redis endpoints receive
a bounded TCP reachability probe. Only the current process environment is visible.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import socket
from urllib.parse import urlparse

# These are code-declared application components, not separate worker processes.
# Their database relationship is a shared-helper candidate, not runtime proof.
COMPONENTS = {
    "knowledge_matrix": ["greenco_knowledge_matrix"],
    "ai_registry": ["greenco_ai_registry"],
    "librarian": ["librarian_orchestrator"],
    "coordination": ["concierge_coordination_ai", "coordinator_governance"],
    "program_creation": ["program_creation_ai"],
}
PRIMARY_DATABASE_ENV = "DATABASE_URL"
REDIS_ENV_TYPES = {"REDIS_URL": "redis", "KEY_VALUE_URL": "key_value"}


def _safe_endpoint(value: str):
    try:
        parsed = urlparse(value)
        if parsed.scheme not in {"postgres", "postgresql", "redis", "rediss"}:
            return None
        if not parsed.hostname:
            return None
        return parsed
    except (TypeError, ValueError):
        return None


def _tcp_probe(host: str, port: int, timeout: float = 2.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _postgres_probe(value: str) -> str:
    try:
        import psycopg
    except ImportError:
        return "configured_probe_unavailable"
    try:
        with psycopg.connect(value, connect_timeout=3) as conn:
            conn.execute("SET TRANSACTION READ ONLY")
            conn.execute("SELECT 1").fetchone()
        return "reachable"
    except Exception:
        return "unreachable"


def _endpoint_status(value, parsed, tcp_probe, postgres_probe):
    if parsed.scheme in {"postgres", "postgresql"}:
        return postgres_probe(value), "postgresql"
    port = parsed.port or 6379
    reachable = tcp_probe(parsed.hostname, port)
    return ("tcp_reachable" if reachable else "tcp_unreachable"), "redis"


def _database_environment_names(env):
    # Discover custom Matrix/database URL names without revealing their values.
    names = {
        name for name, value in env.items()
        if value and (
            name == PRIMARY_DATABASE_ENV
            or name.endswith("_DATABASE_URL")
            or name.endswith("_DB_URL")
        )
    }
    names.update(name for name in REDIS_ENV_TYPES if env.get(name))
    return sorted(names)


def build_network_map(environ=None, tcp_probe=None, postgres_probe=None):
    env = os.environ if environ is None else environ
    tcp_probe = _tcp_probe if tcp_probe is None else tcp_probe
    postgres_probe = _postgres_probe if postgres_probe is None else postgres_probe

    nodes = [{
        "id": "greenco_concierge",
        "type": "application",
        "status": "observed_by_local_process",
    }]
    edges = []
    endpoint_nodes = {}

    for env_name in _database_environment_names(env):
        value = env.get(env_name, "").strip()
        parsed = _safe_endpoint(value) if value else None
        if not parsed:
            continue
        status, endpoint_type = _endpoint_status(value, parsed, tcp_probe, postgres_probe)
        is_primary = env_name == PRIMARY_DATABASE_ENV
        node_id = "primary_database" if is_primary else "configured_endpoint_" + re.sub(
            r"[^a-z0-9_]+", "_", env_name.lower()
        )
        endpoint_nodes[env_name] = node_id
        nodes.append({
            "id": node_id,
            "type": endpoint_type,
            "environment_key": env_name,
            "configured": True,
            "status": status,
            "credential_values_exposed": False,
        })
        edges.append({
            "from": "greenco_concierge",
            "to": node_id,
            "relationship": "configured_environment_endpoint",
            "status": status,
            "note": "Configuration and reachability do not prove application code consumes this endpoint.",
        })

    if PRIMARY_DATABASE_ENV not in endpoint_nodes:
        nodes.append({
            "id": "primary_database",
            "type": "postgresql",
            "configured": False,
            "status": "missing",
            "credential_values_exposed": False,
        })

    primary_status = next(
        node["status"] for node in nodes if node["id"] == "primary_database"
    )
    for component, modules in COMPONENTS.items():
        nodes.append({
            "id": component,
            "type": "application_component",
            "modules": modules,
            "status": "code_declared_not_independently_running",
        })
        edges.append({
            "from": component,
            "to": "primary_database",
            "relationship": "shared_database_py_candidate_via_DATABASE_URL",
            "status": primary_status if primary_status != "missing" else "unverified",
            "note": "Code-level dependency candidate; this probe does not verify component queries or Matrix records.",
        })

    return {
        "schema_version": "1.1",
        "mapper": "greenco-network-mapper/0.2.0",
        "mode": "read_only",
        "nodes": nodes,
        "edges": edges,
        "limitations": [
            "Code-declared components are not proof of separate running AI processes.",
            "A reachable database does not prove that expected Matrix tables, records, or Librarian synchronization exist.",
            "Environment endpoint presence does not prove application code consumes that endpoint.",
            "The mapper can only see the environment of the process in which it runs; it does not discover other Render services automatically.",
            "PostgreSQL SELECT 1 verifies a basic read-only connection only, not application-level permissions or data integrity.",
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Map GreenCo service and database links safely.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    args = parser.parse_args(argv)
    result = build_network_map()
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    print("GreenCo Network Mapper — read-only")
    for node in result["nodes"]:
        print(f'{node["id"]}: {node.get("status", "unknown")}')
    print(f'Nodes: {len(result["nodes"])} | Edges: {len(result["edges"])}')
    print("Credential values and endpoint hostnames are not displayed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
