#!/usr/bin/env python3
"""Explicit bootstrap for GreenCo Language AI reference resources.

Run against the intended development PostgreSQL database:
    DATABASE_URL='...' python scripts/bootstrap_language_resources.py

This stores Webster as searchable corpus chunks, slang as separate unreviewed
records, and the compact language-ID model as a database binary artifact.
It does not install translation models or train model weights.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timezone
from typing import Any

MAX_WEBSTER = 45 * 1024 * 1024
MAX_SLANG = 8 * 1024 * 1024
MAX_MODEL = 3 * 1024 * 1024
CHUNK_SIZE = 7000

SOURCES = {
    "webster": {
        "id": "webster_1913_gutenberg_29765",
        "title": "Webster's Unabridged Dictionary (1913-era text)",
        "url": "https://www.gutenberg.org/cache/epub/29765/pg29765.txt",
        "page": "https://www.gutenberg.org/ebooks/29765",
        "kind": "dictionary_corpus",
        "license": "Public domain in the United States; retain Project Gutenberg notices",
    },
    "slang": {
        "id": "slanglane_open_reference_2026",
        "title": "SlangLane Open Reference Dataset",
        "url": "https://slanglane.com/api/dataset.jsonl",
        "page": "https://slanglane.com/data",
        "kind": "slang_lexicon",
        "license": "CC BY 4.0 as stated by publisher; attribution required",
    },
    "lid": {
        "id": "fasttext_lid_176_ftz",
        "title": "fastText lid.176.ftz compact language identifier",
        "url": "https://dl.fbaipublicfiles.com/fasttext/supervised-models/lid.176.ftz",
        "page": "https://fasttext.cc/docs/en/language-identification",
        "kind": "language_identifier_model",
        "license": "CC BY-SA 3.0",
    },
}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch(url: str, limit: int) -> bytes:
    req = urllib.request.Request(
        url, headers={"User-Agent": "GreenCo-LanguageAI/0.1 resource-ingestion"}
    )
    with urllib.request.urlopen(req, timeout=45) as response:
        declared = response.headers.get("Content-Length")
        if declared and int(declared) > limit:
            raise ValueError("Resource exceeds configured download limit")
        data = response.read(limit + 1)
    if not data or len(data) > limit:
        raise ValueError("Empty download or configured download limit exceeded")
    if data[:100].lstrip().lower().startswith((b"<!doctype", b"<html")):
        raise ValueError("Source returned an HTML error page, not the expected artifact")
    return data


def split_chunks(text: str, limit: int = CHUNK_SIZE) -> list[str]:
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    output: list[str] = []
    current = ""
    for paragraph in paragraphs:
        while len(paragraph) > limit:
            if current:
                output.append(current)
                current = ""
            output.append(paragraph[:limit])
            paragraph = paragraph[limit:]
        candidate = (current + "\n\n" + paragraph).strip() if current else paragraph
        if len(candidate) > limit and current:
            output.append(current)
            current = paragraph
        else:
            current = candidate
    if current:
        output.append(current)
    return output


def normalize_slang(item: dict[str, Any]) -> dict[str, str] | None:
    term = item.get("term") or item.get("name") or item.get("slug") or item.get("word")
    definition = item.get("summary") or item.get("definition") or item.get("description") or item.get("meaning")
    if not isinstance(term, str) or not term.strip():
        return None
    if not isinstance(definition, str) or not definition.strip():
        return None
    aliases = item.get("aliases", [])
    if not isinstance(aliases, list):
        aliases = []
    return {
        "term": term.strip()[:240],
        "definition": definition.strip()[:6000],
        "aliases": json.dumps([str(x)[:240] for x in aliases[:100]], ensure_ascii=False),
        "category": str(item.get("category") or "")[:120],
        "register": str(item.get("register") or "")[:120],
        "maturity": str(item.get("maturity") or "")[:80],
        "region": str(item.get("region") or item.get("regions") or "")[:240],
        "checked_date": str(item.get("checked_date") or "")[:40],
        "source_record": json.dumps(item, ensure_ascii=False)[:12000],
    }


def parse_slang(data: bytes) -> list[dict[str, str]]:
    records = []
    for line in data.decode("utf-8-sig").splitlines():
        if not line.strip():
            continue
        value = json.loads(line)
        if isinstance(value, dict):
            normalized = normalize_slang(value)
            if normalized:
                records.append(normalized)
    return records


def database():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is required; no database changes were made")
    import psycopg
    return psycopg.connect(url, connect_timeout=10)


def create_schema(conn) -> None:
    sql = [
        """CREATE TABLE IF NOT EXISTS language_resource_registry (
        resource_id TEXT PRIMARY KEY, title TEXT NOT NULL, resource_kind TEXT NOT NULL,
        source_url TEXT NOT NULL, source_page TEXT NOT NULL, license TEXT NOT NULL,
        sha256 TEXT NOT NULL, byte_count BIGINT NOT NULL, record_count BIGINT NOT NULL DEFAULT 0,
        imported_at TIMESTAMPTZ NOT NULL, status TEXT NOT NULL, notes TEXT NOT NULL DEFAULT '')""",
        """CREATE TABLE IF NOT EXISTS language_corpus_chunks (
        resource_id TEXT NOT NULL REFERENCES language_resource_registry(resource_id) ON DELETE CASCADE,
        chunk_index INTEGER NOT NULL, content TEXT NOT NULL,
        PRIMARY KEY(resource_id, chunk_index))""",
        """CREATE INDEX IF NOT EXISTS language_corpus_chunks_search_idx
        ON language_corpus_chunks USING GIN(to_tsvector('english', content))""",
        """CREATE TABLE IF NOT EXISTS language_slang_entries (
        resource_id TEXT NOT NULL REFERENCES language_resource_registry(resource_id) ON DELETE CASCADE,
        term_key TEXT NOT NULL, term TEXT NOT NULL, definition TEXT NOT NULL,
        aliases JSONB NOT NULL DEFAULT '[]'::jsonb, category TEXT NOT NULL DEFAULT '',
        register_label TEXT NOT NULL DEFAULT '', maturity TEXT NOT NULL DEFAULT '',
        region TEXT NOT NULL DEFAULT '', checked_date TEXT NOT NULL DEFAULT '',
        source_record JSONB NOT NULL DEFAULT '{}'::jsonb,
        review_status TEXT NOT NULL DEFAULT 'unreviewed',
        PRIMARY KEY(resource_id, term_key))""",
        """CREATE INDEX IF NOT EXISTS language_slang_entries_term_idx
        ON language_slang_entries(lower(term))""",
        """CREATE TABLE IF NOT EXISTS language_model_artifacts (
        resource_id TEXT PRIMARY KEY REFERENCES language_resource_registry(resource_id) ON DELETE CASCADE,
        model_format TEXT NOT NULL, artifact BYTEA NOT NULL, sha256 TEXT NOT NULL,
        language_count INTEGER NOT NULL, license TEXT NOT NULL)""",
    ]
    with conn.cursor() as cur:
        for statement in sql:
            cur.execute(statement)
    conn.commit()


def register(conn, source: dict[str, str], data: bytes, count: int, status: str, notes: str) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """INSERT INTO language_resource_registry
            (resource_id,title,resource_kind,source_url,source_page,license,sha256,
             byte_count,record_count,imported_at,status,notes)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT(resource_id) DO UPDATE SET title=EXCLUDED.title,
             source_url=EXCLUDED.source_url, source_page=EXCLUDED.source_page,
             license=EXCLUDED.license, sha256=EXCLUDED.sha256, byte_count=EXCLUDED.byte_count,
             record_count=EXCLUDED.record_count, imported_at=EXCLUDED.imported_at,
             status=EXCLUDED.status, notes=EXCLUDED.notes""",
            (source["id"], source["title"], source["kind"], source["url"], source["page"],
             source["license"], digest(data), len(data), count, datetime.now(timezone.utc),
             status, notes),
        )


def ingest_webster(conn, data: bytes) -> int:
    source = SOURCES["webster"]
    chunks = split_chunks(data.decode("utf-8-sig", errors="replace"))
    register(conn, source, data, len(chunks), "importing",
             "Historical searchable corpus; source text stored as chunks, not modern normalized headword records.")
    with conn.cursor() as cur:
        cur.execute("DELETE FROM language_corpus_chunks WHERE resource_id=%s", (source["id"],))
        for index, chunk in enumerate(chunks):
            cur.execute(
                "INSERT INTO language_corpus_chunks(resource_id,chunk_index,content) VALUES (%s,%s,%s)",
                (source["id"], index, chunk),
            )
    register(conn, source, data, len(chunks), "imported",
             "Historical searchable corpus; source text stored as chunks, not modern normalized headword records.")
    conn.commit()
    return len(chunks)


def ingest_slang(conn, data: bytes) -> int:
    source = SOURCES["slang"]
    entries = parse_slang(data)
    register(conn, source, data, len(entries), "importing",
             "Publisher-stated CC BY 4.0 corpus; all slang entries remain unreviewed and contextual.")
    with conn.cursor() as cur:
        cur.execute("DELETE FROM language_slang_entries WHERE resource_id=%s", (source["id"],))
        for entry in entries:
            key = re.sub(r"\s+", " ", entry["term"].casefold()).strip()
            cur.execute(
                """INSERT INTO language_slang_entries
                (resource_id,term_key,term,definition,aliases,category,register_label,
                 maturity,region,checked_date,source_record,review_status)
                VALUES (%s,%s,%s,%s,%s::jsonb,%s,%s,%s,%s,%s,%s::jsonb,'unreviewed')""",
                (source["id"], key, entry["term"], entry["definition"], entry["aliases"],
                 entry["category"], entry["register"], entry["maturity"], entry["region"],
                 entry["checked_date"], entry["source_record"]),
            )
    register(conn, source, data, len(entries), "imported_unreviewed",
             "Publisher-stated CC BY 4.0 corpus; all slang entries remain unreviewed and contextual.")
    conn.commit()
    return len(entries)


def ingest_lid(conn, data: bytes) -> str:
    source = SOURCES["lid"]
    checksum = digest(data)
    register(conn, source, data, 1, "importing",
             "Compact 176-language identification model. It detects language; it does not translate.")
    with conn.cursor() as cur:
        cur.execute(
            """INSERT INTO language_model_artifacts
            (resource_id,model_format,artifact,sha256,language_count,license)
            VALUES (%s,'fasttext-ftz',%s,%s,176,%s)
            ON CONFLICT(resource_id) DO UPDATE SET artifact=EXCLUDED.artifact,
            sha256=EXCLUDED.sha256, language_count=EXCLUDED.language_count,
            license=EXCLUDED.license""",
            (source["id"], data, checksum, source["license"]),
        )
    register(conn, source, data, 1, "imported",
             "Compact 176-language identification model. It detects language; it does not translate.")
    conn.commit()
    return checksum


def main() -> int:
    print("Downloading Webster, slang reference data and compact language identifier...")
    webster = fetch(SOURCES["webster"]["url"], MAX_WEBSTER)
    slang = fetch(SOURCES["slang"]["url"], MAX_SLANG)
    model = fetch(SOURCES["lid"]["url"], MAX_MODEL)
    print(f"Downloaded {len(webster):,} + {len(slang):,} + {len(model):,} bytes.")
    conn = database()
    try:
        create_schema(conn)
        chunks = ingest_webster(conn, webster)
        slang_count = ingest_slang(conn, slang)
        model_hash = ingest_lid(conn, model)
    finally:
        conn.close()
    print(json.dumps({
        "status": "imported",
        "webster_searchable_chunks": chunks,
        "slang_entries_unreviewed": slang_count,
        "language_identifier": "fastText lid.176.ftz",
        "language_identifier_sha256": model_hash,
        "translation_engine": "not installed",
        "paid_services_or_model_training": False
    }, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"Language resource bootstrap failed: {error}", file=sys.stderr)
        raise
