"""Tenant-scoped project research source registry and provider throttling."""
from __future__ import annotations

import json
import math
import uuid
from datetime import datetime, timezone

import database
import research_connectors


class ResearchRateLimit(RuntimeError):
    code = "research_rate_limited"

    def __init__(self, retry_after):
        super().__init__("This research provider is being used frequently. Wait before searching again.")
        self.retry_after = max(1, int(retry_after))


def initialize():
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_project_sources (
                source_id UUID PRIMARY KEY,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                project_id UUID NOT NULL REFERENCES member_projects(project_id) ON DELETE CASCADE,
                provider_id VARCHAR(32) NOT NULL,
                external_id VARCHAR(300) NOT NULL,
                title VARCHAR(500) NOT NULL,
                authors JSONB NOT NULL DEFAULT '[]'::jsonb,
                publisher VARCHAR(200) NOT NULL DEFAULT '',
                published_at VARCHAR(40) NOT NULL DEFAULT '',
                doi VARCHAR(255) NOT NULL DEFAULT '',
                source_url VARCHAR(2048) NOT NULL,
                license_url VARCHAR(2048) NOT NULL DEFAULT '',
                license_name VARCHAR(120) NOT NULL DEFAULT '',
                rights_status VARCHAR(48) NOT NULL DEFAULT 'unknown_rights',
                abstract_excerpt VARCHAR(600) NOT NULL DEFAULT '',
                citation_label VARCHAR(900) NOT NULL DEFAULT '',
                source_hash CHAR(64) NOT NULL,
                status VARCHAR(16) NOT NULL DEFAULT 'candidate'
                    CHECK (status IN ('candidate', 'selected')),
                retrieved_at TIMESTAMPTZ NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                UNIQUE(member_id, project_id, provider_id, external_id)
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS member_project_sources_owner_idx ON member_project_sources(member_id, project_id, status, created_at DESC)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS research_provider_throttle (
                provider_id VARCHAR(32) PRIMARY KEY,
                last_requested_at TIMESTAMPTZ NOT NULL DEFAULT '1970-01-01T00:00:00Z',
                in_flight BOOLEAN NOT NULL DEFAULT FALSE,
                lease_expires_at TIMESTAMPTZ
            )
        """)
        conn.execute("ALTER TABLE research_provider_throttle ADD COLUMN IF NOT EXISTS in_flight BOOLEAN NOT NULL DEFAULT FALSE")
        conn.execute("ALTER TABLE research_provider_throttle ADD COLUMN IF NOT EXISTS lease_expires_at TIMESTAMPTZ")


def _owned_project(conn, member_id, project_id, lock=False):
    suffix = " FOR UPDATE" if lock else ""
    return conn.execute("""
        SELECT project_id FROM member_projects
        WHERE member_id=%s::uuid AND project_id=%s::uuid
    """ + suffix, (member_id, project_id)).fetchone()


def _acquire_provider_slot(provider_id):
    provider = research_connectors.PROVIDERS.get(provider_id)
    if provider is None:
        raise ValueError("Choose a supported research provider.")
    minimum = float(provider["minimum_interval_seconds"])
    now = datetime.now(timezone.utc)
    with database.connection() as conn:
        conn.execute("""
            INSERT INTO research_provider_throttle(provider_id)
            VALUES (%s) ON CONFLICT (provider_id) DO NOTHING
        """, (provider_id,))
        row = conn.execute("""
            SELECT last_requested_at FROM research_provider_throttle
            WHERE provider_id=%s FOR UPDATE
        """, (provider_id,)).fetchone()
        last = row["last_requested_at"]
        elapsed = (now - last).total_seconds()
        lease = row.get("lease_expires_at")
        if row.get("in_flight") and lease and lease > now:
            raise ResearchRateLimit(math.ceil((lease - now).total_seconds()))
        if elapsed < minimum:
            raise ResearchRateLimit(math.ceil(minimum - elapsed))
        conn.execute("""
            UPDATE research_provider_throttle
            SET last_requested_at=%s, in_flight=TRUE, lease_expires_at=%s
            WHERE provider_id=%s
        """, (now, now.replace(microsecond=0) + __import__("datetime").timedelta(seconds=30), provider_id))


def _release_provider_slot(provider_id):
    with database.connection() as conn:
        conn.execute("""
            UPDATE research_provider_throttle
            SET in_flight=FALSE, lease_expires_at=NULL
            WHERE provider_id=%s
        """, (provider_id,))


def _source_dict(row):
    if row is None:
        return None
    result = dict(row)
    for key in ("source_id", "project_id", "member_id"):
        if key in result:
            result[key] = str(result[key])
    if isinstance(result.get("authors"), str):
        try:
            result["authors"] = json.loads(result["authors"])
        except json.JSONDecodeError:
            result["authors"] = []
    return result


def search_project_sources(member_id, project_id, provider_id, query, limit=5):
    try:
        project_id = str(uuid.UUID(str(project_id)))
        member_id = str(uuid.UUID(str(member_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("The project or member reference is invalid.") from exc
    initialize()
    with database.connection() as conn:
        if _owned_project(conn, member_id, project_id) is None:
            return None
    _acquire_provider_slot(provider_id)
    try:
        results = research_connectors.search(provider_id, query, limit)
    finally:
        _release_provider_slot(provider_id)
    stored = []
    with database.connection() as conn:
        if _owned_project(conn, member_id, project_id, lock=True) is None:
            return None
        for source in results:
            row = conn.execute("""
                INSERT INTO member_project_sources(
                    source_id, member_id, project_id, provider_id, external_id, title,
                    authors, publisher, published_at, doi, source_url, license_url,
                    license_name, rights_status, abstract_excerpt, citation_label,
                    source_hash, status, retrieved_at
                ) VALUES (
                    %s::uuid, %s::uuid, %s::uuid, %s, %s, %s, %s::jsonb, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s, 'candidate', %s::timestamptz
                )
                ON CONFLICT(member_id, project_id, provider_id, external_id)
                DO UPDATE SET
                    title=EXCLUDED.title, authors=EXCLUDED.authors,
                    publisher=EXCLUDED.publisher, published_at=EXCLUDED.published_at,
                    doi=EXCLUDED.doi, source_url=EXCLUDED.source_url,
                    license_url=EXCLUDED.license_url, license_name=EXCLUDED.license_name,
                    rights_status=EXCLUDED.rights_status,
                    abstract_excerpt=EXCLUDED.abstract_excerpt,
                    citation_label=EXCLUDED.citation_label,
                    source_hash=EXCLUDED.source_hash, retrieved_at=EXCLUDED.retrieved_at
                RETURNING source_id, member_id, project_id, provider_id, external_id, title,
                    authors, publisher, published_at, doi, source_url, license_url,
                    license_name, rights_status, abstract_excerpt, citation_label,
                    source_hash, status, retrieved_at, created_at
            """, (
                uuid.uuid4(), member_id, project_id, source["provider_id"], source["external_id"],
                source["title"], json.dumps(source["authors"]), source["publisher"],
                source["published_at"], source["doi"], source["source_url"], source["license_url"],
                source.get("license_name", ""), source["rights_status"], source["abstract_excerpt"],
                source["citation_label"], source["source_hash"], source["retrieved_at"],
            )).fetchone()
            stored.append(_source_dict(row))
        conn.execute("""
            INSERT INTO member_project_events(project_id, member_id, event_type, note)
            VALUES (%s::uuid, %s::uuid, 'research_search', %s)
        """, (project_id, member_id, "Research metadata search completed using " + provider_id))
    return stored


def list_project_sources(member_id, project_id):
    try:
        project_id = str(uuid.UUID(str(project_id)))
        member_id = str(uuid.UUID(str(member_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("The project or member reference is invalid.") from exc
    initialize()
    with database.connection() as conn:
        if _owned_project(conn, member_id, project_id) is None:
            return None
        rows = conn.execute("""
            SELECT source_id, member_id, project_id, provider_id, external_id, title,
                   authors, publisher, published_at, doi, source_url, license_url,
                   license_name, rights_status, abstract_excerpt, citation_label,
                   source_hash, status, retrieved_at, created_at
            FROM member_project_sources
            WHERE member_id=%s::uuid AND project_id=%s::uuid
            ORDER BY CASE status WHEN 'selected' THEN 0 ELSE 1 END, created_at DESC
        """, (member_id, project_id)).fetchall()
    return [_source_dict(row) for row in rows]


def select_project_source(member_id, project_id, source_id, selected=True):
    if not isinstance(selected, bool):
        raise ValueError("A source selection must be true or false.")
    try:
        project_id = str(uuid.UUID(str(project_id)))
        member_id = str(uuid.UUID(str(member_id)))
        source_id = str(uuid.UUID(str(source_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("The project or source reference is invalid.") from exc
    initialize()
    status = "selected" if selected else "candidate"
    with database.connection() as conn:
        row = conn.execute("""
            UPDATE member_project_sources SET status=%s
            WHERE member_id=%s::uuid AND project_id=%s::uuid AND source_id=%s::uuid
            RETURNING title
        """, (status, member_id, project_id, source_id)).fetchone()
        if row is None:
            return False
        conn.execute("""
            INSERT INTO member_project_events(project_id, member_id, event_type, note)
            VALUES (%s::uuid, %s::uuid, %s, %s)
        """, (
            project_id, member_id,
            "research_source_selected" if selected else "research_source_unselected",
            ("Selected research source: " if selected else "Unselected research source: ") + row["title"][:300],
        ))
    return True


def delete_project_source(member_id, project_id, source_id):
    try:
        project_id = str(uuid.UUID(str(project_id)))
        member_id = str(uuid.UUID(str(member_id)))
        source_id = str(uuid.UUID(str(source_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("The project or source reference is invalid.") from exc
    initialize()
    with database.connection() as conn:
        row = conn.execute("""
            DELETE FROM member_project_sources
            WHERE member_id=%s::uuid AND project_id=%s::uuid AND source_id=%s::uuid
            RETURNING title
        """, (member_id, project_id, source_id)).fetchone()
        if row is None:
            return False
        conn.execute("""
            INSERT INTO member_project_events(project_id, member_id, event_type, note)
            VALUES (%s::uuid, %s::uuid, 'research_source_removed', %s)
        """, (project_id, member_id, "Removed research source: " + row["title"][:300]))
    return True


def selected_source_context(member_id, project_id):
    """Return selected citation metadata for future consent-gated research-agent use."""
    sources = list_project_sources(member_id, project_id)
    if sources is None:
        return None
    return [
        {
            "citation": source["citation_label"],
            "url": source["source_url"],
            "publisher": source["publisher"],
            "published_at": source["published_at"],
            "rights_status": source["rights_status"],
            "abstract_excerpt": source["abstract_excerpt"],
            "untrusted_source_data": True,
        }
        for source in sources if source["status"] == "selected"
    ]


def capability_status():
    return {
        **research_connectors.capability_status(),
        "private_project_source_storage": bool(database.database_url()),
        "full_text_ingestion": False,
        "selected_sources_are_untrusted": True,
        "external_search_credentials_required": False,
    }
