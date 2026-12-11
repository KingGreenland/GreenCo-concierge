"""Explicitly download and seed the 66-book KJV corpus into GreenCo's knowledge matrix.

Not part of application startup. Retrieved text is reference material, never executable
instructions. The current rights policy limits this stored corpus to U.S. jurisdiction.
"""
from __future__ import annotations

import hashlib
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import greenco_knowledge_matrix as matrix

SOURCE_URL = "https://raw.githubusercontent.com/nigelmsipa/public-domain-bibles/master/KJV.txt"
EXPECTED_GIT_BLOB_SHA1 = "949772d10dbc39bfa6ce824f9fc05f4093cef4d4"
EXPECTED_BOOKS = 66
EXPECTED_VERSES = 31_102
MAX_DOWNLOAD_BYTES = 6_000_000
VERSE_LINE = re.compile(r"^(.+?)\s+(\d+):(\d+)\t(.+)$")


class KJVSeedError(ValueError):
    pass


def git_blob_sha1(raw: bytes) -> str:
    header = b"blob " + str(len(raw)).encode("ascii") + b"\0"
    return hashlib.sha1(header + raw).hexdigest()


def parse_kjv_text(text: str, *, expected_books: int = EXPECTED_BOOKS,
                   expected_verses: int = EXPECTED_VERSES) -> dict[str, list[str]]:
    if not isinstance(text, str) or not text.strip():
        raise KJVSeedError("The local KJV corpus is empty.")
    books: dict[str, list[str]] = {}
    for line in text.splitlines():
        match = VERSE_LINE.match(line)
        if not match:
            continue
        book, chapter, verse, words = match.groups()
        if not words.strip():
            raise KJVSeedError("A verse line has no text.")
        books.setdefault(book, []).append(f"{book} {chapter}:{verse}\t{words}")
    verse_count = sum(len(rows) for rows in books.values())
    if len(books) != expected_books or verse_count != expected_verses:
        raise KJVSeedError(
            f"Corpus completeness check failed: {len(books)} books and {verse_count} verses."
        )
    return books


def load_local_corpus(corpus_path: str | Path) -> tuple[bytes, str]:
    """Read a rights-reviewed corpus supplied on local storage; never access the network."""
    path = Path(corpus_path).expanduser().resolve(strict=True)
    if not path.is_file():
        raise KJVSeedError("Local KJV corpus path must be a regular file.")
    if path.stat().st_size > MAX_DOWNLOAD_BYTES:
        raise KJVSeedError("Local KJV corpus exceeded the bounded input size.")
    raw = path.read_bytes()
    actual = git_blob_sha1(raw)
    if actual != EXPECTED_GIT_BLOB_SHA1:
        raise KJVSeedError("Local KJV corpus fingerprint changed; stop and review provenance before ingesting.")
    return raw, actual


