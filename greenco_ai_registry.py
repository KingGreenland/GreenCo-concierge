"""GreenCo AI creation register and availability history.

This registry records AI modules/agents as they are created and maintains an
append-only lifecycle log. Availability is operational state, not proof that an
AI is intelligent, deployed, or currently executing work.
"""
from __future__ import annotations

import json
import os
import re
import threading

import greenco_runtime_identity
from datetime import datetime, timezone


def _database():
    # Keep registry validation/import independent of the optional database driver.
    # Clone database access is blocked until the owner has verified isolation.
    if (
        greenco_runtime_identity.is_clone_runtime()
        and os.environ.get("GREENCO_CLONE_MATRIX_ISOLATED", "").strip().lower() != "true"
    ):
        raise RuntimeError("Clone database isolation is not verified; AI registry database access is blocked.")
    import database
    return database

VERSION = "greenco-ai-registry/0.1.0"
AVAILABILITY_STATES = {"unknown", "available", "busy", "offline", "degraded", "restricted"}
OPERATIONAL_STATES = {"unknown", "active", "idle", "busy", "offline", "degraded", "restricted"}
EVOLUTION_STATES = {"unknown", "new", "evolving", "stable", "evolved", "paused", "retired"}
IMPLEMENTATION_STATES = {"unknown", "functional", "partially_functional", "non_functional", "planned", "fictional"}
MAX_CAPABILITIES = 40


class AIRegistryError(ValueError):
    """Invalid AI registry data."""


def safe_error_code(exc):
    """Classify registry failures without logging connection strings or secret-bearing messages."""
    if isinstance(exc, RuntimeError) and str(exc) == "DATABASE_URL is not configured":
        return "database_url_missing"
    if type(exc).__module__.startswith("psycopg"):
        return "postgres_driver_failure"
    return "registry_operation_failed"


def _text(value, field, maximum=160, required=True):
    if value is None and not required:
        return None
    if not isinstance(value, str):
        raise AIRegistryError(f"{field} must be text.")
    value = value.strip()
    if required and not value:
        raise AIRegistryError(f"{field} is required.")
    if len(value) > maximum:
        raise AIRegistryError(f"{field} is too long.")
    return value or None


def _scope_ai_id(value):
    """Give Clone runtime components distinct registry identities in shared storage."""
    value = _ai_id(value)
    if not greenco_runtime_identity.is_clone_runtime():
        return value
    if value in {"greenco-master-control", "greenco-coordination-ai", "greenco-master-concierge"}:
        raise AIRegistryError("Master-bound identities are excluded from the Clone registry.")
    import greenco_agent_communication
    clone_registry_ids = set(greenco_agent_communication.CLONE_WRITING_CAPABLE_IDS)
    base_id = value[:-6] if value.endswith("-clone") else value
    if base_id not in clone_registry_ids:
        raise AIRegistryError("AI identity is outside the Clone registry allowlist.")
    if base_id == "greenco-concierge-evolution-test":
        return base_id
    return base_id + "-clone"


def _ai_id(value):
    value = _text(value, "ai_id", 80)
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._:-]*", value):
        raise AIRegistryError("ai_id may contain letters, numbers, dot, underscore, colon, and hyphen.")
    return value


def _capabilities(value):
    if not isinstance(value, list) or len(value) > MAX_CAPABILITIES:
        raise AIRegistryError(f"capabilities must be a list of at most {MAX_CAPABILITIES} entries.")
    result = []
    for item in value:
        result.append(_text(item, "capability", 80))
    if len(set(result)) != len(result):
        raise AIRegistryError("capabilities cannot contain duplicates.")
    return result


def _availability(value):
    value = _text(value, "availability", 24)
    if value not in AVAILABILITY_STATES:
        raise AIRegistryError("Unsupported availability state.")
    return value


_SCHEMA_LOCK = threading.Lock()
_SCHEMA_READY_DATABASE_URL = None
_SCHEMA_ADVISORY_KEY = 741092813


