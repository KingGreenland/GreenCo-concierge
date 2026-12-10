"""Static, secret-safe inventory of outbound integration surfaces.

This module reads repository source text only. It never imports project modules,
opens sockets, connects to databases, resolves DNS, or reads secret values.
"""
from __future__ import annotations

import ast
from pathlib import Path
from urllib.parse import urlsplit

EXCLUDED = {"tests", "test", "browser_acceptance", "browser_tests", "__pycache__", ".git", ".venv", "venv", "site-packages"}
NETWORK_IMPORTS = {
    "urllib", "urllib.request", "requests", "httpx", "aiohttp", "socket",
    "smtplib", "ftplib", "boto3", "botocore", "psycopg", "redis", "google.auth.transport",
    "http.client", "urllib3", "websockets", "websocket", "grpc", "paramiko",
    "subprocess", "render", "openai", "stripe", "paypalrestsdk", "telnetlib",
}
SINK_NAMES = {
    "urlopen", "request", "get", "post", "put", "patch", "delete",
    "SMTP", "SMTP_SSL", "create_connection", "create_default_context",
    "send_message", "sendmail", "connect", "build_opener", "urlretrieve",
    "HTTPConnection", "HTTPSConnection", "run", "Popen", "call", "check_call",
    "check_output", "system", "popen", "open_connection", "create_subprocess_exec",
    "create_subprocess_shell", "PoolManager", "Session", "insecure_channel",
    "secure_channel",
}
SECRET_ENV_SUFFIXES = ("TOKEN", "SECRET", "PASSWORD", "API_KEY", "PRIVATE_KEY")
ENV_MARKERS = ("os.environ", "os.getenv")


def _dotted_name(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        parent = _dotted_name(node.value)
        return (parent + "." if parent else "") + node.attr
    return ""


def _safe_host(value):
    try:
        parsed = urlsplit(value)
        if parsed.scheme not in {"http", "https", "postgres", "postgresql"}:
            return None
        return parsed.hostname
    except (TypeError, ValueError):
        return None


def scan_source_text(source: str, path: str = "<memory>") -> dict:
    """Extract imports, network sinks, URL hosts and env-key names only."""
    try:
        tree = ast.parse(source, filename=path)
    except (SyntaxError, ValueError) as exc:
        return {"path": path, "status": "parse_error",
                "error_type": type(exc).__name__, "outbound_calls": [],
                "network_imports": [], "environment_keys": [], "url_hosts": []}

    imports, calls, env_keys, hosts = set(), [], set(), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name
                if root in NETWORK_IMPORTS or any(root.startswith(x + ".") for x in NETWORK_IMPORTS):
                    imports.add(root)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if module in NETWORK_IMPORTS or any(module.startswith(x + ".") for x in NETWORK_IMPORTS):
                imports.add(module)
        elif isinstance(node, ast.Call):
            name = _dotted_name(node.func)
            leaf = name.rsplit(".", 1)[-1]
            if leaf in SINK_NAMES and (
                name.startswith(("urllib.", "requests.", "httpx.", "aiohttp.",
                                 "socket.", "smtplib.", "ftplib.", "boto3.", "psycopg.", "redis.",
                                 "http.client.", "urllib3.", "websockets.", "websocket.",
                                 "grpc.", "paramiko.", "subprocess.", "render.", "openai.",
                                 "stripe.", "paypalrestsdk.", "telnetlib.", "asyncio."))
                or name in {"os.system", "os.popen"}
                or leaf in {"urlopen", "SMTP", "SMTP_SSL", "send_message", "sendmail"}
            ):
                calls.append({"line": getattr(node, "lineno", None), "call": name})
            if name in {"os.getenv", "os.environ.get"} and node.args:
                arg = node.args[0]
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    env_keys.add(arg.value)
            if name.startswith("os.environ.") and leaf in {"__getitem__", "get"} and node.args:
                arg = node.args[0]
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    env_keys.add(arg.value)
        elif isinstance(node, ast.Subscript) and _dotted_name(node.value) == "os.environ":
            key_node = node.slice
            if isinstance(key_node, ast.Constant) and isinstance(key_node.value, str):
                env_keys.add(key_node.value)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            host = _safe_host(node.value)
            if host:
                hosts.add(host.lower())

    return {
        "path": path,
        "status": "scanned",
        "outbound_calls": sorted(calls, key=lambda item: (item["line"] or 0, item["call"])),
        "network_imports": sorted(imports),
        "environment_keys": sorted(env_keys),
        "secret_like_environment_keys": sorted(
            key for key in env_keys if key.endswith(SECRET_ENV_SUFFIXES)
        ),
        "url_hosts": sorted(hosts),
    }


def scan_repository(root) -> dict:
    """Inventory Python source without executing it or exposing literal values."""
    base = Path(root).resolve()
    rows = []
    for candidate in sorted(base.rglob("*.py")):
        relative = candidate.relative_to(base)
        if any(part in EXCLUDED for part in relative.parts) or candidate.is_symlink():
            continue
        try:
            if candidate.stat().st_size > 1_000_000:
                rows.append({"path": relative.as_posix(), "status": "size_limit"})
                continue
            source = candidate.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            rows.append({"path": relative.as_posix(), "status": "read_error"})
            continue
        rows.append(scan_source_text(source, relative.as_posix()))

    outbound = [row for row in rows if row.get("outbound_calls") or row.get("network_imports")]
    return {
        "status": "completed" if all(row["status"] == "scanned" for row in rows) else "partial",
        "python_source_count": len(rows),
        "outbound_surface_count": len(outbound),
        "outbound_surfaces": outbound,
        "source_inventory": rows,
        "safety": {
            "network_accessed": False,
            "database_accessed": False,
            "source_executed": False,
            "secret_values_read": False,
            "secret_values_logged": False,
            "external_provider_called": False,
        },
        "limitations": [
            "Static analysis finds source-level integration surfaces, not runtime traffic.",
            "Dynamic URLs and integrations assembled outside scanned Python source may be missed.",
            "A configured environment key does not prove that the integration was used.",
        ],
    }
