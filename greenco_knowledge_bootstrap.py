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
SUPPORTED_JURISDICTIONS = {"GLOBAL", "US", "EU", "US-PA"}


def start_maintenance_loop() -> bool:
    """Best-effort daily file registry scan while the isolated test process is alive."""
    if os.environ.get("RENDER_SERVICE_ID", "").strip() != TEST_SERVICE_ID:
        return False
    if os.environ.get("GREENCO_KNOWLEDGE_MAINTENANCE_ENABLED", "").strip().lower() != "true":
        return False
    if os.environ.get("GREENCO_CLONE_MATRIX_ISOLATED", "").strip().lower() != "true":
        return False
    if os.environ.get("GREENCO_CLONE_MATRIX_ENABLED", "").strip().lower() != "true":
        return False
    import database
    if not database.database_writes_enabled():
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
                if not database.database_writes_enabled() or not database.database_url() or not database.ping():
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
    valid_jurisdictions = ({code for code, _name, _kind in getattr(matrix, "JURISDICTIONS", ())} or SUPPORTED_JURISDICTIONS) | {"US-PA"}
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



SUBJECT_RESEARCH_TASKS = [
    ("web_design", "Research modern web design from fundamentals to advanced practice: HTML, CSS, JavaScript, responsive UX, accessibility WCAG 2.2, performance, browser testing, and authoritative sources.", None, 70),
    ("software_engineering", "Research programming and software engineering beginner through advanced: languages, algorithms, architecture, APIs, version control, testing, packaging, deployment, supply-chain security, and AI-assisted coding.", None, 85),
    ("ai_agent_engineering", "Research AI systems and agent engineering: models, tools, retrieval, memory, orchestration, evaluation, prompt injection, permission boundaries, observability, and safe evolution.", None, 85),
    ("system_administration", "Research Linux and Windows system administration: users, permissions, processes, services, patching, storage, logs, backups, recovery, and incident response.", None, 70),
    ("cloud_server_operations", "Research cloud and web-server operations: hosting, reverse proxies, TLS, containers, service health, deployment, secrets, scaling, monitoring, and rollback; include Render documentation.", None, 70),
    ("networking", "Research networking and IP administration: IPv4, IPv6, CIDR, DHCP, DNS, IPAM, routing, VLANs, NAT, firewalls, VPNs, TLS, troubleshooting, and IETF/ARIN sources.", None, 75),
    ("database_information", "Research database engineering from fundamentals to advanced: relational modeling, SQL, transactions, PostgreSQL, indexes, query plans, full-text search, migrations, backups, access control, and retrieval evaluation.", None, 85),
    ("business_administration", "Research Pennsylvania and United States business management and administration: entity governance, operations, strategy, procurement, contracts, people, risk, records, customer delivery, and official SBA/state sources.", "US", 80),
    ("law_compliance", "Research United States federal and Pennsylvania legal/compliance frameworks relevant to a small technology and product business; identify jurisdiction, effective dates, official primary sources, and attorney-review questions. Do not give legal advice.", "US", 90),
    ("intellectual_property", "Research patents, copyright, trademarks, trade secrets, prior-art search, invention disclosures, patent filings, ownership, open-source licenses, digital product licensing, and commercialization under US law and WIPO references.", "US", 90),
    ("product_engineering", "Research product engineering and manufacturing: systems engineering, requirements, CAD, materials, DFM/DFA, prototyping, robotics, automation, quality, lifecycle, recycling, and aerospace systems; cite standards and safety limits.", None, 80),
    ("safety_quality_environment", "Research industrial safety, environmental compliance, quality systems, machinery guarding, lockout/tagout, process hazards, emissions, water, waste, permits, robotics safety, and applicable US/Pennsylvania regulators.", "US", 90),
    ("accounting_ledger", "Research bookkeeping, accounting ledgers, cash flow, budgets, revenue recognition, accounts receivable/payable, reconciliation, taxes, payment fees, refunds, chargebacks, and internal financial controls for a US small business.", "US", 85),
    ("writing_communication", "Research technical writing and business communication: plain language, specifications, procedures, manuals, proposals, reports, citations, version control, and accessible documentation.", None, 60),
    ("records_cataloging", "Research records and knowledge management: taxonomy, metadata, source provenance, document versions, retention, deduplication, access control, file formats, indexing, and non-destructive maintenance.", None, 75),
    ("research_science", "Research scientific method and engineering evidence: hypotheses, experimental design, controls, measurement uncertainty, statistics, simulation, reproducibility, peer review, and falsifiability.", None, 80),
    ("security_privacy", "Research cybersecurity and privacy engineering: threat modeling, authentication, authorization, encryption, secrets, secure development, data minimization, incident response, and NIST/OWASP/CISA controls.", None, 90),
    ("operations_reliability", "Research site reliability and operations: service objectives, logs, metrics, traces, health monitoring, capacity, incidents, checkpoints, disaster recovery, maintenance, and continuity.", None, 80),
    ("customer_delivery", "Research customer delivery and support: discovery, requirements, acceptance, contracts, accessibility, onboarding, support, service levels, feedback, refunds, and customer data handling.", None, 70),
    ("greenco_domain", "Research GreenCo project-specific recycling, material recovery, robotics, modular manufacturing campus, energy systems, circularity, and off-world settlement concepts; distinguish owner assumptions from validated engineering.", None, 80),
    ("law_compliance", "Research Pennsylvania-specific corporate administration, business registration, sales/use tax, employment, consumer protection, privacy, product compliance, and state licensing requirements using official Pennsylvania sources.", "US-PA", 95),
]


