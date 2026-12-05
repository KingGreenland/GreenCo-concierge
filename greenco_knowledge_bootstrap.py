"""One-time bootstrap for the isolated GreenCo evolution-test service.

This is intentionally gated by both the exact Render service ID and an explicit
environment switch. It initializes additive knowledge tables and indexes only the
repository's reviewed internal Markdown library. It never downloads external URLs.
"""
import json
import os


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
        "external_ingestion": report["external_ingestion"],
    }
    print("GREENCO_KNOWLEDGE_BOOTSTRAP " + json.dumps(compact, default=str, sort_keys=True), flush=True)
    if indexed.get("errors"):
        raise RuntimeError("Knowledge bootstrap completed with indexing errors; inspect the structured report.")
    return report
