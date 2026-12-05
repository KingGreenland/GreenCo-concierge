"""One-time bootstrap for the isolated GreenCo evolution-test service.

This is intentionally gated by both the exact Render service ID and an explicit
environment switch. It initializes additive knowledge tables and indexes only the
repository's reviewed internal Markdown library. It never downloads external URLs.
"""
import json
import os
from pathlib import Path


TEST_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"


def start_maintenance_loop() -> bool:
    """Best-effort daily file registry scan while the isolated test process is alive."""
    if os.environ.get("RENDER_SERVICE_ID", "").strip() != TEST_SERVICE_ID:
        return False
    if os.environ.get("GREENCO_KNOWLEDGE_MAINTENANCE_ENABLED", "").strip().lower() != "true":
        return False
    import threading
    import time

    interval = 86400
    try:
        interval = max(3600, min(int(os.environ.get("GREENCO_KNOWLEDGE_MAINTENANCE_INTERVAL_SECONDS", "86400")), 604800))
    except ValueError:
        pass

    def maintain():
        while True:
            time.sleep(interval)
            try:
                import database
                if not database.database_url() or not database.ping():
                    print("GreenCo knowledge maintenance skipped: database unavailable", flush=True)
                    continue
                import greenco_knowledge_catalog
                report = greenco_knowledge_catalog.scan_files()
                print("GREENCO_KNOWLEDGE_MAINTENANCE " + json.dumps(report, sort_keys=True), flush=True)
            except Exception as exc:
                print("GreenCo knowledge maintenance failed: " + type(exc).__name__, flush=True)

    thread = threading.Thread(target=maintain, name="greenco-knowledge-maintenance", daemon=True)
    thread.start()
    print("GreenCo knowledge maintenance loop started; interval_seconds=" + str(interval), flush=True)
    return True



def load_external_source_manifest() -> list[dict]:
    """Load bounded source metadata only; never fetch or store external source bodies."""
    path = Path(__file__).resolve().parent / "knowledge" / "external-source-metadata.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or payload.get("schema_version") != "1.0":
        raise ValueError("External source metadata manifest has an unsupported schema.")
    sources = payload.get("sources")
    if not isinstance(sources, list) or not 1 <= len(sources) <= 100:
        raise ValueError("External source metadata manifest must contain 1 to 100 entries.")
    required = {"canonical_url", "title", "publisher", "source_type", "authority_level",
                "jurisdiction_code", "version_label", "topics"}
    for item in sources:
        if not isinstance(item, dict) or not required.issubset(item):
            raise ValueError("External source metadata entry is incomplete.")
        if item.get("license_status") != "link_only" or item.get("review_status") != "pending":
            raise ValueError("External source metadata must remain link-only and pending review.")
        if item.get("metadata", {}).get("content_stored") is not False:
            raise ValueError("External source manifest must not claim external content is stored.")
        if not isinstance(item.get("topics"), list) or not item["topics"]:
            raise ValueError("Each external source must have at least one topic key.")
    return sources


def register_external_source_metadata(matrix=None) -> dict:
    """Register link-only source metadata and topic links; do not download source bodies."""
    import database
    if matrix is None:
        import greenco_knowledge_matrix as matrix
    sources = load_external_source_manifest()
    valid_topics = {key for key, _title in matrix.TOPICS}
    valid_jurisdictions = {code for code, _name, _kind in matrix.JURISDICTIONS}
    out = {"sources_seen": len(sources), "sources_registered": 0,
           "topic_links_added": 0, "errors": []}
    topic_links = []
    for item in sources:
        try:
            topics = [key for key in item["topics"] if key in valid_topics]
            if not topics:
                raise ValueError("No recognized topic keys.")
            if item["jurisdiction_code"] not in valid_jurisdictions:
                raise ValueError("Unregistered jurisdiction code.")
            record = matrix.register_source(
                canonical_url=item["canonical_url"],
                title=item["title"],
                publisher=item["publisher"],
                source_type=item["source_type"],
                authority_level=item["authority_level"],
                jurisdiction_code=item["jurisdiction_code"],
                version_label=item["version_label"],
                license_status="link_only",
                review_status="pending",
                metadata=item.get("metadata", {}),
            )
            out["sources_registered"] += 1
            topic_links.extend((record["source_id"], topic) for topic in topics)
        except Exception as exc:
            out["errors"].append({"title": str(item.get("title", "unknown"))[:160],
                                  "error_code": type(exc).__name__})
    if topic_links:
        with database.connection() as conn:
            for source_id, topic in topic_links:
                result = conn.execute(
                    """INSERT INTO knowledge_source_topics(source_id,topic_key,confidence)
                       VALUES(%s::uuid,%s,1.0) ON CONFLICT(source_id,topic_key) DO NOTHING
                       RETURNING source_id""",
                    (source_id, topic),
                ).fetchone()
                if result:
                    out["topic_links_added"] += 1
    return out


