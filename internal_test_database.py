"""Owner-gated read-only PostgreSQL acceptance probe for the evolution-test clone."""
from __future__ import annotations

import os

import greenco_runtime_identity

CLONE_SERVICE_ID = greenco_runtime_identity.logical_service_id()


def run_read_only_acceptance(*, owner_approved: bool,
                             service_id: str | None = None,
                             service_name: str | None = None) -> dict:
    """Run bounded SELECT-only checks; never initializes schema or performs DDL/DML."""
    environment_verified = (
        greenco_runtime_identity.is_clone_runtime()
        and (not service_id or service_id == greenco_runtime_identity.logical_service_id())
    )
    if not owner_approved or not environment_verified:
        return {
            "status": "blocked", "reason": "owner_and_clone_gates_required",
            "database_queries_performed": False, "writes_performed": False,
            "matrix_changed": False,
        }
    if os.environ.get("GREENCO_CLONE_MATRIX_ISOLATED", "").strip().lower() != "true":
        return {
            "status": "blocked", "reason": "clone_database_isolation_not_verified",
            "database_queries_performed": False, "writes_performed": False,
            "matrix_changed": False,
        }
    if not os.environ.get("DATABASE_URL", "").strip():
        return {
            "status": "blocked", "reason": "database_url_not_configured",
            "database_queries_performed": False, "writes_performed": False,
            "matrix_changed": False,
        }

    import database
    try:
        with database.read_only_connection() as conn:
            connection = conn.execute("SELECT 1 AS connection_ok").fetchone()
            objects = conn.execute(
                """
                SELECT
                    to_regclass('public.greenco_operational_events')::text AS operational_log,
                    to_regclass('public.greenco_ai_registry')::text AS agent_registry,
                    to_regclass('public.knowledge_documents')::text AS knowledge_documents,
                    to_regclass('public.knowledge_chunks')::text AS knowledge_chunks,
                    to_regclass('public.knowledge_access_audit')::text AS librarian_audit,
                    to_regclass('public.knowledge_catalog_nodes')::text AS librarian_catalog
                """
            ).fetchone()
        present = {
            key: bool(objects.get(key))
            for key in (
                "operational_log", "agent_registry", "knowledge_documents",
                "knowledge_chunks", "librarian_audit", "librarian_catalog",
            )
        }
        missing = [key for key, value in present.items() if not value]
        return {
            "status": "passed" if connection and connection.get("connection_ok") == 1 and not missing else "inconclusive",
            "reason": "read_only_checks_completed" if not missing else "required_audit_tables_missing",
            "connection_ok": bool(connection and connection.get("connection_ok") == 1),
            "required_audit_tables": present,
            "missing_tables": missing,
            "queries_executed": 2,
            "database_queries_performed": True,
            "writes_performed": False,
            "ddl_performed": False,
            "matrix_changed": False,
        }
    except Exception as exc:
        return {
            "status": "failed",
            "reason": "read_only_database_connection_or_query_failed",
            "error_type": type(exc).__name__,
            "database_queries_performed": True,
            "writes_performed": False,
            "ddl_performed": False,
            "matrix_changed": False,
        }
