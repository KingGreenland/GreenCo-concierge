"""Version 1 of the GreenCo Work Order Manager (stdlib-only, SQLite)."""
from __future__ import annotations
from datetime import datetime, timezone
import json
import sqlite3
import uuid

VALID_PRIORITIES = {"low", "normal", "high", "urgent"}
VALID_STATUSES = {"new", "accepted", "in_progress", "blocked", "completed", "cancelled"}
TRANSITIONS = {
    "new": {"accepted", "in_progress", "cancelled"},
    "accepted": {"in_progress", "cancelled"},
    "in_progress": {"blocked", "completed", "cancelled"},
    "blocked": {"in_progress", "cancelled"},
    "completed": set(), "cancelled": set(),
}

class WorkOrderError(ValueError):
    pass

def _now():
    return datetime.now(timezone.utc).isoformat()

def _required(value, field, limit):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise WorkOrderError(f"{field} must contain 1 to {limit} characters.")
    return value.strip()

class WorkOrderManager:
    schema_version = 1

    def __init__(self, database_path=":memory:"):
        self.connection = sqlite3.connect(database_path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self._initialize()

    def close(self):
        self.connection.close()

    def _initialize(self):
        with self.connection:
            self.connection.executescript("""
                CREATE TABLE IF NOT EXISTS schema_meta (
                    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
                    version INTEGER NOT NULL
                );
                INSERT OR IGNORE INTO schema_meta(singleton, version) VALUES (1, 1);
                CREATE TABLE IF NOT EXISTS work_orders (
                    id TEXT PRIMARY KEY, title TEXT NOT NULL, description TEXT NOT NULL,
                    priority TEXT NOT NULL CHECK(priority IN ('low','normal','high','urgent')),
                    status TEXT NOT NULL CHECK(status IN ('new','accepted','in_progress','blocked','completed','cancelled')),
                    assignee TEXT, request_key TEXT UNIQUE, version INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL, updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS work_order_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id TEXT NOT NULL REFERENCES work_orders(id),
                    actor TEXT NOT NULL, action TEXT NOT NULL, from_status TEXT, to_status TEXT,
                    details_json TEXT NOT NULL, created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_work_orders_status ON work_orders(status);
                CREATE INDEX IF NOT EXISTS idx_work_order_events_order ON work_order_events(order_id, id);
            """)

    def _event(self, order_id, actor, action, from_status=None, to_status=None, details=None):
        self.connection.execute(
            """INSERT INTO work_order_events
               (order_id, actor, action, from_status, to_status, details_json, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (order_id, actor, action, from_status, to_status,
             json.dumps(details or {}, sort_keys=True), _now()),
        )

    def create(self, title, description, *, priority="normal", actor="system", request_key=None):
        title = _required(title, "title", 160)
        description = _required(description, "description", 4000)
        actor = _required(actor, "actor", 80)
        if not isinstance(priority, str) or priority not in VALID_PRIORITIES:
            raise WorkOrderError("Unsupported priority.")
        if request_key is not None:
            request_key = _required(request_key, "request_key", 120)
            existing = self.connection.execute("SELECT * FROM work_orders WHERE request_key=?", (request_key,)).fetchone()
            if existing:
                return dict(existing)
        now, order_id = _now(), str(uuid.uuid4())
        with self.connection:
            self.connection.execute(
                """INSERT INTO work_orders
                   (id,title,description,priority,status,request_key,created_at,updated_at)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (order_id,title,description,priority,"new",request_key,now,now),
            )
            self._event(order_id, actor, "created", to_status="new", details={"priority": priority})
        return self.get(order_id)

    def get(self, order_id):
        row = self.connection.execute("SELECT * FROM work_orders WHERE id=?", (order_id,)).fetchone()
        if row is None:
            raise WorkOrderError("Work order not found.")
        return dict(row)

    def assign(self, order_id, assignee, *, actor="system"):
        assignee, actor = _required(assignee, "assignee", 120), _required(actor, "actor", 80)
        current = self.get(order_id)
        with self.connection:
            self.connection.execute("UPDATE work_orders SET assignee=?, version=version+1, updated_at=? WHERE id=?",
                                    (assignee, _now(), order_id))
            self._event(order_id, actor, "assigned", current["status"], current["status"], {"assignee": assignee})
        return self.get(order_id)

    def transition(self, order_id, new_status, *, actor="system", note=""):
        actor = _required(actor, "actor", 80)
        current = self.get(order_id)
        if not isinstance(new_status, str) or new_status not in TRANSITIONS.get(current["status"], set()):
            raise WorkOrderError(f"Invalid status transition: {current['status']} -> {new_status}.")
        if not isinstance(note, str) or len(note) > 1000:
            raise WorkOrderError("note must be text of at most 1000 characters.")
        with self.connection:
            self.connection.execute("UPDATE work_orders SET status=?, version=version+1, updated_at=? WHERE id=?",
                                    (new_status, _now(), order_id))
            self._event(order_id, actor, "status_changed", current["status"], new_status, {"note": note})
        return self.get(order_id)

    def list_orders(self, *, status=None, assignee=None):
        query, params, clauses = "SELECT * FROM work_orders", [], []
        if status is not None:
            if not isinstance(status, str) or status not in VALID_STATUSES:
                raise WorkOrderError("Unsupported status filter.")
            clauses.append("status=?"); params.append(status)
        if assignee is not None:
            clauses.append("assignee=?"); params.append(_required(assignee, "assignee", 120))
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY created_at, id"
        return [dict(row) for row in self.connection.execute(query, params).fetchall()]

    def history(self, order_id):
        self.get(order_id)
        rows = self.connection.execute(
            "SELECT * FROM work_order_events WHERE order_id=? ORDER BY id", (order_id,)
        ).fetchall()
        return [dict(row) for row in rows]
