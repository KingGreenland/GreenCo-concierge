#!/usr/bin/env python3
"""Import language resources into GreenCo's existing shared Knowledge Matrix.

Run only in the isolated development runtime with its existing DATABASE_URL:
    python scripts/bootstrap_language_resources.py

Webster is ingested as ordinary, provenance-linked matrix documents/chunks.
SlangLane is downloaded and staged inside the matrix but remains pending human
source/quality review, so it is not searchable by agents yet. The fastText
binary is stored as a versioned model artifact linked to a matrix source.
No second database, paid API, model training, or production deployment is used.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone
from typing import Any

import greenco_knowledge_matrix as matrix

MAX_WEBSTER = 45 * 1024 * 1024
MAX_SLANG = 8 * 1024 * 1024
MAX_MODEL = 3 * 1024 * 1024
MAX_MATRIX_DOCUMENT_CHARS = 1_400_000
USER_AGENT = "GreenCo-LanguageAI/0.2 shared-knowledge-matrix-import"

SOURCES = {
    "webster": {
        "id": "webster_1913_gutenberg_29765",
        "title": "Webster's Unabridged Dictionary (1913-era text)",
        "url": "https://www.gutenberg.org/cache/epub/29765/pg29765.txt",
        "page": "https://www.gutenberg.org/ebooks/29765",
        "publisher": "Project Gutenberg",
        "kind": "dictionary_corpus",
        "license": "Public domain in the United States; retain Project Gutenberg notices and verify jurisdiction before redistribution.",
    },
    "slang": {
        "id": "slanglane_open_reference_2026",
        "title": "SlangLane Open Reference Dataset",
        "url": "https://slanglane.com/api/dataset.jsonl",
        "page": "https://slanglane.com/data",
        "publisher": "SlangLane",
        "kind": "slang_lexicon",
        "license": "Publisher-stated CC BY 4.0; attribution and release metadata must be retained.",
    },
    "lid": {
        "id": "fasttext_lid_176_ftz",
        "title": "fastText lid.176.ftz compact language identifier",
        "url": "https://dl.fbaipublicfiles.com/fasttext/supervised-models/lid.176.ftz",
        "page": "https://fasttext.cc/docs/en/language-identification",
        "publisher": "fastText / Facebook Research",
        "kind": "language_identifier_model",
        "license": "Creative Commons Attribution-ShareAlike 3.0 Unported (CC BY-SA 3.0).",
    },
}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch(url: str, limit: int) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        declared = response.headers.get("Content-Length")
        if declared and int(declared) > limit:
            raise ValueError("Resource exceeds configured download limit")
        data = response.read(limit + 1)
    if not data or len(data) > limit:
        raise ValueError("Empty download or configured download limit exceeded")
    if data[:200].lstrip().lower().startswith((b"<!doctype", b"<html")):
        raise ValueError("Source returned an HTML error page, not the expected resource")
    return data


def split_documents(content: str, limit: int = MAX_MATRIX_DOCUMENT_CHARS) -> list[str]:
    """Split a large source into matrix-sized documents without dropping text."""
    if not content:
        return []
    if limit < 1000 or limit > matrix.MAX_DOCUMENT_CHARS:
        raise ValueError("Document split limit is outside Knowledge Matrix limits")
    output: list[str] = []
    start = 0
    while start < len(content):
        end = min(start + limit, len(content))
        if end < len(content):
            boundary = content.rfind("\n", start + limit // 2, end)
            if boundary > start:
                end = boundary + 1
        if end <= start:
            raise ValueError("Unable to make forward progress while splitting source")
        output.append(content[start:end])
        start = end
    if "".join(output) != content:
        raise AssertionError("Document splitting did not preserve the source text")
    return output


def normalize_slang(item: dict[str, Any]) -> dict[str, Any] | None:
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
        "aliases": [str(value)[:240] for value in aliases[:100]],
        "category": str(item.get("category") or "")[:120],
        "register": str(item.get("register") or "")[:120],
        "maturity": str(item.get("maturity") or "")[:80],
        "region": str(item.get("region") or item.get("regions") or "")[:240],
        "checked_date": str(item.get("checked_date") or "")[:40],
    }


def parse_slang(data: bytes) -> list[dict[str, Any]]:
    records = []
    for line_number, line in enumerate(data.decode("utf-8-sig").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError(f"Slang JSONL is malformed on line {line_number}") from error
        if not isinstance(value, dict):
            raise ValueError(f"Slang JSONL line {line_number} is not an object")
        normalized = normalize_slang(value)
        if normalized:
            records.append(normalized)
    if not records:
        raise ValueError("Slang dataset contained no usable dictionary entries")
    return records


def source_version(data: bytes) -> str:
    return "sha256:" + digest(data)[:20]


def register_matrix_source(key: str, data: bytes, *, review_status: str,
                           license_status: str, extra: dict[str, Any] | None = None) -> dict:
    source = SOURCES[key]
    metadata = {
        "resource_id": source["id"],
        "resource_kind": source["kind"],
        "sha256": digest(data),
        "byte_count": len(data),
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "ingestion_pipeline": "greenco-language-matrix-bootstrap/0.2",
        **(extra or {}),
    }
    return matrix.register_source(
        canonical_url=source["url"],
        title=source["title"],
        publisher=source["publisher"],
        source_type=source["kind"],
        authority_level="community" if key == "slang" else "secondary",
        version_label=source_version(data),
        license_status=license_status,
        review_status=review_status,
        metadata=metadata,
    )


def ensure_matrix_resource_tables() -> None:
    """Add resource-specific artifact/staging tables inside the shared matrix DB."""
    matrix.ensure_schema()
    with matrix.database.connection() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS knowledge_model_artifacts (
                source_id UUID PRIMARY KEY REFERENCES knowledge_sources(source_id) ON DELETE RESTRICT,
                model_format VARCHAR(80) NOT NULL,
                artifact BYTEA NOT NULL,
                sha256 CHAR(64) NOT NULL,
                language_count INTEGER NOT NULL,
                license_text TEXT NOT NULL,
                metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS knowledge_resource_staging (
                source_id UUID PRIMARY KEY REFERENCES knowledge_sources(source_id) ON DELETE RESTRICT,
                resource_format VARCHAR(80) NOT NULL,
                raw_content BYTEA NOT NULL,
                content_sha256 CHAR(64) NOT NULL,
                record_count INTEGER NOT NULL DEFAULT 0,
                review_state VARCHAR(24) NOT NULL DEFAULT 'awaiting_review'
                    CHECK (review_state IN ('awaiting_review','approved','rejected')),
                metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )"""
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS knowledge_resource_staging_review_idx ON knowledge_resource_staging(review_state, created_at)"
        )