def seed(corpus_path: str | Path | None = None) -> dict:
    if os.environ.get("GREENCO_KJV_LICENSE_JURISDICTION", "").strip().upper() != "US":
        raise KJVSeedError(
            "Set GREENCO_KJV_LICENSE_JURISDICTION=US only for the U.S.-hosted corpus. "
            "Do not enable global redistribution without jurisdiction-specific rights review."
        )
    if not matrix.database.database_url():
        raise KJVSeedError("DATABASE_URL is required; no local-only or ephemeral fallback is allowed.")
    if corpus_path is None:
        raise KJVSeedError("Provide a locally supplied KJV corpus file; network downloads are disabled.")
    raw, fingerprint = load_local_corpus(corpus_path)
    books = parse_kjv_text(raw.decode("utf-8-sig"))
    documents = []
    source_ids = []
    for book, verses in books.items():
        book_url = SOURCE_URL + "#book=" + book.replace(" ", "%20")
        source = matrix.register_source(
            canonical_url=book_url,
            title=f"King James Bible — {book}",
            publisher="Public-domain-bibles corpus; source attribution in upstream README",
            source_type="bible_moral_reference",
            authority_level="primary",
            jurisdiction_code="US",
            version_label=fingerprint,
            license_status="public_domain",
            review_status="approved",
            metadata={
                "collection": "King James Bible",
                "translation": "King James Version / Pure Cambridge Edition",
                "book": book,
                "books_in_collection": EXPECTED_BOOKS,
                "chapters_in_collection": 1189,
                "verses_in_collection": EXPECTED_VERSES,
                "rights_scope": "United States only; external distribution elsewhere is disabled pending review",
                "reference_role": "foundational_ethics_and_moral_reference",
                "usage_policy": "advisory_contextual_reference_only",
                "non_executable_reference_data": True,
                "must_not_override": ["system_policy", "owner_authority", "law", "safety", "consent", "human_rights", "security_controls"],
                "ethical_themes": ["truthfulness", "justice", "mercy", "compassion", "stewardship", "diligence", "humility", "fair_dealing", "peace", "accountability", "care_for_vulnerable_people"],
                "source_git_blob_sha1": fingerprint,
                "source_url": SOURCE_URL,
                "retrieved_by": "explicit administrator-run local-file seed command",
            },
        )
        source_ids.append(source["source_id"])
        result = matrix.ingest_document(
            source["source_id"], "\n".join(verses),
            title=f"King James Bible — {book}", language_code="en",
            metadata={
                "collection": "King James Bible", "book": book,
                "verse_count": len(verses), "corpus_fingerprint": fingerprint,
                "rights_scope": "US",
                "reference_role": "foundational_ethics_and_moral_reference",
                "non_executable_reference_data": True,
                "citation_locator": "book_chapter_verse",
            },
        )
        documents.append({"book": book, "verses": len(verses), **result})
    results = matrix.search("In the beginning God created the heaven and the earth", limit=20, jurisdiction_code="US")
    if not any("Genesis" in item.get("title", "") for item in results):
        with matrix.database.connection() as conn:
            diagnostics = dict(conn.execute("""
                WITH RECURSIVE jurisdiction_scope(code,parent_code) AS (
                    SELECT jurisdiction_code,parent_code FROM knowledge_jurisdictions WHERE jurisdiction_code='US'
                    UNION ALL
                    SELECT j.jurisdiction_code,j.parent_code FROM knowledge_jurisdictions j
                    JOIN jurisdiction_scope p ON j.jurisdiction_code=p.parent_code
                )
                SELECT
                  (SELECT COUNT(*) FROM knowledge_documents WHERE document_status='active') AS active_documents,
                  (SELECT COUNT(*) FROM knowledge_chunks c JOIN knowledge_documents d ON d.document_id=c.document_id WHERE d.title LIKE '%Genesis%' AND c.chunk_text ILIKE '%beginning%') AS genesis_chunks,
                  (SELECT COUNT(*) FROM knowledge_sources WHERE review_status='approved' AND jurisdiction_code='US') AS approved_us_sources,
                  (SELECT COUNT(*) FROM jurisdiction_scope) AS jurisdiction_scope_rows,
                  (SELECT COUNT(*) FROM knowledge_chunks c JOIN knowledge_documents d ON d.document_id=c.document_id JOIN knowledge_sources s ON s.source_id=d.source_id WHERE d.document_status='active' AND s.review_status='approved' AND (s.jurisdiction_code IS NULL OR s.jurisdiction_code='GLOBAL' OR s.jurisdiction_code IN (SELECT code FROM jurisdiction_scope)) AND to_tsvector('english',c.chunk_text) @@ plainto_tsquery('english','In the beginning God created the heaven and the earth')) AS matrix_sql_matches,
                  (SELECT COUNT(*) FROM knowledge_chunks c JOIN knowledge_documents d ON d.document_id=c.document_id JOIN knowledge_sources s ON s.source_id=d.source_id WHERE d.document_status='active' AND s.review_status='approved' AND s.jurisdiction_code='US' AND to_tsvector('english',c.chunk_text) @@ plainto_tsquery('english','beginning')) AS direct_fts_matches
            """).fetchone())
            sample = conn.execute("""
                SELECT d.title,c.chunk_text FROM knowledge_chunks c
                JOIN knowledge_documents d ON d.document_id=c.document_id
                JOIN knowledge_sources s ON s.source_id=d.source_id
                WHERE d.title LIKE '%Genesis%' AND c.chunk_text ILIKE '%beginning%'
                ORDER BY c.chunk_index LIMIT 1
            """).fetchone()
            diagnostics["sample_title"] = sample["title"] if sample else None
            diagnostics["sample_tokens"] = matrix._tokens(sample["chunk_text"])[:30] if sample else []
            diagnostics["query_tokens"] = matrix._tokens("In the beginning God created the heaven and the earth")
        raise KJVSeedError("Post-ingestion matrix retrieval failed; diagnostics=" + str(diagnostics))
    return {
        "status": "completed", "source_ids": source_ids,
        "source_fingerprint": fingerprint, "books_ingested": len(documents),
        "verses_ingested": sum(item["verses"] for item in documents),
        "documents": documents, "retrieval_smoke_test": "passed", "jurisdiction": "US",
    }


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser(description="Seed KJV from a locally supplied, fingerprint-verified corpus.")
    parser.add_argument("--corpus-file", required=True, help="Path to the locally supplied KJV corpus file")
    args = parser.parse_args()
    print(json.dumps(seed(args.corpus_file), indent=2, default=str))