def register_subject_research_tasks(matrix=None) -> dict:
    """Idempotently queue one scoped research task per subject for a future worker."""
    import database
    if matrix is None:
        import greenco_knowledge_matrix as matrix
    out = {"tasks_seen": len(SUBJECT_RESEARCH_TASKS), "created": 0, "already_queued": 0, "status_counts": {}, "worker_status": "not_deployed", "errors": []}
    for topic, query, jurisdiction, priority in SUBJECT_RESEARCH_TASKS:
        try:
            with database.connection() as conn:
                existing = conn.execute(
                    "SELECT task_id::text AS task_id,status FROM knowledge_research_tasks "
                    "WHERE query_text=%s AND requested_by=%s "
                    "AND status IN ('queued','researching','awaiting_review') LIMIT 1",
                    (query, "greenco-knowledge-population-clone"),
                ).fetchone()
            if existing:
                out["already_queued"] += 1
                status = str(existing.get("status", "unknown"))
                out["status_counts"][status] = out["status_counts"].get(status, 0) + 1
                continue
            task = matrix.create_research_task(
                query, jurisdiction_code=jurisdiction,
                requested_by="greenco-knowledge-population-clone", priority=priority,
            )
            out["created"] += 1
            status = str(task.get("status", "unknown"))
            out["status_counts"][status] = out["status_counts"].get(status, 0) + 1
        except Exception as exc:
            out["errors"].append({"topic": topic, "error_code": type(exc).__name__})
    return out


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


VOLUME_RETRIEVAL_QUERIES = [
    ("english-language-foundation", "roots prefixes suffixes parts of speech"),
    ("english-vocabulary-starter-glossary", "accurate allocate corroborate provenance"),
    ("english-slang-and-idiom-starter-guide", "break the ice touch base informal idiom"),
    ("software-web-program-building-foundations", "frontend backend"),
    ("problem-solving-and-system-design-foundations", "functional requirement quality requirement"),
    ("testing-debugging-and-reliability-foundations", "circuit breakers bulkheads"),
    ("data-apis-and-integration-foundations", "parameterized queries foreign keys"),
    ("agent-coordination-and-autonomous-work-safety", "work-order contract idempotency"),
    ("vocabulary-writing-and-communication-foundations", "collocations archaic slang"),
    ("mathematics-and-quantitative-reasoning-foundations", "dimensional analysis significant figures"),
    ("research-and-evidence-evaluation-foundations", "primary evidence secondary analysis"),
    ("programming-languages-and-software-architecture", "high cohesion low coupling architecture"),
    ("web-application-and-interface-engineering", "semantic HTML accessibility API authorization"),
    ("database-and-data-engineering", "transactions migrations provenance data quality"),
    ("software-security-and-privacy-engineering", "threat modeling authorization privacy"),
    ("testing-build-release-and-reliability", "acceptance criteria exact commit test evidence"),
    ("api-integration-and-workflow-engineering", "idempotency lease retries dead-letter queue"),
    ("algorithms-data-structures-and-computational-thinking", "hash maps graph traversal complexity"),
    ("distributed-systems-and-cloud-architecture", "partial failure circuit breaker graceful shutdown"),
    ("compilers-runtimes-and-language-toolchains", "lexical analysis semantic analysis reproducible build"),
    ("mobile-desktop-and-embedded-software", "mobile lifecycle embedded watchdog safe updates"),
    ("ai-machine-learning-and-agent-systems", "retrieval augmented generation agent permissions"),
    ("english-language-volume-1", "reading comprehension grammar spelling punctuation vocabulary technical vocabulary"),
]


