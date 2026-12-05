"""One-time bootstrap for the isolated GreenCo evolution-test service.

This is intentionally gated by both the exact Render service ID and an explicit
environment switch. It initializes additive knowledge tables and indexes only the
repository's reviewed internal Markdown library. It never downloads external URLs.
"""
import json
import os
from pathlib import Path


TEST_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"
SUPPORTED_TOPIC_KEYS = {
    "web_design", "software_engineering", "ai_agent_engineering", "system_administration",
    "cloud_server_operations", "networking", "database_information", "business_administration",
    "law_compliance", "intellectual_property", "product_engineering", "safety_quality_environment",
    "accounting_ledger", "writing_communication", "records_cataloging", "research_science",
    "security_privacy", "operations_reliability", "customer_delivery", "greenco_domain",
}
SUPPORTED_JURISDICTIONS = {"GLOBAL", "US", "EU"}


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
    # Use the matrix's live taxonomy when available; the fixed allowlist keeps
    # isolated unit-test adapters and reduced deployments fail-closed and compatible.
    valid_topics = {key for key, _title in getattr(matrix, "TOPICS", ())} or SUPPORTED_TOPIC_KEYS
    valid_jurisdictions = {code for code, _name, _kind in getattr(matrix, "JURISDICTIONS", ())} or SUPPORTED_JURISDICTIONS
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



SUBJECT_SMOKE_QUERIES = [
    ("web_research", "canonical URL publisher title", None),
    ("software_engineering", "unit integration contract tests", None),
    ("ai_agent_engineering", "least privilege tool allowlists", None),
    ("web_design", "semantic HTML progressive enhancement", None),
    ("system_administration", "service units scheduled tasks", None),
    ("cloud_server_operations", "reverse proxies TLS certificates", None),
    ("networking", "IPv4 CIDR IPv6", None),
    ("database_information", "PostgreSQL full text search indexes query plans", None),
    ("business_administration", "value proposition target customers", "US"),
    ("law_compliance", "jurisdiction parties facts date", "US"),
    ("intellectual_property", "patents trademarks copyright trade secrets", "US"),
    ("product_engineering", "design for manufacturing assembly", None),
    ("safety_quality_environment", "hierarchy controls eliminate substitute", "US"),
    ("accounting_ledger", "debits credits assets liabilities equity", "US"),
    ("writing_communication", "plain language short sections concrete terms", None),
    ("records_cataloging", "source document version chunk topic", None),
    ("research_science", "independent variable dependent variable controlled variables", None),
    ("security_privacy", "asset inventory data classification threat models", "US"),
    ("operations_reliability", "metrics logs traces", None),
    ("customer_delivery", "scope included excluded assumptions", None),
    ("greenco_domain", "campus planning assumptions", None),
]


def run_subject_retrieval_smoke(matrix) -> dict:
    """Run one bounded PostgreSQL retrieval probe for every taxonomy domain."""
    cases = []
    for topic, query, jurisdiction in SUBJECT_SMOKE_QUERIES:
        try:
            hits = matrix.search(query, limit=3, jurisdiction_code=jurisdiction)
            cases.append({
                "topic": topic, "query": query, "passed": bool(hits),
                "result_count": len(hits),
                "top_titles": [item.get("title", "") for item in hits[:2]],
            })
        except Exception as exc:
            cases.append({
                "topic": topic, "query": query, "passed": False,
                "result_count": 0, "error_code": type(exc).__name__,
            })
    passed = sum(1 for item in cases if item["passed"])
    return {"total": len(cases), "passed": passed, "failed": len(cases) - passed, "cases": cases}


def run_agent_drawpoint_smoke() -> dict:
    """Verify each registered core AI can retrieve a bounded starting excerpt."""
    try:
        from greenco_ai_knowledge_draw_points import AGENT_DRAW_POINTS, get_agent_knowledge
    except Exception as exc:
        return {"total": 0, "passed": 0, "failed": 0,
                "error_code": type(exc).__name__, "agents": []}
    agents = []
    for ai_id, point in AGENT_DRAW_POINTS.items():
        try:
            result = get_agent_knowledge(ai_id, point["starter_queries"][0], limit=3)
            count = int(result.get("result_count", 0))
            agents.append({
                "ai_id": ai_id, "passed": count > 0, "result_count": count,
                "retrieval_mode": result.get("retrieval_mode", "unknown"),
            })
        except Exception as exc:
            agents.append({"ai_id": ai_id, "passed": False, "result_count": 0,
                           "error_code": type(exc).__name__})
    passed = sum(1 for item in agents if item["passed"])
    return {"total": len(agents), "passed": passed, "failed": len(agents) - passed, "agents": agents}


def catalog_diagnostics() -> dict:
    """Return titles/paths for uncategorized docs and names of pending categories/files."""
    import database
    with database.connection() as conn:
        uncategorized = conn.execute(
            """SELECT d.document_id::text AS document_id,d.title,
                      d.metadata->>'repository_path' AS repository_path
               FROM knowledge_documents d
               WHERE d.document_status='active' AND NOT EXISTS (
                 SELECT 1 FROM knowledge_catalog_document_links l WHERE l.document_id=d.document_id
               )
               ORDER BY d.title LIMIT 50"""
        ).fetchall()
        proposed = conn.execute(
            "SELECT title,slug,description FROM knowledge_catalog_nodes WHERE status='proposed' ORDER BY title LIMIT 50"
        ).fetchall()
        unsupported = conn.execute(
            "SELECT relative_path,file_kind FROM knowledge_file_registry WHERE file_status='unsupported' ORDER BY relative_path LIMIT 50"
        ).fetchall()
    return {
        "uncategorized_documents": [dict(row) for row in uncategorized],
        "proposed_categories": [dict(row) for row in proposed],
        "unsupported_files": [dict(row) for row in unsupported],
    }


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
    subject_smoke = run_subject_retrieval_smoke(matrix)
    agent_smoke = run_agent_drawpoint_smoke()
    diagnostics = catalog_diagnostics()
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
        "subject_retrieval_smoke": subject_smoke,
        "agent_drawpoint_smoke": agent_smoke,
        "catalog_diagnostics": diagnostics,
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
        "subject_retrieval_smoke": {
            "total": subject_smoke["total"], "passed": subject_smoke["passed"],
            "failed": subject_smoke["failed"], "cases": subject_smoke["cases"],
        },
        "agent_drawpoint_smoke": agent_smoke,
        "catalog_diagnostics": diagnostics,
        "external_source_metadata": report["external_source_metadata"],
        "external_ingestion": report["external_ingestion"],
    }
    print("GREENCO_KNOWLEDGE_BOOTSTRAP " + json.dumps(compact, default=str, sort_keys=True), flush=True)
    if indexed.get("errors"):
        raise RuntimeError("Knowledge bootstrap completed with indexing errors; inspect the structured report.")
    return report
