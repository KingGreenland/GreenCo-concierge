"""Safe auto-discovery and reconnect orchestration for GreenCo runtime components.

Secrets are never persisted or logged. Database recovery retries only the currently
configured DATABASE_URL; it never silently switches to a different database.
"""
import hashlib
import os
import threading
import time
import sys
from contextlib import contextmanager
from urllib.parse import urlparse

import psycopg
from psycopg.rows import dict_row

RETRY_DELAYS = (0.25, 0.75, 1.5)
DISCOVERABLE_MODULES = (
    "greenco_conversation_ai", "greenco_reasoning_core", "greenco_conversation_blend",
    "concierge_coordination_ai", "greenco_master_control", "fix_coding_ai",
    "program_creation_ai", "librarian_orchestrator", "creator_agent", "video_evolution",
    "integration_deployment_ai", "coordinator_work_orders", "greenco_ai_registry",
    "greenco_knowledge_bootstrap", "program_evolution_ai", "database",
)


def _endpoint_fingerprint(url):
    """Return a non-secret identity for a configured endpoint, never the URL."""
    parsed = urlparse(url or "")
    identity = "|".join((parsed.scheme, parsed.hostname or "", str(parsed.port or ""), parsed.path))
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()[:16] if parsed.hostname else None


class DatabaseReconnectController:
    """Reconnect using the current secret source, retaining only verified identity metadata."""

    def __init__(self, connector=None, sleeper=None, delays=RETRY_DELAYS):
        self.connector = connector or psycopg.connect
        self.sleeper = sleeper or time.sleep
        self.delays = tuple(delays)
        self._lock = threading.RLock()
        self._last_good_fingerprint = None
        self._last_good_at = None
        self._last_failure = None
        self._attempts = 0
        self._pending_events = []
        self._persisted_last_good_at = None
        self._history_schema_lock = threading.Lock()
        self._history_schema_ready = False

    def _event(self, state, fingerprint=None, error_category=None, latency_ms=None):
        return {
            "service_id": os.environ.get("RENDER_SERVICE_ID", "unknown")[:120],
            "component": "matrix_postgresql",
            "state": state,
            "endpoint_fingerprint": fingerprint,
            "error_category": error_category,
            "latency_ms": latency_ms,
            "occurred_at": time.time(),
        }

    def _persist_events(self, conn, events):
        """Persist connection history in the Matrix-backed network maintenance log."""
        try:
            # Telemetry is best-effort, but its first-use DDL must be serialized.
            # A process lock prevents duplicate work in this worker; a PostgreSQL
            # advisory transaction lock coordinates separate app instances.
            conn.execute("SET LOCAL statement_timeout = '10000ms'")
            if not self._history_schema_ready:
                with self._history_schema_lock:
                    if not self._history_schema_ready:
                        conn.execute("SELECT pg_advisory_xact_lock(%s)", (741092814,))
                        conn.execute("""
                            CREATE TABLE IF NOT EXISTS greenco_network_connection_log (
                                event_id BIGSERIAL PRIMARY KEY,
                                service_id VARCHAR(120) NOT NULL,
                                component VARCHAR(80) NOT NULL,
                                connection_state VARCHAR(32) NOT NULL,
                                endpoint_fingerprint CHAR(16),
                                error_category VARCHAR(120),
                                latency_ms DOUBLE PRECISION,
                                occurred_at TIMESTAMPTZ NOT NULL,
                                recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                            )
                        """)
                        conn.execute("""
                            CREATE INDEX IF NOT EXISTS greenco_network_connection_log_time_idx
                            ON greenco_network_connection_log(service_id, component, occurred_at DESC)
                        """)
                        # Commit the one-time schema transaction before marking
                        # it ready; otherwise a caller rollback could undo DDL
                        # while this worker incorrectly caches the ready flag.
                        conn.commit()
                        self._history_schema_ready = True
            for event in events:
                conn.execute("""
                    INSERT INTO greenco_network_connection_log
                    (service_id, component, connection_state, endpoint_fingerprint,
                     error_category, latency_ms, occurred_at)
                    VALUES (%s, %s, %s, %s, %s, %s,
                            TO_TIMESTAMP(%s))
                """, (
                    event["service_id"], event["component"], event["state"],
                    event["endpoint_fingerprint"], event["error_category"],
                    event["latency_ms"], event["occurred_at"],
                ))
            conn.execute("RESET statement_timeout")
            return True
        except Exception:
            # Telemetry must never prevent a verified application connection.
            try:
                conn.rollback()
            except Exception:
                pass
            return False

    def connect(self, url):
        if not isinstance(url, str) or not url.strip():
            with self._lock:
                self._last_failure = "database_url_missing"
            raise RuntimeError("DATABASE_URL is not configured")
        fingerprint = _endpoint_fingerprint(url)
        if not fingerprint:
            with self._lock:
                self._last_failure = "database_url_invalid"
            raise RuntimeError("DATABASE_URL does not contain a valid database host")
        last_error = None
        for attempt in range(len(self.delays) + 1):
            started = time.perf_counter()
            conn = None
            try:
                conn = self.connector(url, row_factory=dict_row, connect_timeout=5)
                conn.execute("SELECT 1")
                latency_ms = round((time.perf_counter() - started) * 1000, 2)
                event = self._event("connected", fingerprint, latency_ms=latency_ms)
                with self._lock:
                    self._attempts += 1
                    self._last_good_fingerprint = fingerprint
                    self._last_good_at = event["occurred_at"]
                    self._last_failure = None
                    pending = list(self._pending_events)
                    self._pending_events.clear()
                # Flush failed attempts as well as this success into the Matrix log.
                if not self._persist_events(conn, pending + [event]):
                    with self._lock:
                        self._pending_events = pending + [event] + self._pending_events
                return conn
            except Exception as exc:
                if conn is not None:
                    try:
                        conn.close()
                    except Exception:
                        pass
                last_error = exc
                event = self._event("retry_required", fingerprint, type(exc).__name__,
                                    round((time.perf_counter() - started) * 1000, 2))
                with self._lock:
                    self._attempts += 1
                    self._last_failure = type(exc).__name__
                    self._pending_events.append(event)
                    self._pending_events = self._pending_events[-100:]
                if attempt < len(self.delays):
                    self.sleeper(self.delays[attempt])
        raise last_error

    def status(self, configured_url=None):
        fingerprint = _endpoint_fingerprint(configured_url or "")
        with self._lock:
            return {
                "state": "retry_required" if self._last_failure else
                         ("connected_previously" if self._last_good_fingerprint else "not_yet_verified"),
                "configured_endpoint_matches_last_good": bool(
                    fingerprint and self._last_good_fingerprint == fingerprint
                ),
                "last_good_endpoint_fingerprint": self._last_good_fingerprint,
                "last_good_at_unix": self._last_good_at,
                "history_store": "greenco_network_connection_log",
                "pending_history_events": len(self._pending_events),
                "last_failure_category": self._last_failure,
                "connection_attempts": self._attempts,
                "credential_source": "current DATABASE_URL environment variable",
                "secret_persisted": False,
                "fallback_to_unverified_endpoint": False,
            }


