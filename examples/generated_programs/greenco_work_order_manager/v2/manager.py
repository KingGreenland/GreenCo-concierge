"""Version 2: compatible metadata and due-date extension over v1 SQLite data."""
from __future__ import annotations
import json
from datetime import datetime, timezone
from ..v1.manager import WorkOrderManager as V1WorkOrderManager, WorkOrderError, _now, _required

def _iso_utc(value, field):
    if not isinstance(value, str) or not value.strip() or len(value) > 40:
        raise WorkOrderError(f"{field} must be an ISO-8601 timestamp.")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise WorkOrderError(f"{field} must be an ISO-8601 timestamp.") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).isoformat()


class WorkOrderManager(V1WorkOrderManager):
    schema_version = 2

    def __init__(self, database_path=":memory:"):
        super().__init__(database_path)
        self.upgrade_schema()

    def upgrade_schema(self):
        """Idempotently migrate a v1 database while preserving all existing rows."""
        version = self.connection.execute("SELECT version FROM schema_meta WHERE singleton=1").fetchone()[0]
        if version > self.schema_version:
            raise WorkOrderError("Database schema is newer than this application.")
        if version < 2:
            with self.connection:
                columns = {row["name"] for row in self.connection.execute("PRAGMA table_info(work_orders)")}
                if "due_at" not in columns:
                    self.connection.execute("ALTER TABLE work_orders ADD COLUMN due_at TEXT")
                if "tags_json" not in columns:
                    self.connection.execute("ALTER TABLE work_orders ADD COLUMN tags_json TEXT NOT NULL DEFAULT '[]'")
                self.connection.execute("UPDATE schema_meta SET version=2 WHERE singleton=1")
                self.connection.execute(
                    """INSERT INTO work_order_events
                       (order_id,actor,action,from_status,to_status,details_json,created_at)
                       SELECT id,'system','schema_upgraded',status,status,?,? FROM work_orders""",
                    (json.dumps({"from": 1, "to": 2}), _now()),
                )
        return {"from_version": version, "to_version": self.schema_version, "migrated": version < 2}

    def set_metadata(self, order_id, *, due_at=None, tags=(), actor="system"):
        current = self.get(order_id)
        actor = _required(actor, "actor", 80)
        if due_at is not None:
            due_at = _iso_utc(due_at, "due_at")
        if not isinstance(tags, (list, tuple)) or len(tags) > 20:
            raise WorkOrderError("tags must be a list of at most 20 labels.")
        clean_tags = [_required(tag, "tag", 40) for tag in tags]
        with self.connection:
            self.connection.execute(
                "UPDATE work_orders SET due_at=?, tags_json=?, version=version+1, updated_at=? WHERE id=?",
                (due_at, json.dumps(sorted(set(clean_tags))), _now(), order_id),
            )
            self._event(order_id, actor, "metadata_updated", current["status"], current["status"],
                        {"due_at": due_at, "tags": sorted(set(clean_tags))})
        return self.get(order_id)

    def list_overdue(self, *, now_iso):
        now_iso = _iso_utc(now_iso, "now_iso")
        rows = self.connection.execute(
            """SELECT * FROM work_orders WHERE due_at IS NOT NULL AND due_at < ?
               AND status NOT IN ('completed','cancelled') ORDER BY due_at, id""", (now_iso,)
        ).fetchall()
        return [self.get(row["id"]) for row in rows]

    def get(self, order_id):
        row = self.connection.execute("SELECT * FROM work_orders WHERE id=?", (order_id,)).fetchone()
        if row is None:
            raise WorkOrderError("Work order not found.")
        result = dict(row)
        if "tags_json" in result:
            result["tags"] = json.loads(result.pop("tags_json"))
        return result
