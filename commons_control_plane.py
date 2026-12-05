"""GreenCo Digital Commons control-plane MVP.

Provider-neutral registry and migration planner. This service deliberately does
not provision infrastructure, route public traffic, copy persistent data, or
execute migrations. Those actions remain disabled until provider adapters,
per-node identity, durable replication, and approval gates are implemented.
"""
import json
import os
import re
import secrets
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

MAX_BODY = 16_384
NODE_ID_RE = re.compile(r"^[a-f0-9-]{36}$")
WORKLOAD_ID_RE = re.compile(r"^[a-f0-9-]{36}$")


def valid_label(value, maximum=80):
    return isinstance(value, str) and 1 <= len(value.strip()) <= maximum and value == value.strip()


def build_migration_plan(workload, target_node):
    """Build a non-executing plan only after target eligibility is established."""
    if not workload or not target_node:
        raise ValueError("Workload and target node are required")
    if target_node.get("status") != "healthy":
        raise ValueError("Target node is not healthy")
    if target_node.get("id") == workload.get("active_node_id"):
        raise ValueError("Workload is already assigned to the target node")
    return {
        "plan_id": str(uuid.uuid4()),
        "workload_id": workload["id"],
        "source_node_id": workload.get("active_node_id"),
        "target_node_id": target_node["id"],
        "execution_authorized": False,
        "status": "plan_only",
        "steps": [
            "Verify target runtime and image digest",
            "Verify persistent data replication and recovery point",
            "Start an isolated target instance without receiving production traffic",
            "Run application and dependency health checks",
            "Verify session, queue, and storage continuity",
            "Request owner approval for traffic cutover",
            "Shift traffic using an independently hosted traffic manager",
            "Observe stability before releasing the source instance",
        ],
        "blocking_requirements": [
            "No provider adapter or infrastructure executor is enabled",
            "No independently verified traffic manager is configured",
            "Data replication and rollback readiness must be proven",
            "Per-node identity and signed heartbeats are required before production",
        ],
    }


def get_database():
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        raise RuntimeError("DATABASE_URL is not configured")
    import psycopg
    from psycopg.rows import dict_row
    return psycopg.connect(url, row_factory=dict_row)


