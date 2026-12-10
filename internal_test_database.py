"""Owner-gated read-only PostgreSQL acceptance probe for the evolution-test clone."""
from __future__ import annotations

import os

CLONE_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"


def run_read_only_acceptance(*, owner_approved: bool,
                             service_id: str | None = None,
                             service_name: str | None = None) -> dict:
    """Run bounded SELECT-only checks; never initializes schema or performs DDL/DML."""
    environment_verified = (
        service_id == CLONE_SERVICE_ID
        if service_id else service_name == "greenco-concierge-evolution-test"
    )
    if not owner_approved or not environment_verified:
        return {
            "status": "blocked", "reason": "owner_and_clone_gates_required",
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
            role = conn.execute("""
                SELECT rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls
                FROM pg_roles WHERE rolname = current_user
            """).fetchone()
            relations = conn.execute("""
                SELECT n.nspname AS schema_name, c.relname AS object_name,
                       c.relkind AS object_kind,
                       (c.relowner = (SELECT oid FROM pg_roles WHERE rolname = current_user)) AS is_owner,
                       CASE WHEN c.relkind = 'S'
                            THEN has_sequence_privilege(current_user, c.oid, 'SELECT')
                            ELSE has_table_privilege(current_user, c.oid, 'SELECT') END AS can_select,
                       CASE WHEN c.relkind = 'S'
                            THEN (has_sequence_privilege(current_user, c.oid, 'USAGE')
                                  OR has_sequence_privilege(current_user, c.oid, 'UPDATE'))
                            ELSE (has_table_privilege(current_user, c.oid, 'INSERT')
                                  OR has_table_privilege(current_user, c.oid, 'UPDATE')
                                  OR has_table_privilege(current_user, c.oid, 'DELETE')
                                  OR has_table_privilege(current_user, c.oid, 'TRUNCATE')
                                  OR has_table_privilege(current_user, c.oid, 'REFERENCES')
                                  OR has_table_privilege(current_user, c.oid, 'TRIGGER')) END AS can_write
                FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE c.relkind IN ('r','p','v','m','f','S')
                  AND n.nspname NOT IN ('pg_catalog','information_schema')
                  AND n.nspname NOT LIKE 'pg_toast%'
            """).fetchall()
            schemas = conn.execute("""
                SELECT n.nspname AS schema_name,
                       has_schema_privilege(current_user, n.oid, 'CREATE') AS can_create
                FROM pg_namespace n
                WHERE n.nspname NOT IN ('pg_catalog','information_schema')
                  AND n.nspname NOT LIKE 'pg_toast%'
            """).fetchall()
        present = {
            key: bool(objects.get(key))
            for key in (
                "operational_log", "agent_registry", "knowledge_documents",
                "knowledge_chunks", "librarian_audit", "librarian_catalog",
            )
        }
        missing = [key for key, value in present.items() if not value]
        role_flags = role or {}
        role_is_unprivileged = not any(bool(role_flags.get(key)) for key in (
            "rolsuper", "rolcreatedb", "rolcreaterole", "rolreplication", "rolbypassrls"
        ))
        visible = {
            (row["schema_name"], row["object_name"])
            for row in relations if row.get("can_select")
        }
        extra_select = visible - database.MATRIX_READ_TABLES
        missing_matrix_select = database.MATRIX_READ_TABLES - visible
        writable = [row for row in relations if row.get("can_write")]
        owned = [row for row in relations if row.get("is_owner")]
        schema_create = [row for row in schemas if row.get("can_create")]
        matrix_reader_role_safe = bool(
            role_is_unprivileged and not extra_select and not missing_matrix_select
            and not writable and not owned and not schema_create
        )
        return {
            "status": "passed" if connection and connection.get("connection_ok") == 1 and not missing else "inconclusive",
            "reason": "read_only_checks_completed" if not missing else "required_audit_tables_missing",
            "connection_ok": bool(connection and connection.get("connection_ok") == 1),
            "required_audit_tables": present,
            "missing_tables": missing,
            "current_database_role_unprivileged": role_is_unprivileged,
            "matrix_reader_role_safe": matrix_reader_role_safe,
            "matrix_select_table_count": len(visible),
            "matrix_extra_select_tables": sorted(f"{schema}.{table}" for schema, table in extra_select),
            "matrix_missing_select_tables": sorted(f"{schema}.{table}" for schema, table in missing_matrix_select),
            "matrix_writable_object_count": len(writable),
            "matrix_owned_object_count": len(owned),
            "matrix_schema_create_count": len(schema_create),
            "queries_executed": 5,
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