def ingest_webster(data: bytes) -> dict[str, Any]:
    text = data.decode("utf-8-sig")
    pieces = split_documents(text)
    source = register_matrix_source(
        "webster", data, review_status="approved", license_status="public_domain",
        extra={"historical_reference": True, "jurisdiction_note": "Public domain in the United States; verify before redistribution elsewhere."},
    )
    documents = []
    for index, piece in enumerate(pieces):
        result = matrix.ingest_document(
            source["source_id"], piece,
            title=f"{SOURCES['webster']['title']} — segment {index + 1}",
            language_code="en",
            metadata={
                "resource_id": SOURCES["webster"]["id"],
                "segment_index": index,
                "segment_count": len(pieces),
                "source_sha256": digest(data),
                "historical_reference": True,
            },
        )
        documents.append(result)
    return {
        "source_id": source["source_id"],
        "documents": len(documents),
        "chunks": sum(item["chunks_added"] for item in documents),
        "characters": len(text),
        "sha256": digest(data),
    }


def stage_slang(data: bytes) -> dict[str, Any]:
    entries = parse_slang(data)
    source = register_matrix_source(
        "slang", data, review_status="pending", license_status="approved_storage",
        extra={
            "publisher_stated_license": "CC BY 4.0",
            "release": "daily-2026-12-05",
            "entry_count": len(entries),
            "review_required": True,
            "attribution": "SlangLane — Internet English, decoded. Summary dataset, release daily-2026-12-05. CC BY 4.0. https://slanglane.com",
        },
    )
    with matrix.database.connection() as conn:
        conn.execute(
            """INSERT INTO knowledge_resource_staging
               (source_id,resource_format,raw_content,content_sha256,record_count,
                review_state,metadata)
               VALUES (%s::uuid,'jsonl',%s,%s,%s,'awaiting_review',%s::jsonb)
               ON CONFLICT(source_id) DO UPDATE SET
                 raw_content=EXCLUDED.raw_content,
                 content_sha256=EXCLUDED.content_sha256,
                 record_count=EXCLUDED.record_count,
                 review_state='awaiting_review',
                 metadata=EXCLUDED.metadata,
                 updated_at=NOW()""",
            (
                source["source_id"], data, digest(data), len(entries),
                json.dumps({
                    "resource_id": SOURCES["slang"]["id"],
                    "publisher_stated_license": "CC BY 4.0",
                    "release": "daily-2026-12-05",
                    "entry_count": len(entries),
                    "attribution": "SlangLane — Internet English, decoded. Summary dataset, release daily-2026-12-05. CC BY 4.0. https://slanglane.com",
                }),
            ),
        )
    return {
        "source_id": source["source_id"],
        "entries_validated": len(entries),
        "review_state": "awaiting_review",
        "searchable_by_agents": False,
        "sha256": digest(data),
    }


