"""GreenCo system performance monitor.

Collects bounded local process, PostgreSQL and coordinator queue timing metrics.
Optional network probes are restricted to explicitly configured host:port targets;
there is no subnet discovery, port scanning, or credential handling.
"""
from __future__ import annotations

import json
import os
import socket
import threading
import time
import uuid
from datetime import datetime, timezone

import database
import component_autoconnect
import greenco_operational_log as operational_log

DEFAULT_SERVICE_ID = "greenco-local"
DEFAULT_INTERVAL = 60


def service_id() -> str:
    """Resolve a logical instance label without requiring a hosting provider."""
    value = (
        os.environ.get("GREENCO_INSTANCE_ID")
        or os.environ.get("GREENCO_SERVICE_ID")
        or DEFAULT_SERVICE_ID
    )
    return value.strip()[:120] or DEFAULT_SERVICE_ID


def ensure_schema():
    database.initialize_once()
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS greenco_system_performance_log (
                sample_id UUID PRIMARY KEY,
                service_id VARCHAR(120) NOT NULL,
                sampled_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                sample_interval_seconds INTEGER NOT NULL,
                database_latency_ms DOUBLE PRECISION,
                process_cpu_seconds DOUBLE PRECISION,
                process_max_rss_kb BIGINT,
                load_average_1m DOUBLE PRECISION,
                queued_work_orders INTEGER,
                processing_work_orders INTEGER,
                retry_work_orders INTEGER,
                dead_letter_work_orders INTEGER,
                completed_24h INTEGER,
                avg_queue_wait_seconds DOUBLE PRECISION,
                avg_processing_seconds DOUBLE PRECISION,
                p95_processing_seconds DOUBLE PRECISION,
                network_checks JSONB NOT NULL DEFAULT '{}'::jsonb,
                health_state VARCHAR(20) NOT NULL,
                details JSONB NOT NULL DEFAULT '{}'::jsonb
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS greenco_system_performance_time_idx ON greenco_system_performance_log(service_id,sampled_at DESC)")


def _network_checks():
    raw = os.environ.get("GREENCO_MONITOR_HOSTS", "").strip()
    if not raw:
        return {"configured": False, "checks": [], "note": "No network targets configured; no outbound probes performed."}
    checks = []
    for item in raw.split(",")[:12]:
        item = item.strip()
        if not item:
            continue
        host, sep, port_text = item.rpartition(":")
        if not sep or not host or not port_text.isdigit():
            checks.append({"target": item[:120], "state": "invalid_configuration"})
            continue
        port = int(port_text)
        if not 1 <= port <= 65535:
            checks.append({"target": item[:120], "state": "invalid_port"})
            continue
        started = time.perf_counter()
        try:
            with socket.create_connection((host, port), timeout=2.0):
                checks.append({"target": item[:120], "state": "reachable",
                               "latency_ms": round((time.perf_counter()-started)*1000, 2)})
        except OSError as exc:
            checks.append({"target": item[:120], "state": "unreachable",
                           "error_type": type(exc).__name__,
                           "latency_ms": round((time.perf_counter()-started)*1000, 2)})
    return {"configured": True, "checks": checks}


def collect_sample():
    import resource
    import coordinator_work_orders

    ensure_schema()
    db_started = time.perf_counter()
    with database.connection() as conn:
        conn.execute("SELECT 1").fetchone()
        db_latency_ms = round((time.perf_counter()-db_started)*1000, 2)
        stats = conn.execute("""
            SELECT
              COUNT(*) FILTER (WHERE status='queued')::int AS queued,
              COUNT(*) FILTER (WHERE status='processing')::int AS processing,
              COUNT(*) FILTER (WHERE status='retry_wait')::int AS retry_wait,
              COUNT(*) FILTER (WHERE status='dead_letter')::int AS dead_letter,
              COUNT(*) FILTER (WHERE status='completed' AND completed_at >= NOW()-INTERVAL '24 hours')::int AS completed_24h,
              AVG(EXTRACT(EPOCH FROM (started_at-created_at)))
                FILTER (WHERE started_at IS NOT NULL AND created_at >= NOW()-INTERVAL '24 hours') AS avg_queue_wait_seconds,
              AVG(EXTRACT(EPOCH FROM (completed_at-started_at)))
                FILTER (WHERE completed_at IS NOT NULL AND started_at IS NOT NULL AND completed_at >= NOW()-INTERVAL '24 hours') AS avg_processing_seconds,
              percentile_cont(0.95) WITHIN GROUP (ORDER BY EXTRACT(EPOCH FROM (completed_at-started_at)))
                FILTER (WHERE completed_at IS NOT NULL AND started_at IS NOT NULL AND completed_at >= NOW()-INTERVAL '24 hours') AS p95_processing_seconds
            FROM concierge_work_orders
        """).fetchone()
        network = _network_checks()
        network["database_connection_recovery"] = component_autoconnect.DATABASE_RECONNECT.status(database.database_url())
        rss = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        cpu = float(resource.getrusage(resource.RUSAGE_SELF).ru_utime + resource.getrusage(resource.RUSAGE_SELF).ru_stime)
        try:
            load1 = float(os.getloadavg()[0])
        except (AttributeError, OSError):
            load1 = None
        errors = [x for x in network.get("checks", []) if x.get("state") == "unreachable"]
        health = "degraded" if errors or db_latency_ms > 1500 or int(stats["dead_letter"] or 0) else "healthy"
        sample = {
            "sample_id": str(uuid.uuid4()),
            "service_id": service_id(),
            "sample_interval_seconds": max(15, min(int(os.environ.get("GREENCO_SYSTEM_MONITOR_INTERVAL_SECONDS", DEFAULT_INTERVAL)), 900)),
            "database_latency_ms": db_latency_ms,
            "process_cpu_seconds": cpu,
            "process_max_rss_kb": rss,
            "load_average_1m": load1,
            "queued_work_orders": int(stats["queued"] or 0),
            "processing_work_orders": int(stats["processing"] or 0),
            "retry_work_orders": int(stats["retry_wait"] or 0),
            "dead_letter_work_orders": int(stats["dead_letter"] or 0),
            "completed_24h": int(stats["completed_24h"] or 0),
            "avg_queue_wait_seconds": float(stats["avg_queue_wait_seconds"]) if stats["avg_queue_wait_seconds"] is not None else None,
            "avg_processing_seconds": float(stats["avg_processing_seconds"]) if stats["avg_processing_seconds"] is not None else None,
            "p95_processing_seconds": float(stats["p95_processing_seconds"]) if stats["p95_processing_seconds"] is not None else None,
            "network_checks": network,
            "health_state": health,
            "details": {"measurement_scope": "this process and its configured PostgreSQL work queue",
                        "network_probe_policy": "explicit host:port allowlist only"}
        }
        conn.execute("""
            INSERT INTO greenco_system_performance_log
            (sample_id,service_id,sample_interval_seconds,database_latency_ms,
             process_cpu_seconds,process_max_rss_kb,load_average_1m,
             queued_work_orders,processing_work_orders,retry_work_orders,dead_letter_work_orders,
             completed_24h,avg_queue_wait_seconds,avg_processing_seconds,p95_processing_seconds,
             network_checks,health_state,details)
            VALUES (%s::uuid,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s::jsonb)
        """, (sample["sample_id"], service_id(), sample["sample_interval_seconds"],
              sample["database_latency_ms"], sample["process_cpu_seconds"], sample["process_max_rss_kb"],
              sample["load_average_1m"], sample["queued_work_orders"], sample["processing_work_orders"],
              sample["retry_work_orders"], sample["dead_letter_work_orders"], sample["completed_24h"],
              sample["avg_queue_wait_seconds"], sample["avg_processing_seconds"], sample["p95_processing_seconds"],
              json.dumps(network), health, json.dumps(sample["details"])))
    operational_log.record_event(
        "greenco-system-monitor", "monitor.sample_collected",
        severity="warning" if health != "healthy" else "info",
        metadata={
            "service_id": service_id(),
            "health_state": health,
            "database_latency_ms": db_latency_ms,
            "queued_work_orders": sample["queued_work_orders"],
            "dead_letter_work_orders": sample["dead_letter_work_orders"],
            "configured_network_targets": len(network.get("checks", [])),
        },
    )
    return sample


def monitor_loop(stop_event=None):
    stop_event = stop_event or threading.Event()
    while not stop_event.is_set():
        if ((os.environ.get("GREENCO_SYSTEM_MONITOR_ENABLED", "").lower() == "true"
                 or os.environ.get("GREENCO_PROGRAM_EVOLUTION_ENABLED", "").lower() == "true")
                and database.database_url()):
            try:
                result = collect_sample()
                print("GreenCo system monitor sample: " + json.dumps(result, default=str), flush=True)
            except Exception as exc:
                operational_log.record_error(
                    "greenco-system-monitor", "collect_sample", exc,
                    metadata={"service_id": service_id()},
                )
                print("GreenCo system monitor sample failed: " + type(exc).__name__, flush=True)
        interval = max(15, min(int(os.environ.get("GREENCO_SYSTEM_MONITOR_INTERVAL_SECONDS", DEFAULT_INTERVAL)), 900))
        stop_event.wait(interval)


def start():
    if (os.environ.get("GREENCO_SYSTEM_MONITOR_ENABLED", "").lower() != "true"
            and os.environ.get("GREENCO_PROGRAM_EVOLUTION_ENABLED", "").lower() != "true"):
        return {"started": False, "reason": "feature_flag_disabled"}
    if not database.database_url():
        return {"started": False, "reason": "database_not_configured"}
    try:
        if not database.ping():
            return {"started": False, "reason": "database_unavailable"}
    except Exception:
        return {"started": False, "reason": "database_unavailable"}
    thread = threading.Thread(target=monitor_loop, name="greenco-system-performance-monitor", daemon=True)
    thread.start()
    operational_log.record_startup(
        "greenco-system-monitor", version="greenco-system-monitor/1.0",
        instance_id=service_id(),
    )
    return {"started": True, "interval_seconds": max(15, min(int(os.environ.get("GREENCO_SYSTEM_MONITOR_INTERVAL_SECONDS", DEFAULT_INTERVAL)), 900))}