def run_volume_retrieval_smoke(matrix) -> dict:
    """Verify read-after-write retrieval for each newly authored foundation volume."""
    cases = []
    for expected_title, query in VOLUME_RETRIEVAL_QUERIES:
        try:
            hits = matrix.search(query, limit=20)
            found = any(item.get("title") == expected_title for item in hits)
            cases.append({
                "expected_title": expected_title,
                "query": query,
                "passed": found,
                "result_count": len(hits),
                "matched_title": expected_title if found else None,
            })
        except Exception as exc:
            cases.append({
                "expected_title": expected_title,
                "query": query,
                "passed": False,
                "result_count": 0,
                "error_code": type(exc).__name__,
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
    # The active Clone service roster is the authority for this smoke test.
    # Do not include Master Control or the retired/shared coordinator identity.
    from greenco_agent_tester import SERVICE_TESTER_PROFILES
    agents = []
    for ai_id in SERVICE_TESTER_PROFILES:
        point = AGENT_DRAW_POINTS.get(ai_id)
        if not point:
            agents.append({"ai_id": ai_id, "passed": False, "result_count": 0,
                           "error_code": "missing_clone_knowledge_draw_point"})
            continue
        try:
            result = get_agent_knowledge(ai_id, point["starter_queries"][0], limit=3)
            count = int(result.get("result_count", 0))
            language_foundation = result.get("language_foundation", [])
            language_foundation_count = len(language_foundation) if isinstance(language_foundation, list) else 0
            language_available = result.get("language_foundation_available") is True
            from greenco_ai_knowledge_draw_points import LANGUAGE_FOUNDATION_TITLES
            minimum_language_volumes = len(LANGUAGE_FOUNDATION_TITLES)
            agents.append({
                "ai_id": ai_id,
                "passed": count > 0 and language_available and language_foundation_count >= minimum_language_volumes,
                "result_count": count,
                "language_foundation_available": language_available,
                "language_foundation_count": language_foundation_count,
                "minimum_language_volumes": minimum_language_volumes,
                "retrieval_mode": result.get("retrieval_mode", "unknown"),
                "retrieval_diagnostics": result.get("retrieval_diagnostics", {}),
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


def start_research_worker_if_ready(bootstrap_result) -> dict:
    """Start only after a successful Clone-only Matrix bootstrap and indexing pass."""
    if os.environ.get("RENDER_SERVICE_ID", "").strip() != TEST_SERVICE_ID:
        return {"started": False, "reason": "isolated_clone_only"}
    if os.environ.get("GREENCO_KNOWLEDGE_RESEARCH_WORKER_ENABLED", "").strip().lower() != "true":
        return {"started": False, "reason": "feature_flag_disabled"}
    if os.environ.get("GREENCO_CLONE_MATRIX_ISOLATED", "").strip().lower() != "true":
        return {"started": False, "reason": "clone_matrix_isolation_not_verified"}
    if os.environ.get("GREENCO_CLONE_MATRIX_ENABLED", "").strip().lower() != "true":
        return {"started": False, "reason": "clone_matrix_access_gate_disabled"}
    import database
    if not database.database_writes_enabled():
        return {"started": False, "reason": "clone_database_isolation_not_verified"}
    if not isinstance(bootstrap_result, dict) or not bootstrap_result.get("schema_initialized"):
        return {"started": False, "reason": "knowledge_bootstrap_not_verified"}
    indexing = bootstrap_result.get("indexing")
    if not isinstance(indexing, dict) or indexing.get("errors"):
        return {"started": False, "reason": "knowledge_indexing_not_verified"}
    import greenco_knowledge_research_worker
    return greenco_knowledge_research_worker.start()


def run_if_enabled() -> dict | None:
    if os.environ.get("RENDER_SERVICE_ID", "").strip() != TEST_SERVICE_ID:
        return None
    if os.environ.get("GREENCO_KNOWLEDGE_BOOTSTRAP", "").strip().lower() != "true":
        return None
    if os.environ.get("GREENCO_CLONE_MATRIX_ISOLATED", "").strip().lower() != "true":
        return {"status": "blocked", "reason": "clone_matrix_isolation_not_verified"}
    if os.environ.get("GREENCO_CLONE_MATRIX_ENABLED", "").strip().lower() != "true":
        return {"status": "blocked", "reason": "clone_matrix_access_gate_disabled"}
    import database
    if not database.database_writes_enabled():
        return {"status": "blocked", "reason": "clone_database_isolation_not_verified"}
    if not database.database_url() or not database.ping():
        return {"status": "blocked", "reason": "clone_database_connection_not_verified"}
    import greenco_knowledge_matrix as matrix
    import greenco_knowledge_catalog as catalog

    print("GREENCO_KNOWLEDGE_BOOTSTRAP stage=database_ready", flush=True)
    # Validate the complete authored-volume index before any schema or catalog writes.
    volume_manifest = matrix.validate_local_library_manifest()
    if not isinstance(volume_manifest, dict) or volume_manifest.get("valid") is not True:
        raise RuntimeError("Knowledge volume manifest validation failed.")
    print("GREENCO_KNOWLEDGE_BOOTSTRAP stage=volume_manifest_validated volumes=%s"
          % volume_manifest.get("expected_volumes", 0), flush=True)
    matrix.ensure_schema()
    print("GREENCO_KNOWLEDGE_BOOTSTRAP stage=matrix_schema_ready", flush=True)
    catalog.ensure_schema()
    print("GREENCO_KNOWLEDGE_BOOTSTRAP stage=catalog_schema_ready", flush=True)
    source_metadata = register_external_source_metadata(matrix)
    print("GREENCO_KNOWLEDGE_BOOTSTRAP stage=source_metadata_registered", flush=True)
    research_tasks = register_subject_research_tasks(matrix)
    print("GREENCO_KNOWLEDGE_BOOTSTRAP stage=research_tasks_registered", flush=True)
    indexed = matrix.index_local_library()
    print("GREENCO_KNOWLEDGE_BOOTSTRAP stage=library_indexed", flush=True)
    status = matrix.matrix_status()
    maintenance = catalog.maintenance_report(limit=20)
    matrix_hits = matrix.search("knowledge catalog", limit=5)
    catalog_hits = catalog.search_catalog("knowledge catalog", limit=5)
    subject_smoke = run_subject_retrieval_smoke(matrix)
    volume_smoke = run_volume_retrieval_smoke(matrix)
    agent_smoke = run_agent_drawpoint_smoke()
    diagnostics = catalog_diagnostics()
    tree = catalog.catalog_tree()
    report = {
        "service": "greenco-concierge-evolution-test",
        "schema_initialized": True,
        "volume_manifest": volume_manifest,
        "indexing": indexed,
        "matrix": status,
        "catalog": maintenance,
        "taxonomy": {
            "domain_count": len(tree),
            "category_count": sum(len(domain.get("children", [])) for domain in tree),
            "subcategory_count": sum(
                len(category.get("children", []))
                for domain in tree for category in domain.get("children", [])
            ),
        },
        "retrieval_smoke": {
            "matrix_results": len(matrix_hits),
            "catalog_results": len(catalog_hits),
        },
        "subject_retrieval_smoke": subject_smoke,
        "volume_retrieval_smoke": volume_smoke,
        "agent_drawpoint_smoke": agent_smoke,
        "catalog_diagnostics": diagnostics,
        "external_source_metadata": source_metadata,
        "research_task_queue": research_tasks,
        "external_ingestion": "not_enabled",
    }
    # Keep startup logs compact: the complete maintenance event history is
    # available through the authenticated admin report endpoint, not stdout.
    compact = {
        "service": report["service"],
        "schema_initialized": report["schema_initialized"],
        "volume_manifest": {"expected_volumes": volume_manifest["expected_volumes"]},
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
        "volume_retrieval_smoke": volume_smoke,
        "agent_drawpoint_smoke": agent_smoke,
        "catalog_diagnostics": diagnostics,
        "external_source_metadata": report["external_source_metadata"],
        "research_task_queue": report["research_task_queue"],
        "external_ingestion": report["external_ingestion"],
    }
    print("GREENCO_KNOWLEDGE_BOOTSTRAP " + json.dumps(compact, default=str, sort_keys=True), flush=True)
    if indexed.get("errors"):
        raise RuntimeError("Knowledge bootstrap completed with indexing errors; inspect the structured report.")
    if volume_smoke["failed"]:
        raise RuntimeError("Knowledge volume read-after-write verification failed; inspect the structured report.")
    if subject_smoke["failed"]:
        raise RuntimeError("Knowledge subject retrieval verification failed; inspect the structured report.")
    if agent_smoke["failed"]:
        raise RuntimeError("Clone agent language/knowledge retrieval verification failed; inspect the structured report.")
    return report