def ingest_language_identifier(data: bytes) -> dict[str, Any]:
    checksum = digest(data)
    source = register_matrix_source(
        "lid", data, review_status="approved", license_status="approved_storage",
        extra={"language_count": 176, "model_format": "fasttext-ftz"},
    )
    with matrix.database.connection() as conn:
        conn.execute(
            """INSERT INTO knowledge_model_artifacts
               (source_id,model_format,artifact,sha256,language_count,license_text,metadata)
               VALUES (%s::uuid,'fasttext-ftz',%s,%s,176,%s,%s::jsonb)
               ON CONFLICT(source_id) DO UPDATE SET
                 artifact=EXCLUDED.artifact,sha256=EXCLUDED.sha256,
                 language_count=EXCLUDED.language_count,license_text=EXCLUDED.license_text,
                 metadata=EXCLUDED.metadata,updated_at=NOW()""",
            (
                source["source_id"], data, checksum, SOURCES["lid"]["license"],
                json.dumps({"resource_id": SOURCES["lid"]["id"], "model_page": SOURCES["lid"]["page"]}),
            ),
        )
    return {"source_id": source["source_id"], "sha256": checksum, "bytes": len(data), "languages": 176}


def main() -> int:
    print("Preparing shared GreenCo Knowledge Matrix resource import...")
    webster = fetch(SOURCES["webster"]["url"], MAX_WEBSTER)
    slang = fetch(SOURCES["slang"]["url"], MAX_SLANG)
    model = fetch(SOURCES["lid"]["url"], MAX_MODEL)
    slang_records = parse_slang(slang)
    print(
        f"Downloads verified: Webster {len(webster):,} bytes; "
        f"SlangLane {len(slang_records):,} valid entries; fastText {len(model):,} bytes."
    )
    ensure_matrix_resource_tables()
    webster_result = ingest_webster(webster)
    slang_result = stage_slang(slang)
    model_result = ingest_language_identifier(model)
    status = matrix.matrix_status()
    print(json.dumps({
        "status": "matrix_import_completed",
        "webster": webster_result,
        "slang": slang_result,
        "language_identifier": model_result,
        "knowledge_matrix": status,
        "translation_engine": "not installed",
        "paid_services_or_model_training": False,
        "production_changed": False,
    }, indent=2, default=str))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"Language resource import failed: {type(error).__name__}: {error}", file=sys.stderr)
        raise
