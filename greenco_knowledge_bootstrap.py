"""One-time bootstrap for the isolated GreenCo evolution-test service.

This is intentionally gated by both the exact Render service ID and an explicit
environment switch. It initializes additive knowledge tables and indexes only the
repository's reviewed internal Markdown library. It never downloads external URLs.
"""
import json
import os


TEST_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"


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

    matrix.ensure_schema()
    catalog.ensure_schema()
    indexed = matrix.index_local_library()
    status = matrix.matrix_status()
    maintenance = catalog.maintenance_report(limit=20)
    report = {
        "service": "greenco-concierge-evolution-test",
        "schema_initialized": True,
        "indexing": indexed,
        "matrix": status,
        "catalog": maintenance,
        "external_ingestion": "not_enabled",
    }
    print("GREENCO_KNOWLEDGE_BOOTSTRAP " + json.dumps(report, default=str, sort_keys=True))
    if indexed.get("errors"):
        raise RuntimeError("Knowledge bootstrap completed with indexing errors; inspect the structured report.")
    return report