def ensure_schema():
    """Create/migrate the AI register once per database URL in this process.

    A transaction-scoped advisory lock also serializes first-time DDL across
    multiple app instances. Failed setup is not cached, so the next report retries.
    """
    global _SCHEMA_READY_DATABASE_URL
    database = _database()
    current_url = database.database_url()
    if not current_url:
        raise RuntimeError("DATABASE_URL is not configured")
    if _SCHEMA_READY_DATABASE_URL == current_url:
        return
    with _SCHEMA_LOCK:
        if _SCHEMA_READY_DATABASE_URL == current_url:
            return
        database.initialize_once()
        with database.connection() as conn:
            conn.execute("SELECT pg_advisory_xact_lock(%s)", (_SCHEMA_ADVISORY_KEY,))
            conn.execute("""
                CREATE TABLE IF NOT EXISTS greenco_ai_registry (
                    ai_id VARCHAR(80) PRIMARY KEY,
                    name VARCHAR(160) NOT NULL,
                    role VARCHAR(240) NOT NULL,
                    working_as VARCHAR(500) NOT NULL DEFAULT 'Function not yet declared',
                    domain VARCHAR(40) NOT NULL DEFAULT 'general',
                    version VARCHAR(80),
                    module_ref VARCHAR(240),
                    capabilities JSONB NOT NULL DEFAULT '[]'::jsonb,
                    availability VARCHAR(24) NOT NULL DEFAULT 'unknown'
                        CHECK (availability IN ('unknown','available','busy','offline','degraded','restricted')),
                    availability_note VARCHAR(500),
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    last_seen_at TIMESTAMPTZ,
                    current_status JSONB NOT NULL DEFAULT '{}'::jsonb
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS greenco_ai_registry_events (
                    event_id BIGSERIAL PRIMARY KEY,
                    ai_id VARCHAR(80) NOT NULL REFERENCES greenco_ai_registry(ai_id) ON DELETE RESTRICT,
                    event_type VARCHAR(32) NOT NULL
                        CHECK (event_type IN ('created','availability_changed','details_updated','heartbeat','self_report')),
                    previous_availability VARCHAR(24),
                    new_availability VARCHAR(24),
                    note VARCHAR(500),
                    report_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
                    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
            """)
            conn.execute("ALTER TABLE greenco_ai_registry ADD COLUMN IF NOT EXISTS current_status JSONB NOT NULL DEFAULT '{}'::jsonb")
            conn.execute("ALTER TABLE greenco_ai_registry ADD COLUMN IF NOT EXISTS working_as VARCHAR(500) NOT NULL DEFAULT 'Function not yet declared'")
            conn.execute("ALTER TABLE greenco_ai_registry_events ADD COLUMN IF NOT EXISTS report_payload JSONB NOT NULL DEFAULT '{}'::jsonb")
            constraint = conn.execute("""
                SELECT pg_get_constraintdef(oid) AS definition
                FROM pg_constraint
                WHERE conrelid = 'greenco_ai_registry_events'::regclass
                  AND conname = 'greenco_ai_registry_events_event_type_check'
            """).fetchone()
            if constraint and "self_report" not in constraint["definition"]:
                conn.execute("ALTER TABLE greenco_ai_registry_events DROP CONSTRAINT greenco_ai_registry_events_event_type_check")
                constraint = None
            if not constraint:
                conn.execute("""ALTER TABLE greenco_ai_registry_events
                    ADD CONSTRAINT greenco_ai_registry_events_event_type_check
                    CHECK (event_type IN ('created','availability_changed','details_updated','heartbeat','self_report'))""")
            conn.execute("CREATE INDEX IF NOT EXISTS greenco_ai_registry_events_ai_idx ON greenco_ai_registry_events (ai_id, recorded_at DESC)")
        _SCHEMA_READY_DATABASE_URL = current_url