def initialize_database():
    with get_database() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS commons_nodes (
                id UUID PRIMARY KEY,
                name TEXT NOT NULL,
                provider TEXT NOT NULL,
                region TEXT NOT NULL,
                endpoint TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'registered',
                capabilities JSONB NOT NULL DEFAULT '{}'::jsonb,
                last_heartbeat TIMESTAMPTZ,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS commons_workloads (
                id UUID PRIMARY KEY,
                name TEXT NOT NULL,
                image_digest TEXT NOT NULL,
                active_node_id UUID REFERENCES commons_nodes(id),
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)


def authorized(handler):
    expected = os.environ.get("COMMONS_API_TOKEN", "")
    supplied = handler.headers.get("Authorization", "")
    return bool(expected) and supplied.startswith("Bearer ") and secrets.compare_digest(
        supplied[7:], expected
    )


class Handler(BaseHTTPRequestHandler):
    server_version = "GreenCoCommons/0.1"

    def send_json(self, status, payload):
        body = json.dumps(payload, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 2 or length > MAX_BODY:
                return None
            value = json.loads(self.rfile.read(length))
            return value if isinstance(value, dict) else None
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
            return None

    def require_auth(self):
        if not authorized(self):
            self.send_json(401, {"error": "Administrator or node authentication required"})
            return False
        return True

    def do_GET(self):
        path = urlparse(self.path).path.rstrip("/") or "/"
        if path == "/health":
            try:
                with get_database() as conn:
                    conn.execute("SELECT 1")
                self.send_json(200, {"status": "ok", "database": "connected", "version": "0.1.0"})
            except Exception:
                self.send_json(503, {"status": "degraded", "database": "unavailable"})
            return
        if path == "/api/v1/status":
            self.send_json(200, {
                "service": "GreenCo Digital Commons Control Plane",
                "version": "0.1.0",
                "mode": "registry_and_migration_planning",
                "migration_execution": False,
                "provider_provisioning": False,
                "traffic_cutover": False,
            })
            return
        if path not in ("/api/v1/nodes", "/api/v1/workloads"):
            self.send_json(404, {"error": "Not found"})
            return
        if not self.require_auth():
            return
        try:
            with get_database() as conn:
                if path.endswith("/nodes"):
                    rows = conn.execute(
                        "SELECT id, name, provider, region, endpoint, status, capabilities, last_heartbeat, created_at FROM commons_nodes ORDER BY created_at"
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT id, name, image_digest, active_node_id, created_at FROM commons_workloads ORDER BY created_at"
                    ).fetchall()
            self.send_json(200, {"items": rows})
        except Exception:
            self.send_json(503, {"error": "Registry temporarily unavailable"})

    def do_POST(self):
        path = urlparse(self.path).path.rstrip("/")
        if not self.require_auth():
            return
        body = self.read_json()
        if body is None:
            self.send_json(400, {"error": "Expected a valid JSON object under 16 KB"})
            return
        try:
            if path == "/api/v1/nodes/register":
                fields = ("name", "provider", "region", "endpoint")
                if not all(valid_label(body.get(k), 160 if k == "endpoint" else 80) for k in fields):
                    self.send_json(400, {"error": "Invalid node registration fields"})
                    return
                if not body["endpoint"].startswith("https://"):
                    self.send_json(400, {"error": "Node endpoint must use HTTPS"})
                    return
                node_id = str(uuid.uuid4())
                capabilities = body.get("capabilities", {})
                if not isinstance(capabilities, dict):
                    self.send_json(400, {"error": "capabilities must be an object"})
                    return
                with get_database() as conn:
                    conn.execute(
                        "INSERT INTO commons_nodes (id,name,provider,region,endpoint,capabilities) VALUES (%s,%s,%s,%s,%s,%s::jsonb)",
                        (node_id, body["name"], body["provider"], body["region"], body["endpoint"], json.dumps(capabilities)),
                    )
                self.send_json(201, {"id": node_id, "status": "registered"})
                return

            if path == "/api/v1/workloads/register":
                if not valid_label(body.get("name")) or not valid_label(body.get("image_digest"), 256):
                    self.send_json(400, {"error": "name and immutable image_digest are required"})
                    return
                if not body["image_digest"].startswith("sha256:"):
                    self.send_json(400, {"error": "image_digest must be immutable sha256 digest"})
                    return
                workload_id = str(uuid.uuid4())
                with get_database() as conn:
                    conn.execute(
                        "INSERT INTO commons_workloads (id,name,image_digest) VALUES (%s,%s,%s)",
                        (workload_id, body["name"], body["image_digest"]),
                    )
                self.send_json(201, {"id": workload_id, "status": "registered"})
                return

            if path.startswith("/api/v1/nodes/") and path.endswith("/heartbeat"):
                node_id = path.split("/")[-2]
                if not NODE_ID_RE.fullmatch(node_id):
                    self.send_json(400, {"error": "Invalid node ID"})
                    return
                with get_database() as conn:
                    row = conn.execute(
                        "UPDATE commons_nodes SET status='healthy', last_heartbeat=NOW() WHERE id=%s RETURNING id",
                        (node_id,),
                    ).fetchone()
                if not row:
                    self.send_json(404, {"error": "Node not found"})
                else:
                    self.send_json(200, {"id": node_id, "status": "healthy"})
                return

            if path == "/api/v1/migrations/plan":
                workload_id = body.get("workload_id", "")
                target_id = body.get("target_node_id", "")
                if not WORKLOAD_ID_RE.fullmatch(workload_id) or not NODE_ID_RE.fullmatch(target_id):
                    self.send_json(400, {"error": "Valid workload_id and target_node_id are required"})
                    return
                with get_database() as conn:
                    workload = conn.execute(
                        "SELECT id, name, image_digest, active_node_id FROM commons_workloads WHERE id=%s",
                        (workload_id,),
                    ).fetchone()
                    target = conn.execute(
                        "SELECT id, status FROM commons_nodes WHERE id=%s",
                        (target_id,),
                    ).fetchone()
                if not workload or not target:
                    self.send_json(404, {"error": "Workload or target node not found"})
                    return
                plan = build_migration_plan(workload, target)
                self.send_json(200, plan)
                return

            self.send_json(404, {"error": "Not found"})
        except ValueError as exc:
            self.send_json(409, {"error": str(exc)})
        except Exception:
            self.send_json(503, {"error": "Control-plane operation unavailable"})

    def log_message(self, fmt, *args):
        super().log_message(fmt, *args)


def main():
    port = int(os.environ.get("PORT", "8080"))
    initialize_database()
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    server.serve_forever()


if __name__ == "__main__":
    main()
