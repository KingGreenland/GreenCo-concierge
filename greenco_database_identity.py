"""Fail-closed Clone PostgreSQL identity verification.

The isolation flag is not sufficient by itself: every Clone connection must
also prove that PostgreSQL reports the configured dedicated database name.
"""
from __future__ import annotations

import os


class CloneDatabaseIdentityError(RuntimeError):
    """Raised when a Clone cannot prove it is connected to its own database."""


def require_clone_database_isolation() -> None:
    import greenco_runtime_identity
    if not greenco_runtime_identity.is_clone_runtime():
        return
    if os.environ.get("GREENCO_CLONE_MATRIX_ISOLATED", "").strip().lower() != "true":
        raise CloneDatabaseIdentityError(
            "Clone database isolation is not verified; all database connections are blocked."
        )
    if not os.environ.get("GREENCO_CLONE_DATABASE_NAME", "").strip():
        raise CloneDatabaseIdentityError(
            "GREENCO_CLONE_DATABASE_NAME is required before Clone database access is enabled."
        )


def verify_clone_database_connection(connection) -> str | None:
    """Verify current_database() before yielding any Clone database connection."""
    import greenco_runtime_identity
    if not greenco_runtime_identity.is_clone_runtime():
        return None
    require_clone_database_isolation()
    expected = os.environ.get("GREENCO_CLONE_DATABASE_NAME", "").strip()
    cursor = connection.execute("SELECT current_database() AS database_name")
    row = cursor.fetchone()
    if isinstance(row, dict):
        actual = row.get("database_name")
    elif row is not None:
        actual = row[0]
    else:
        actual = None
    if not isinstance(actual, str) or actual.strip() != expected:
        try:
            connection.close()
        finally:
            raise CloneDatabaseIdentityError(
                "Clone database identity mismatch; connection was closed before application queries."
            )
    return actual.strip()