def register_ai(item):
    """Register a newly created AI; repeated IDs update details without duplicating creation."""
    if not isinstance(item, dict):
        raise AIRegistryError("AI registration must be an object.")
    ai_id = _scope_ai_id(item.get("ai_id"))
    name = _text(item.get("name"), "name")
    role = _text(item.get("role"), "role", 240)
    working_as = _text(item.get("working_as", role), "working_as", 500)
    domain = _text(item.get("domain", "general"), "domain", 40)
    version = _text(item.get("version"), "version", 80, required=False)
    module_ref = _text(item.get("module_ref"), "module_ref", 240, required=False)
    capabilities = _capabilities(item.get("capabilities", []))
    availability = _availability(item.get("availability", "unknown"))
    note = _text(item.get("availability_note"), "availability_note", 500, required=False)
    with _database().connection() as conn:
        existing = conn.execute(
            "SELECT ai_id, availability FROM greenco_ai_registry WHERE ai_id = %s FOR UPDATE",
            (ai_id,),
        ).fetchone()
        if existing:
            previous = existing["availability"]
            conn.execute("""
                UPDATE greenco_ai_registry
                SET name=%s, role=%s, working_as=%s, domain=%s, version=%s, module_ref=%s,
                    capabilities=%s::jsonb, availability=%s, availability_note=%s,
                    updated_at=NOW()
                WHERE ai_id=%s
            """, (name, role, working_as, domain, version, module_ref,
                  json.dumps(capabilities), availability, note, ai_id))
            event_type = "availability_changed" if previous != availability else "details_updated"
            conn.execute("""
                INSERT INTO greenco_ai_registry_events
                    (ai_id,event_type,previous_availability,new_availability,note)
                VALUES (%s,%s,%s,%s,%s)
            """, (ai_id, event_type, previous, availability, note))
        else:
            conn.execute("""
                INSERT INTO greenco_ai_registry
                    (ai_id,name,role,working_as,domain,version,module_ref,capabilities,availability,availability_note)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s)
            """, (ai_id, name, role, working_as, domain, version, module_ref,
                  json.dumps(capabilities), availability, note))
            conn.execute("""
                INSERT INTO greenco_ai_registry_events
                    (ai_id,event_type,new_availability,note)
                VALUES (%s,'created',%s,%s)
            """, (ai_id, availability, note))
    return get_ai(ai_id)


def update_availability(ai_id, availability, note=None):
    """Change availability and append an audit event; never starts or stops an AI."""
    ai_id = _scope_ai_id(ai_id)
    availability = _availability(availability)
    note = _text(note, "note", 500, required=False)
    with _database().connection() as conn:
        row = conn.execute(
            "SELECT availability FROM greenco_ai_registry WHERE ai_id=%s FOR UPDATE",
            (ai_id,),
        ).fetchone()
        if not row:
            raise AIRegistryError("AI is not registered.")
        previous = row["availability"]
        conn.execute("""
            UPDATE greenco_ai_registry
            SET availability=%s, availability_note=%s, updated_at=NOW(),
                last_seen_at=CASE WHEN %s='available' THEN NOW() ELSE last_seen_at END
            WHERE ai_id=%s
        """, (availability, note, availability, ai_id))
        conn.execute("""
            INSERT INTO greenco_ai_registry_events
                (ai_id,event_type,previous_availability,new_availability,note)
            VALUES (%s,'availability_changed',%s,%s,%s)
        """, (ai_id, previous, availability, note))
    return get_ai(ai_id)


def record_heartbeat(ai_id, note=None, presence=None):
    """Record an observed heartbeat and optional bounded discovery metadata."""
    ai_id = _scope_ai_id(ai_id)
    note = _text(note, "note", 500, required=False)
    if presence is not None and not isinstance(presence, dict):
        raise AIRegistryError("presence must be an object.")
    presence = presence or {}
    allowed = {"service_id", "current_location", "current_activity", "active_work_order_id",
               "capabilities", "availability", "evolution_state"}
    if set(presence) - allowed:
        raise AIRegistryError("presence contains unsupported fields.")
    clean = {}
    for key in ("service_id", "current_location", "current_activity", "active_work_order_id", "availability", "evolution_state"):
        if key in presence:
            clean[key] = _text(presence[key], key, 240 if key != "current_activity" else 500)
    if "capabilities" in presence:
        clean["capabilities"] = _capabilities(presence["capabilities"])
    with _database().connection() as conn:
        row = conn.execute("SELECT availability,current_status FROM greenco_ai_registry WHERE ai_id=%s FOR UPDATE", (ai_id,)).fetchone()
        if not row:
            raise AIRegistryError("AI is not registered.")
        current = dict(row["current_status"] or {})
        current["presence"] = clean
        conn.execute("""
            UPDATE greenco_ai_registry
            SET last_seen_at=NOW(), updated_at=NOW(), current_status=%s::jsonb
            WHERE ai_id=%s
        """, (json.dumps(current), ai_id))
        conn.execute("""
            INSERT INTO greenco_ai_registry_events
                (ai_id,event_type,previous_availability,new_availability,note,report_payload)
            VALUES (%s,'heartbeat',%s,%s,%s,%s::jsonb)
        """, (ai_id, row["availability"], row["availability"], note, json.dumps(clean)))
    return get_ai(ai_id)