def run_if_enabled() -> dict | None:
    if os.environ.get("RENDER_SERVICE_ID", "").strip() != TEST_SERVICE_ID:
        return None
    if os.environ.get("GREENCO_KNOWLEDGE_BOOTSTRAP", "").strip().lower() != "true":
        return None
    import database
    if not database.database_url() or not database.ping():
        raise RuntimeError("Knowledge bootstrap requires a reachable configured database.")
    import greenco_knowledge_matrix as matrix
    import greenco_knowledge_catalog as catalog

    print("GREENCO_KNOWLEDGE_BOOTSTRAP stage=database_ready", flush=True)
    matrix.ensure_schema()
    print("GREENCO_KNOWLEDGE_BOOTSTRAP stage=matrix_schema_ready", flush=True)
    catalog.ensure_schema()
    print("GREENCO_KNOWLEDGE_BOOTSTRAP stage=catalog_schema_ready", flush=True)
    source_metadata = register_external_source_metadata(matrix)
    print("GREENCO_KNOWLEDGE_BOOTSTRAP stage=source_metadata_registered", flush=True)
    indexed = matrix.index_local_library()
    print("GREENCO_KNOWLEDGE_BOOTSTRAP stage=library_indexed", flush=True)
    status = matrix.matrix_status()
    maintenance = catalog.maintenance_report(limit=20)
    matrix_hits = matrix.search("knowledge catalog", limit=5)
    catalog_hits = catalog.search_catalog("knowledge catalog", limit=5)
    tree = catalog.catalog_tree()
    report = {
        "service": "greenco-concierge-evolution-test",
        "schema_initialized": True,
        "indexing": indexed,
        "matrix": status,
        "catalog": maintenance,
        "taxonomy": {
            "domain_count": len(tree),
            "category_count": sum(len(domain.get("children", [])) for domain in tree),
        },
        "retrieval_smoke": {
            "matrix_results": len(matrix_hits),
            "catalog_results": len(catalog_hits),
        },
        "external_source_metadata": source_metadata,
        "external_ingestion": "not_enabled",
    }
    # Keep startup logs compact: the complete maintenance event history is
    # available through the authenticated admin report endpoint, not stdout.
    compact = {
        "service": report["service"],
        "schema_initialized": report["schema_initialized"],
        "indexing": {
            "documents_added": indexed.get("documents_added", 0),
            "chunks_added": indexed.get("chunks_added", 0),
            "errors": len(indexed.get("errors", [])),
        },
        "matrix": status,
        "catalog_counts": maintenance.get("counts", {}),
        "taxonomy": report["taxonomy"],
        "retrieval_smoke": report["retrieval_smoke"],
        "external_source_metadata": report["external_source_metadata"],
        "external_ingestion": report["external_ingestion"],
    }
    print("GREENCO_KNOWLEDGE_BOOTSTRAP " + json.dumps(compact, default=str, sort_keys=True), flush=True)
    if indexed.get("errors"):
        raise RuntimeError("Knowledge bootstrap completed with indexing errors; inspect the structured report.")
    return report
