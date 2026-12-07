"""Read-only GreenCo service/database topology mapper.

Run: python network_mapper.py [--json]
The mapper never prints connection strings, passwords, hostnames, or query results.
It tests only explicitly configured endpoints and performs SELECT 1 for PostgreSQL.
"""
from __future__ import annotations

import argparse
import json
import os
import socket
from urllib.parse import urlparse

# These modules use database.py, whose active connection is DATABASE_URL.
COMPONENTS = {
    "knowledge_matrix": ["greenco_knowledge_matrix"],
    "ai_registry": ["greenco_ai_registry"],
    "librarian": ["librarian_orchestrator"],
    "coordination": ["concierge_coordination_ai", "coordinator_governance"],
    "program_creation": ["program_creation_ai"],
}
DATABASE_ENV = "DATABASE_URL"
OPTIONAL_ENDPOINTS = {
    "REDIS_URL": "redis",
    "KEY_VALUE_URL": "key_value",
    "MATRIX_DATABASE_URL": "postgresql_candidate",
}


def _safe_endpoint(value: str):
    try:
        parsed = urlparse(value)
        if parsed.scheme not in {"postgres", "postgresql", "redis", "rediss", "http", "https"}:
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
    configured = env.get(DATABASE_ENV, "").strip()
    parsed = _safe_endpoint(configured) if configured else None

    db_status = "missing"
    if parsed:
        if parsed.scheme in {"postgres", "postgresql"}:
            db_status = postgres_probe(configured)
        else:
            db_status = "unsupported_scheme"

    nodes.append({
        "id": "primary_database",
        "type": "postgresql",
        "configured": bool(parsed and parsed.scheme in {"postgres", "postgresql"}),
        "status": db_status,
        "credential_values_exposed": False,
    })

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
            "relationship": "uses_database_py_via_DATABASE_URL",
            "status": "configured" if parsed and parsed.scheme in {"postgres", "postgresql"} else "unverified",
        })

    for env_name, endpoint_type in OPTIONAL_ENDPOINTS.items():
        value = env.get(env_name, "").strip()
        endpoint = _safe_endpoint(value) if value else None
        if not endpoint:
            continue
        port = endpoint.port or (6379 if endpoint_type in {"redis", "key_value"} else 5432)
        reachable = tcp_probe(endpoint.hostname, port)
        node_id = "optional_" + env_name.lower()
        nodes.append({
            "id": node_id,
            "type": endpoint_type,
            "configured": True,
            "status": "tcp_reachable" if reachable else "tcp_unreachable",
            "credential_values_exposed": False,
        })
        edges.append({
            "from": "greenco_concierge",
            "to": node_id,
            "relationship": "environment_variable_present",
            "status": "tcp_reachable" if reachable else "tcp_unreachable",
            "note": "Presence does not prove application code consumes this endpoint.",
        })

    return {
        "schema_version": "1.0",
        "mapper": "greenco-network-mapper/0.1.0",
        "mode": "read_only",
        "nodes": nodes,
        "edges": edges,
        "limitations": [
            "Code-declared components are not proof of separate running AI processes.",
            "A reachable database does not prove that expected Matrix tables or records exist.",
            "Optional endpoints are discovered by environment-variable name; code usage must be verified separately.",
            "The mapper can only see the environment of the process in which it runs.",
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
    print(f'Edges: {len(result["edges"])}')
    print("Credentials and endpoint hostnames are not displayed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