def start_presence_heartbeat(ai_id, *, service_id, current_location, capabilities=None,
                             interval_seconds=120, activity_provider=None, stop_event=None):
    """Start a periodic find-me signal for a genuinely running AI module."""
    if isinstance(interval_seconds, bool) or not isinstance(interval_seconds, int) or not 30 <= interval_seconds <= 3600:
        raise AIRegistryError("interval_seconds must be between 30 and 3600.")
    ai_id = _scope_ai_id(ai_id)
    service_id = _text(service_id, "service_id", 120)
    current_location = _text(current_location, "current_location", 240)
    capabilities = _capabilities(capabilities or [])
    stop_event = stop_event or threading.Event()

    def pulse():
        while not stop_event.is_set():
            try:
                activity = activity_provider() if callable(activity_provider) else {}
                if not isinstance(activity, dict):
                    activity = {}
                presence = {
                    "service_id": service_id,
                    "current_location": current_location,
                    "current_activity": str(activity.get("current_activity", "running; awaiting work"))[:500],
                    "active_work_order_id": str(activity.get("active_work_order_id") or "none")[:240],
                    "capabilities": capabilities,
                    "availability": str(activity.get("availability", "available"))[:24],
                    "evolution_state": str(activity.get("evolution_state", "unknown"))[:24],
                }
                record_heartbeat(ai_id, note="periodic find-me presence signal", presence=presence)
            except Exception as exc:
                # Do not claim the module is visible if the registry write failed.
                print(
                    "AI presence heartbeat failed for " + ai_id + ": "
                    + type(exc).__name__ + " (" + safe_error_code(exc) + ")",
                    flush=True,
                )
            stop_event.wait(interval_seconds)

    thread = threading.Thread(target=pulse, name="ai-presence-" + ai_id[:40], daemon=True)
    thread.start()
    return {"started": True, "ai_id": ai_id, "interval_seconds": interval_seconds,
            "signal": "find_me", "thread": thread, "stop_event": stop_event}



def report_self_status(ai_id, report):
    """Persist a component's own bounded lifecycle/status report and audit event."""
    ai_id = _scope_ai_id(ai_id)
    if not isinstance(report, dict):
        raise AIRegistryError("Self-report must be an object.")
    operational = _text(report.get("operational_state", "unknown"), "operational_state", 24)
    evolution = _text(report.get("evolution_state", "unknown"), "evolution_state", 24)
    implementation = _text(report.get("implementation_state", "unknown"), "implementation_state", 32)
    if operational not in OPERATIONAL_STATES:
        raise AIRegistryError("Unsupported operational state.")
    if evolution not in EVOLUTION_STATES:
        raise AIRegistryError("Unsupported evolution state.")
    if implementation not in IMPLEMENTATION_STATES:
        raise AIRegistryError("Unsupported implementation state.")
    current_status = {
        "operational_state": operational,
        "evolution_state": evolution,
        "implementation_state": implementation,
        "current_location": _text(report.get("current_location", "unknown"), "current_location", 240),
        "current_activity": _text(report.get("current_activity", "not reported"), "current_activity", 500),
        "working_as": _text(report.get("working_as", "Function not yet declared"), "working_as", 500),
        "evolution_notes": _text(report.get("evolution_notes", ""), "evolution_notes", 500, required=False) or "",
        "reported_by": _text(report.get("reported_by", ai_id), "reported_by", 80),
        "evidence": _text(report.get("evidence", "module self-report"), "evidence", 240),
    }
    availability = {
        "active": "available", "idle": "available", "busy": "busy",
        "offline": "offline", "degraded": "degraded", "restricted": "restricted",
        "unknown": "unknown",
    }[operational]
    note = current_status["current_activity"][:500]
    with _database().connection() as conn:
        row = conn.execute("SELECT availability FROM greenco_ai_registry WHERE ai_id=%s FOR UPDATE", (ai_id,)).fetchone()
        if not row:
            raise AIRegistryError("AI is not registered.")
        conn.execute("""
            UPDATE greenco_ai_registry
            SET working_as=%s, availability=%s, availability_note=%s, current_status=%s::jsonb,
                updated_at=NOW(), last_seen_at=NOW()
            WHERE ai_id=%s
        """, (
            current_status["working_as"], availability, note, json.dumps(current_status), ai_id
        ))
        conn.execute("""
            INSERT INTO greenco_ai_registry_events
                (ai_id,event_type,previous_availability,new_availability,note,report_payload)
            VALUES (%s,'self_report',%s,%s,%s,%s::jsonb)
        """, (ai_id, row["availability"], availability, note, json.dumps(current_status)))
    return get_ai(ai_id)