DATABASE_RECONNECT = DatabaseReconnectController()


@contextmanager
def database_connection(url):
    """Open a managed connection; Clone access is gated at this lowest-level connector."""
    if os.environ.get("RENDER_SERVICE_ID", "").strip() == "srv-dc9j8jou01pc73a9sa10":
        import database
        configured_url = os.environ.get("DATABASE_URL", "").strip()
        parsed = urlparse(url or "")
        expected_host = database.expected_clone_database_host()
        expected_name = database.expected_clone_database_name()
        if not database.database_writes_enabled():
            raise RuntimeError("Clone database writes are disabled until database isolation is verified.")
        if not configured_url or url != configured_url:
            raise RuntimeError("Clone database connector refused an unconfigured database URL.")
        if not expected_host or parsed.hostname != expected_host:
            raise RuntimeError("Clone database connector refused a host identity mismatch.")
        if not expected_name or (parsed.path or "").lstrip("/") != expected_name:
            raise RuntimeError("Clone database connector refused a database name mismatch.")
    conn = DATABASE_RECONNECT.connect(url)
    with conn:
        yield conn


def discover_components(module_names=None, modules=None):
    """Discover already-loaded or explicitly allowlisted modules without executing arbitrary imports."""
    found = []
    candidates = modules or {}
    names = tuple(module_names or DISCOVERABLE_MODULES)
    for name in names:
        module = candidates.get(name)
        if module is None:
            module = sys.modules.get(name)
            if module is None:
                continue
        if not any(callable(getattr(module, attr, None)) for attr in ("self_report", "health_check", "ping", "connect")):
            continue
        found.append({
            "component": name,
            "discoverable": True,
            "has_self_report": callable(getattr(module, "self_report", None)),
            "has_health_check": callable(getattr(module, "health_check", None)) or callable(getattr(module, "ping", None)),
            "autoconnect_opt_in": getattr(module, "GREENCO_AUTOCONNECT_ENABLED", False) is True,
            "connection_state": "discovered",
        })
    return found


def connect_opted_in_components(module_names=None, modules=None):
    """Connect only components that explicitly expose and opt into their connector."""
    results = []
    names = tuple(module_names or DISCOVERABLE_MODULES)
    candidates = modules or {}
    for name in names:
        module = candidates.get(name)
        if module is None:
            module = sys.modules.get(name)
            if module is None:
                continue
        connector = getattr(module, "autoconnect", None)
        if getattr(module, "GREENCO_AUTOCONNECT_ENABLED", False) is not True or not callable(connector):
            continue
        try:
            result = connector()
            results.append({"component": name, "connection_state": "connected", "result": str(result)[:160]})
        except Exception as exc:
            results.append({"component": name, "connection_state": "retry_required", "error_category": type(exc).__name__})
    return results


def runtime_status():
    return {
        "database_recovery": DATABASE_RECONNECT.status(os.environ.get("DATABASE_URL", "")),
        "components": discover_components(),
        "autoconnect_policy": "explicit component opt-in; no arbitrary module execution",
    }


def start_background_recovery(interval_seconds=30):
    """Start one daemon loop. It performs read-only database pings and opt-in component connects."""
    if isinstance(interval_seconds, bool) or not isinstance(interval_seconds, (int, float)) or interval_seconds < 5:
        raise ValueError("Recovery interval must be at least five seconds")
    global _RECOVERY_THREAD
    try:
        if _RECOVERY_THREAD and _RECOVERY_THREAD.is_alive():
            return {"started": False, "already_running": True}
    except NameError:
        pass

    def loop():
        while True:
            url = os.environ.get("DATABASE_URL", "").strip()
            if url:
                try:
                    conn = DATABASE_RECONNECT.connect(url)
                    conn.close()
                except Exception:
                    pass
            connect_opted_in_components()
            time.sleep(interval_seconds)

    _RECOVERY_THREAD = threading.Thread(target=loop, name="greenco-component-autoconnect", daemon=True)
    _RECOVERY_THREAD.start()
    return {"started": True, "interval_seconds": interval_seconds, "daemon": True}