def get_ai(ai_id):
    ai_id = _scope_ai_id(ai_id)
    with _database().connection() as conn:
        row = conn.execute("SELECT * FROM greenco_ai_registry WHERE ai_id=%s", (ai_id,)).fetchone()
    return dict(row) if row else None


def list_ais(availability=None, limit=200):
    """List registered AIs, optionally filtered by current availability."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
        raise AIRegistryError("limit must be an integer from 1 to 500.")
    if availability is not None:
        availability = _availability(availability)
    clone_runtime = greenco_runtime_identity.is_clone_runtime()
    scope_clause = " AND (ai_id LIKE '%-clone' OR ai_id='greenco-concierge-evolution-test')" if clone_runtime else ""
    with _database().connection() as conn:
        if availability:
            rows = conn.execute(
                "SELECT * FROM greenco_ai_registry WHERE availability=%s" + scope_clause + " ORDER BY created_at, ai_id LIMIT %s",
                (availability, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM greenco_ai_registry WHERE TRUE" + scope_clause + " ORDER BY created_at, ai_id LIMIT %s",
                (limit,),
            ).fetchall()
    return [dict(row) for row in rows]


def discover_ais(*, stale_after_seconds=300, limit=200):
    """Return an efficient coordination directory with fresh/stale find-me signals."""
    if isinstance(stale_after_seconds, bool) or not isinstance(stale_after_seconds, int) or not 30 <= stale_after_seconds <= 86400:
        raise AIRegistryError("stale_after_seconds must be between 30 and 86400.")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
        raise AIRegistryError("limit must be an integer from 1 to 500.")
    clone_runtime = greenco_runtime_identity.is_clone_runtime()
    scope_filter = "WHERE ai_id LIKE '%-clone' OR ai_id='greenco-concierge-evolution-test'" if clone_runtime else ""
    with _database().connection() as conn:
        rows = conn.execute("""
            SELECT ai_id,name,role,domain,capabilities,availability,availability_note,
                   current_status,last_seen_at,
                   (last_seen_at >= NOW() - (%s * INTERVAL '1 second')) AS signal_fresh,
                   EXTRACT(EPOCH FROM (NOW() - last_seen_at)) AS seconds_since_signal
            FROM greenco_ai_registry
            """ + scope_filter + """
            ORDER BY last_seen_at DESC NULLS LAST, ai_id
            LIMIT %s
        """, (stale_after_seconds, limit)).fetchall()
    return [dict(row) for row in rows]


def list_events(ai_id=None, limit=200):
    """Return newest lifecycle events, optionally for one registered AI."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
        raise AIRegistryError("limit must be an integer from 1 to 1000.")
    with _database().connection() as conn:
        if ai_id is not None:
            ai_id = _scope_ai_id(ai_id)
            rows = conn.execute(
                "SELECT * FROM greenco_ai_registry_events WHERE ai_id=%s ORDER BY recorded_at DESC,event_id DESC LIMIT %s",
                (ai_id, limit),
            ).fetchall()
        else:
            if greenco_runtime_identity.is_clone_runtime():
                rows = conn.execute(
                    "SELECT * FROM greenco_ai_registry_events WHERE ai_id LIKE '%-clone' OR ai_id='greenco-concierge-evolution-test' ORDER BY recorded_at DESC,event_id DESC LIMIT %s",
                    (limit,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM greenco_ai_registry_events ORDER BY recorded_at DESC,event_id DESC LIMIT %s",
                    (limit,),
                ).fetchall()
    return [dict(row) for row in rows]


CORE_AI_COMPONENTS = (
    {
        "ai_id": "greenco-master-concierge",
        "working_as": "Coordinates user requests, delegates work to specialist AIs, maintains project continuity, and presents verified results to the human administrator.",
        "name": "GreenCo Master Concierge",
        "role": "Primary GreenCo user-facing concierge and authority owner",
        "domain": "operations",
        "module_ref": "app.py + greenco_conversation_ai.py",
        "capabilities": ["user_conversation", "request_intake", "master_control", "coordination_fallback"],
    },
    {
        "ai_id": "greenco-concierge-evolution-test",
        "working_as": "Runs the isolated development copy of the Concierge for feature testing, regression checks, and deployment verification.",
        "name": "GreenCo Concierge Evolution Test",
        "role": "Isolated test deployment of the Concierge for development and verification",
        "domain": "testing",
        "module_ref": "Render service greenco-concierge-evolution-test",
        "capabilities": ["isolated_chat_testing", "deployment_verification"],
    },
    {
        "ai_id": "greenco-conversation-ai",
        "working_as": "Interprets user messages, identifies intent, maintains conversational context, and generates responses using GreenCo-owned logic.",
        "name": "GreenCo Conversation AI",
        "role": "GreenCo-owned conversational intent and response engine",
        "domain": "general",
        "version": "greenco-conversation-ai/0.2.0",
        "module_ref": "greenco_conversation_ai.py",
        "capabilities": ["intent_classification", "session_context", "local_responses"],
    },
    {
        "ai_id": "greenco-reasoning-core",
        "working_as": "Breaks requests into steps, checks constraints and risks, builds verification plans, and supplies structured reasoning support.",
        "name": "GreenCo Reasoning Core",
        "role": "Deterministic planning, constraints, risks, and verification",
        "domain": "general",
        "version": "greenco-reasoning-core/0.3.0",
        "module_ref": "greenco_reasoning_core.py",
        "capabilities": ["request_decomposition", "constraint_extraction", "risk_flags", "verification_plans"],
    },
    {
        "ai_id": "greenco-conversation-blend",
        "working_as": "Combines conversational output, knowledge references, and symbolic reasoning into a coordinated response.",
        "name": "GreenCo Conversation Blend",
        "role": "Additive composition of conversation, knowledge, and symbolic reasoning",
        "domain": "general",
        "version": "greenco-conversation-blend/0.1.0",
        "module_ref": "greenco_conversation_blend.py",
        "capabilities": ["knowledge_references", "reasoning_metadata", "fallback"],
    },
    {
        "ai_id": "greenco-coordination-ai",
        "working_as": "Stages evidence, identifies conflicting information, and prepares advisory coordination recommendations for the Master Concierge.",
        "name": "GreenCo Coordination AI",
        "role": "Evidence staging and advisory coordination for the master Concierge",
        "domain": "operations",
        "module_ref": "concierge_coordination_ai.py",
        "capabilities": ["evidence_staging", "conflict_detection", "advisory_coordination"],
    },
    {
        "ai_id": "greenco-master-control",
        "working_as": "Enforces coordination boundaries, preserves human authority, reviews Evolution findings, and issues bounded internal specialist work orders.",
        "name": "GreenCo Master Control",
        "role": "Master Concierge coordination packet and authority-boundary layer",
        "domain": "operations",
        "version": "greenco-master-control/0.2.0",
        "module_ref": "greenco_master_control.py",
        "capabilities": ["master_coordination", "authority_boundaries", "degraded_fallback"],
    },
    {
        "ai_id": "greenco-program-evolution-ai",
        "working_as": "Diagnoses AI runtime and workflow problems, requests coding-AI repair proposals, monitors system/network performance and efficiency, coordinates Librarian-driven upgrades, and reports resource requirements to the Master Concierge.",
        "name": "GreenCo Program Evolution AI",
        "role": "AI diagnostics, coding repair orchestration, system/network performance monitoring, efficiency measurement, Librarian upgrade coordination, and resource reporting",
        "domain": "operations",
        "version": "program-evolution-ai/0.2.0",
        "module_ref": "program_evolution_ai.py; greenco_system_monitor.py",
        "capabilities": ["ai_runtime_diagnostics", "coding_ai_repair_requests", "system_performance_monitoring", "network_connectivity_checks", "task_efficiency_metrics", "workflow_continuity", "librarian_upgrade_coordination", "upgrade_research_planning", "network_needs_assessment", "ai_resource_coordination", "unfinished_work_triage"],
    },
    {
        "ai_id": "greenco-fix-coding-ai",
        "name": "GreenCo Fix Coding AI",
        "role": "Static source review, runtime failure diagnosis, and governed repair handoff",
        "working_as": "Reviews source and runtime evidence, prepares repair recommendations and regression-test requirements, and hands approved implementation work to Program Creation AI.",
        "domain": "software",
        "version": "fix-coding-ai/0.2.0",
        "module_ref": "fix_coding_ai.py",
        "capabilities": ["code_diagnostics", "code_repair_proposal", "static_source_review", "program_creation_handoff"],
    },
    {
        "ai_id": "greenco-program-creation-ai",
        "name": "GreenCo Program Creation AI",
        "role": "Requirements planning and supervised program source generation",
        "working_as": "Turns approved briefs into structured plans and, with explicit provider and cost approval, generates reviewable source artifacts for Fix Coding AI validation.",
        "domain": "software",
        "version": "program-creation-ai/0.2.0",
        "module_ref": "program_creation_ai.py",
        "capabilities": ["requirements_analysis", "program_planning", "supervised_source_generation", "coding_ai_handoff"],
    },
    {
        "ai_id": "greenco-librarian",
        "name": "GreenCo AI Librarian",
        "role": "Knowledge research intake, coverage planning and approved-library indexing",
        "working_as": "Plans bounded subject research, checks knowledge coverage, and coordinates indexing of approved GreenCo reference material; arbitrary external source acquisition remains separately gated.",
        "domain": "knowledge",
        "version": "greenco-librarian/0.2.0",
        "module_ref": "librarian_orchestrator.py",
        "capabilities": ["research_task_intake", "knowledge_matrix_index", "knowledge_retrieval", "knowledge_coverage_checks"],
    },
    {
        "ai_id": "greenco-creator-agent",
        "name": "GreenCo Creator Agent",
        "role": "Requirements-to-design and parametric starter-model planning",
        "working_as": "Converts approved ideas and technical specifications into requirements, design plans and parametric starter models; vision-provider, external CAD integrations and physical plant actuation are not enabled.",
        "domain": "creator",
        "version": "greenco-creator-agent/0.1.0",
        "module_ref": "creator_agent.py",
        "capabilities": ["requirements_to_design", "parametric_starter_models", "workflow_automation_planning", "cad_automation_planning", "industrial_read_only_design"],
    },
    {
        "ai_id": "greenco-integration-deployment-ai",
        "name": "GreenCo Integration & Deployment AI",
        "role": "Component compatibility, release readiness, health evidence and rollback planning",
        "working_as": "Performs deterministic metadata validation and prepares evidence-backed release recommendations; production deployment remains human-approved and disconnected.",
        "domain": "engineering",
        "version": "integration-deployment-ai/0.1.0",
        "module_ref": "integration_deployment_ai.py",
        "capabilities": [
            "component_contract_validation", "release_manifest_validation",
            "dependency_audit_evidence_review", "migration_validation_evidence_review",
            "health_check_evidence_review", "rollback_plan_evidence_review",
        ],
    },
    {
        "ai_id": "greenco-video-evolution-ai",
        "name": "GreenCo Video Evolution AI",
        "role": "Video production planning and feedback-governed revision proposals",
        "working_as": "Builds video production briefs and bounded revision proposals from approved feedback; it does not render media, call paid providers, train models or publish content.",
        "domain": "video",
        "version": "greenco-video-evolution-ai/0.1.0",
        "module_ref": "video_evolution.py",
        "capabilities": ["video_request_detection", "production_brief_planning", "feedback_revision_proposals"],
    },
    {
        "ai_id": "greenco-clone-control",
        "name": "GreenCo Clone Control",
        "role": "Clone-only coordination, authority boundaries, routing and operating records",
        "working_as": "Owns Clone-scoped intake, work-order routing, safety boundaries, conflict resolution and verified handoffs without Master fallback.",
        "domain": "operations",
        "version": "greenco-clone-control/1.0.0",
        "module_ref": "greenco_clone_control.py",
        "capabilities": ["clone_only_coordination", "work_order_routing", "authority_boundaries", "operating_records"],
    },
    {
        "ai_id": "greenco-system-maintenance",
        "name": "GreenCo System Maintenance",
        "role": "Clone system maintenance, health and recovery coordination",
        "working_as": "Reviews Clone health evidence, coordinates bounded maintenance checks, records failures and prepares reversible recovery actions for owner approval.",
        "domain": "operations",
        "version": "greenco-system-maintenance/1.0.0",
        "module_ref": "greenco_system_maintenance.py",
        "capabilities": ["health_audit", "maintenance_planning", "recovery_coordination", "tester_synchronization"],
    },
    {
        "ai_id": "greenco-knowledge-research-worker",
        "name": "GreenCo Knowledge Research Worker",
        "role": "Bounded knowledge research and source evidence preparation",
        "working_as": "Runs approved research tasks, records source provenance and quality, and prepares candidate reference material for Librarian review before indexing.",
        "domain": "knowledge",
        "version": "greenco-knowledge-research-worker/1.0.0",
        "module_ref": "greenco_knowledge_research_worker.py",
        "capabilities": ["bounded_research", "source_quality_review", "provenance_capture", "librarian_handoff"],
    },
    {
        "ai_id": "greenco-coordinator-worker",
        "name": "GreenCo Coordinator Worker",
        "role": "Clone-scoped work-order execution and lease management",
        "working_as": "Claims only eligible Clone-scoped work orders, enforces dependencies and idempotency, and reports evidence-backed completion or blockers.",
        "domain": "operations",
        "version": "greenco-coordinator-worker/1.0.0",
        "module_ref": "coordinator_work_orders.py",
        "capabilities": ["work_order_claims", "dependency_checks", "idempotent_execution", "lease_recovery", "completion_evidence"],
    },
)
 

MASTER_BOUND_AI_IDS = frozenset({
    "greenco-master-concierge",
    "greenco-master-control",
    "greenco-coordination-ai",
})


def components_for_runtime():
    """Return only identities owned by the current runtime."""
    if greenco_runtime_identity.is_clone_runtime():
        from greenco_agent_communication import CLONE_WRITING_CAPABLE_IDS
        allowed = CLONE_WRITING_CAPABLE_IDS
    elif greenco_runtime_identity.is_master_runtime():
        allowed = MASTER_BOUND_AI_IDS
    else:
        return ()
    return tuple(item for item in CORE_AI_COMPONENTS if item["ai_id"] in allowed)


def register_core_components():
    """Seed only identities owned by the current runtime without cross-registration."""
    components = components_for_runtime()
    if not components:
        return {"registered": [], "new_entries": [], "excluded_count": len(CORE_AI_COMPONENTS),
                "status": "blocked_unknown_runtime"}
    ensure_schema()
    inserted = []
    with _database().connection() as conn:
        for item in components:
            row = conn.execute("""
                INSERT INTO greenco_ai_registry
                    (ai_id,name,role,working_as,domain,version,module_ref,capabilities,availability,availability_note)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s::jsonb,'unknown',
                        'Catalogued from repository code; runtime availability not yet verified.')
                ON CONFLICT (ai_id) DO NOTHING
                RETURNING ai_id
            """, (
                item["ai_id"], item["name"], item["role"], item["working_as"],
                item["domain"], item.get("version"), item["module_ref"], json.dumps(item["capabilities"]),
            )).fetchone()
            if row:
                conn.execute("""
                    INSERT INTO greenco_ai_registry_events
                        (ai_id,event_type,new_availability,note)
                    VALUES (%s,'created','unknown',
                            'Initial code inventory entry; runtime availability not yet verified.')
                """, (item["ai_id"],))
                inserted.append(item["ai_id"])
            else:
                # Refresh descriptive catalog fields only; preserve live reports and event history.
                conn.execute("""
                    UPDATE greenco_ai_registry
                    SET name=%s, role=%s, working_as=%s, domain=%s, version=%s,
                        module_ref=%s, capabilities=%s::jsonb, updated_at=NOW()
                    WHERE ai_id=%s
                """, (
                    item["name"], item["role"], item["working_as"], item["domain"],
                    item.get("version"), item["module_ref"], json.dumps(item["capabilities"]),
                    item["ai_id"],
                ))
    return {
        "registered": [item["ai_id"] for item in components],
        "new_entries": inserted,
        "excluded_count": len(CORE_AI_COMPONENTS) - len(components),
    }
