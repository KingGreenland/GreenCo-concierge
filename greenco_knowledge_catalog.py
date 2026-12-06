"""Catalog and guarded maintenance layer for the GreenCo knowledge matrix.

The catalog indexes knowledge records and managed source files. Hash matches are
candidates only: duplicate cleanup compares complete file bytes, preserves all
Matrix-linked provenance, and deletes only explicitly requested, verified,
unreferenced exact copies. Retrieved material is never executed.
"""
from __future__ import annotations

import hashlib
import json
import re
import uuid
from pathlib import Path

import database

VERSION = "greenco-knowledge-catalog/1.0.0"
ROOT = Path(__file__).resolve().parent
MANAGED_ROOTS = (ROOT / "knowledge",)
SLUG_RE = re.compile(r"[^a-z0-9]+")
MAX_SCAN_FILES = 5000

# Explicit rules are deliberately explainable and editable. Low-confidence matches
# become proposed categories instead of silently changing the taxonomy.
MAX_CLASSIFICATION_TEXT = 20000
SUPPORTED_FILE_KINDS = {"md", "txt", "rst", "json"}


def _classification_sample(text: str) -> str:
    """Bound long documents while preserving both opening and closing subject sections."""
    if not isinstance(text, str):
        return ""
    if len(text) <= MAX_CLASSIFICATION_TEXT:
        return text
    head = text[:MAX_CLASSIFICATION_TEXT // 2]
    tail_length = MAX_CLASSIFICATION_TEXT - len(head) - 1
    return head + "\n" + text[-tail_length:]


CATEGORY_RULES = {
    "software_engineering": ("python", "programming", "software", "api", "code", "testing", "git", "algorithm"),
    "ai_agent_engineering": ("agent", "llm", "model", "prompt", "orchestration", "inference", "evaluation"),
    "system_administration": ("linux", "windows server", "system administration", "process", "service", "backup"),
    "cloud_server_operations": ("render", "deployment", "web server", "hosting", "container", "cloud"),
    "networking": ("network", "dns", "ip address", "subnet", "routing", "firewall", "tls"),
    "database_information": ("database", "postgres", "sql", "schema", "index", "catalog", "data model"),
    "business_administration": ("business", "accounting", "finance", "operations", "management", "customer"),
    "law_compliance": ("law", "legal", "compliance", "regulation", "jurisdiction", "contract"),
    "intellectual_property": ("patent", "copyright", "trademark", "licensing", "license", "intellectual property"),
    "security_privacy": ("security", "privacy", "authentication", "authorization", "encryption", "vulnerability"),
    "research_science": ("research", "experiment", "hypothesis", "scientific", "evidence", "publication"),
    "product_engineering": ("manufacturing", "robotics", "engineering", "prototype", "materials", "design", "verification", "validation"),
    "safety_quality_environment": ("machine guarding", "lockout", "hazardous energy", "process safety", "industrial safety", "environmental compliance", "osha", "epa", "risk assessment"),
    "accounting_ledger": ("ledger", "bookkeeping", "debits", "credits", "accounts receivable", "accounts payable", "reconciliation", "cash flow", "budget variance"),
    "writing_communication": ("technical writing", "plain language", "documentation", "communication", "writing", "user guide", "release notes"),
    "customer_delivery": ("customer delivery", "customer support", "customer request", "onboarding", "acceptance criteria", "service level", "handoff", "support process"),
    "greenco_domain": ("greenco", "recycling campus", "material recovery", "waste processing", "off-world", "planetary settlement", "recycling facility"),
    "operations_reliability": ("monitoring", "incident", "reliability", "maintenance", "recovery", "observability", "checkpoint", "rto", "rpo"),
    "records_cataloging": ("catalog", "records", "metadata", "archive", "classification", "retention", "knowledge", "source register", "reference library", "document indexing"),
    "web_design": ("web design", "html", "css", "accessibility", "user experience", "ux", "responsive layout", "semantic html"),
}

SEED_CATEGORIES = {
    "web_design": ("User experience and accessibility", "Frontend architecture and components", "Visual design systems", "Responsive design and performance"),
    "software_engineering": ("Programming languages and runtimes", "API design and integrations", "Testing and quality assurance", "Architecture and version control"),
    "ai_agent_engineering": ("Model foundations and prompting", "Agent orchestration and tools", "Retrieval and knowledge grounding", "Evaluation and safety"),
    "system_administration": ("Linux and Windows administration", "Identity and access administration", "Backup and recovery", "Monitoring and incident response"),
    "cloud_server_operations": ("Render and cloud platforms", "Web server configuration", "Deployment and CI/CD", "Containers and runtime operations"),
    "networking": ("IP addressing and subnetting", "DNS and domain services", "Routing and switching", "Firewalls TLS and VPN"),
    "database_information": ("PostgreSQL administration", "Schema and data modeling", "Indexes and query performance", "Migrations backup and recovery"),
    "business_administration": ("Business operations and management", "Finance and planning", "Customer and vendor administration", "Policies and organizational governance"),
    "law_compliance": ("United States and Pennsylvania law", "Contracts and commercial terms", "Privacy and regulatory compliance", "Employment safety and corporate governance"),
    "intellectual_property": ("Patent research and applications", "Copyright and trademarks", "Licensing and open source", "Ownership and commercialization"),
    "product_engineering": ("Product design and CAD", "Prototyping and validation", "Materials and manufacturing", "Robotics and automation"),
    "safety_quality_environment": ("Workplace health and safety", "Quality systems and inspection", "Environmental compliance", "Risk assessment and corrective action"),
    "accounting_ledger": ("Bookkeeping and ledgers", "Tax records and reporting", "Financial controls and audits", "Cost accounting and budgets"),
    "writing_communication": ("Technical documentation", "Business communication", "Research writing and citations", "Knowledge-base publishing"),
    "records_cataloging": ("Taxonomy and classification", "Metadata and provenance", "Archives and retention", "Duplicate and lifecycle maintenance"),
    "research_science": ("Research methods and study design", "Evidence and source evaluation", "Statistics and data analysis", "Experimental validation and reproducibility"),
    "security_privacy": ("Authentication and authorization", "Encryption and key management", "Threat modeling and secure design", "Privacy and incident response"),
    "operations_reliability": ("Monitoring and observability", "Change and release management", "Disaster recovery", "Preventive maintenance"),
    "customer_delivery": ("Customer onboarding", "Service desk and support", "Service levels and fulfillment", "Feedback and issue resolution"),
    "greenco_domain": ("GreenCo Global platform", "Recycling and material recovery", "Robotics and manufacturing campus", "Space systems and settlement research"),
}


SEED_SUBCATEGORY_PAIRS = {
    "web_design": ("User research, content, and interaction design", "Frontend implementation, accessibility, and testing"),
    "software_engineering": ("Programming foundations, languages, and architecture", "Implementation, testing, packaging, and release"),
    "ai_agent_engineering": ("Models, prompts, tools, and retrieval", "Evaluation, safety, orchestration, and governance"),
    "system_administration": ("Hosts, identities, permissions, and configuration", "Services, monitoring, backup, and recovery"),
    "cloud_server_operations": ("Cloud platforms, hosting, and deployment", "TLS, observability, scaling, and resilience"),
    "networking": ("Addressing, DNS, routing, and switching", "Firewalls, VPNs, diagnostics, and change control"),
    "database_information": ("Data modeling, SQL, and transactions", "Indexes, retrieval, performance, and recovery"),
    "business_administration": ("Strategy, governance, and organization", "Finance, procurement, operations, and delivery"),
    "law_compliance": ("Jurisdiction, rights, and regulatory duties", "Contracts, filings, compliance, and legal review"),
    "intellectual_property": ("Invention, authorship, ownership, and clearance", "Patent filing, licensing, and commercialization"),
    "product_engineering": ("Requirements, design, materials, and prototyping", "Manufacturing, robotics, quality, and lifecycle"),
    "safety_quality_environment": ("Hazard identification, safeguards, and training", "Permits, monitoring, audits, and corrective action"),
    "accounting_ledger": ("Bookkeeping, ledgers, and financial statements", "Budgets, taxes, reconciliation, and internal controls"),
    "writing_communication": ("Audience, structure, style, and plain language", "Technical documentation, review, and publishing"),
    "records_cataloging": ("Taxonomy, metadata, provenance, and discovery", "Versioning, retention, deduplication, and maintenance"),
    "research_science": ("Questions, hypotheses, methods, and measurement", "Analysis, reproducibility, validation, and peer review"),
    "security_privacy": ("Identity, architecture, prevention, and privacy", "Detection, incident response, assurance, and recovery"),
    "operations_reliability": ("Monitoring, objectives, capacity, and change", "Incidents, continuity, recovery, and improvement"),
    "customer_delivery": ("Discovery, scope, requirements, and acceptance", "Onboarding, support, service levels, and feedback"),
    "greenco_domain": ("Recycling, materials, energy, and process engineering", "Robotics, manufacturing, campus, and settlement systems"),
}

DDL = (
"""CREATE TABLE IF NOT EXISTS knowledge_catalog_nodes(
 node_id UUID PRIMARY KEY, parent_id UUID REFERENCES knowledge_catalog_nodes(node_id) ON DELETE RESTRICT,
 node_type VARCHAR(24) NOT NULL CHECK(node_type IN ('domain','category','subcategory','topic')),
 slug VARCHAR(120) NOT NULL, title VARCHAR(240) NOT NULL, description TEXT,
 status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK(status IN ('active','proposed','merged','retired')),
 created_by VARCHAR(160) NOT NULL DEFAULT 'catalog_engine', metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 UNIQUE(parent_id,slug))""",
"""CREATE TABLE IF NOT EXISTS knowledge_catalog_aliases(
 alias_id UUID PRIMARY KEY, node_id UUID NOT NULL REFERENCES knowledge_catalog_nodes(node_id) ON DELETE CASCADE,
 alias VARCHAR(240) NOT NULL, normalized_alias VARCHAR(240) NOT NULL UNIQUE, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""",
"""CREATE TABLE IF NOT EXISTS knowledge_catalog_document_links(
 node_id UUID NOT NULL REFERENCES knowledge_catalog_nodes(node_id) ON DELETE CASCADE,
 document_id UUID NOT NULL REFERENCES knowledge_documents(document_id) ON DELETE RESTRICT,
 assignment_method VARCHAR(24) NOT NULL DEFAULT 'rule', confidence NUMERIC(5,4) NOT NULL DEFAULT 1,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), PRIMARY KEY(node_id,document_id))""",
"""CREATE TABLE IF NOT EXISTS knowledge_file_registry(
 file_id UUID PRIMARY KEY, relative_path TEXT NOT NULL UNIQUE, file_name VARCHAR(500) NOT NULL,
 file_kind VARCHAR(32) NOT NULL, sha256 CHAR(64) NOT NULL, size_bytes BIGINT NOT NULL,
 modified_at TIMESTAMPTZ, file_status VARCHAR(24) NOT NULL DEFAULT 'indexed'
 CHECK(file_status IN ('indexed','missing','duplicate','unsupported','quarantined')),
 document_id UUID REFERENCES knowledge_documents(document_id) ON DELETE SET NULL,
 category_node_id UUID REFERENCES knowledge_catalog_nodes(node_id) ON DELETE SET NULL,
 duplicate_of UUID REFERENCES knowledge_file_registry(file_id) ON DELETE SET NULL,
 last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), metadata JSONB NOT NULL DEFAULT '{}'::jsonb)""",
"""CREATE TABLE IF NOT EXISTS knowledge_maintenance_events(
 event_id BIGSERIAL PRIMARY KEY, event_type VARCHAR(48) NOT NULL, severity VARCHAR(16) NOT NULL DEFAULT 'info',
 object_ref TEXT, details JSONB NOT NULL DEFAULT '{}'::jsonb, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""",
"CREATE INDEX IF NOT EXISTS knowledge_catalog_parent_idx ON knowledge_catalog_nodes(parent_id,status,node_type)",
"CREATE INDEX IF NOT EXISTS knowledge_catalog_document_idx ON knowledge_catalog_document_links(document_id)",
"CREATE INDEX IF NOT EXISTS knowledge_file_hash_idx ON knowledge_file_registry(sha256)",
"CREATE INDEX IF NOT EXISTS knowledge_file_status_idx ON knowledge_file_registry(file_status,last_seen_at DESC)",
"CREATE INDEX IF NOT EXISTS knowledge_maintenance_created_idx ON knowledge_maintenance_events(created_at DESC)",
"CREATE INDEX IF NOT EXISTS knowledge_chunks_fts_idx ON knowledge_chunks USING GIN (to_tsvector('english', chunk_text))",
)

def _slug(value: str) -> str:
    return SLUG_RE.sub("-", value.casefold()).strip("-")[:120] or "untitled"

def _event(conn, event_type, object_ref=None, details=None, severity="info"):
    conn.execute(
        "INSERT INTO knowledge_maintenance_events(event_type,severity,object_ref,details) VALUES(%s,%s,%s,%s::jsonb)",
        (event_type, severity, object_ref, json.dumps(details or {})),
    )

def ensure_schema():
    # The matrix schema owns the source/document/chunk tables. Initialize it first.
    import greenco_knowledge_matrix as matrix
    matrix.ensure_schema()
    with database.connection() as conn:
        for sql in DDL:
            conn.execute(sql)
        for key, title in matrix.TOPICS:
            row = conn.execute(
                "SELECT node_id::text AS node_id FROM knowledge_catalog_nodes "
                "WHERE parent_id IS NULL AND slug=%s AND node_type='domain' LIMIT 1",
                (key,),
            ).fetchone()
            if not row:
                row = conn.execute(
                    "INSERT INTO knowledge_catalog_nodes(node_id,parent_id,node_type,slug,title,description,status) "
                    "VALUES(%s::uuid,NULL,'domain',%s,%s,%s,'active') RETURNING node_id::text AS node_id",
                    (str(uuid.uuid4()), key, title, title),
                ).fetchone()
            # Seed aliases with the stable topic key and human title.
            for alias in (key.replace("_", " "), title):
                normalized = _slug(alias)
                conn.execute(
                    "INSERT INTO knowledge_catalog_aliases(alias_id,node_id,alias,normalized_alias) "
                    "VALUES(%s::uuid,%s::uuid,%s,%s) ON CONFLICT(normalized_alias) DO NOTHING",
                    (str(uuid.uuid4()), row["node_id"], alias, normalized),
                )
            # Add a practical starter taxonomy under every domain. Stable slugs make this idempotent.
            for category_title in SEED_CATEGORIES.get(key, ()):
                category_slug = _slug(category_title)
                category = conn.execute(
                    "SELECT node_id::text AS node_id FROM knowledge_catalog_nodes "
                    "WHERE parent_id=%s::uuid AND slug=%s LIMIT 1",
                    (row["node_id"], category_slug),
                ).fetchone()
                if not category:
                    category = conn.execute(
                        "INSERT INTO knowledge_catalog_nodes(node_id,parent_id,node_type,slug,title,description,status,created_by) "
                        "VALUES(%s::uuid,%s::uuid,'category',%s,%s,%s,'active','taxonomy_seed') "
                        "RETURNING node_id::text AS node_id",
                        (str(uuid.uuid4()), row["node_id"], category_slug, category_title, category_title),
                    ).fetchone()
                conn.execute(
                    "INSERT INTO knowledge_catalog_aliases(alias_id,node_id,alias,normalized_alias) "
                    "VALUES(%s::uuid,%s::uuid,%s,%s) ON CONFLICT(normalized_alias) DO NOTHING",
                    (str(uuid.uuid4()), category["node_id"], category_title, category_slug),
                )
                # Seed a small, domain-specific second layer under each category.
                # These are active starter nodes; future AI-discovered additions remain proposed.
                for subcategory_title in SEED_SUBCATEGORY_PAIRS.get(key, ()):
                    subcategory_slug = _slug(subcategory_title)
                    subcategory = conn.execute(
                        "SELECT node_id::text AS node_id FROM knowledge_catalog_nodes "
                        "WHERE parent_id=%s::uuid AND slug=%s LIMIT 1",
                        (category["node_id"], subcategory_slug),
                    ).fetchone()
                    if not subcategory:
                        subcategory = conn.execute(
                            "INSERT INTO knowledge_catalog_nodes(node_id,parent_id,node_type,slug,title,description,status,created_by) "
                            "VALUES(%s::uuid,%s::uuid,'subcategory',%s,%s,%s,'active','taxonomy_seed') "
                            "RETURNING node_id::text AS node_id",
                            (str(uuid.uuid4()), category["node_id"], subcategory_slug,
                             subcategory_title, subcategory_title),
                        ).fetchone()
                    conn.execute(
                        "INSERT INTO knowledge_catalog_aliases(alias_id,node_id,alias,normalized_alias) "
                        "VALUES(%s::uuid,%s::uuid,%s,%s) ON CONFLICT(normalized_alias) DO NOTHING",
                        (str(uuid.uuid4()), subcategory["node_id"], subcategory_title, subcategory_slug),
                    )

def category_suggestions(text: str, *, limit: int = 3) -> list[dict]:
    if not isinstance(text, str) or len(text) > 20000:
        return []
    folded = text.casefold()
    scored = []
    for key, phrases in CATEGORY_RULES.items():
        hits = [phrase for phrase in phrases if phrase in folded]
        if hits:
            scored.append({"category": key, "confidence": min(0.99, 0.45 + 0.12 * len(hits)), "matched_rules": hits})
    return sorted(scored, key=lambda item: (-item["confidence"], item["category"]))[:max(1, min(limit, 10))]

def create_category(title: str, *, parent_slug: str | None = None, description: str = "",
                    requested_by: str = "catalog_engine", approve: bool = False) -> dict:
    if not isinstance(title, str) or not title.strip() or len(title) > 240:
        raise ValueError("Category title must be 1–240 characters.")
    if not isinstance(description, str) or len(description) > 4000:
        raise ValueError("Description is too long.")
    ensure_schema()
    with database.connection() as conn:
        parent = None
        if parent_slug:
            parent = conn.execute(
                "SELECT node_id::text AS node_id,node_type FROM knowledge_catalog_nodes WHERE slug=%s AND status='active' LIMIT 1",
                (_slug(parent_slug),),
            ).fetchone()
            if not parent:
                raise ValueError("Parent category was not found.")
        node_type = "category" if not parent or parent["node_type"] == "domain" else "subcategory"
        parent_id = parent["node_id"] if parent else None
        existing = conn.execute(
            "SELECT node_id::text AS node_id,slug,title,node_type,status FROM knowledge_catalog_nodes "
            "WHERE parent_id IS NOT DISTINCT FROM %s::uuid AND slug=%s LIMIT 1",
            (parent_id, _slug(title)),
        ).fetchone()
        if existing:
            conn.execute("UPDATE knowledge_catalog_nodes SET title=%s,description=%s,status=%s,updated_at=NOW() WHERE node_id=%s::uuid",
                         (title.strip(), description, "active" if approve else existing["status"], existing["node_id"]))
            row = dict(existing, title=title.strip())
        else:
            row = conn.execute(
                "INSERT INTO knowledge_catalog_nodes(node_id,parent_id,node_type,slug,title,description,status,created_by) "
                "VALUES(%s::uuid,%s::uuid,%s,%s,%s,%s,%s,%s) "
                "RETURNING node_id::text AS node_id,slug,title,node_type,status",
                (str(uuid.uuid4()), parent_id, node_type, _slug(title), title.strip(),
                 description, "active" if approve else "proposed", requested_by),
            ).fetchone()
        _event(conn, "category_created" if approve else "category_proposed", row["node_id"],
               {"title": title, "parent_slug": parent_slug, "requested_by": requested_by})
        return dict(row)

def catalog_tree(*, include_proposed: bool = False) -> list[dict]:
    ensure_schema()
    with database.connection() as conn:
        rows = conn.execute(
            "SELECT node_id::text AS node_id,parent_id::text AS parent_id,node_type,slug,title,description,status "
            "FROM knowledge_catalog_nodes WHERE status <> 'retired' "
            + ("" if include_proposed else "AND status='active' ") +
            "ORDER BY node_type,title"
        ).fetchall()
    nodes = [dict(row, children=[]) for row in rows]
    by_id = {node["node_id"]: node for node in nodes}
    roots = []
    for node in nodes:
        parent = by_id.get(node["parent_id"])
        (parent["children"] if parent else roots).append(node)
    return roots

def find_subcategories(query: str, *, parent_slug: str | None = None, limit: int = 10) -> list[dict]:
    """Find existing category/subcategory nodes by title, slug, description or aliases."""
    if not isinstance(query, str) or not query.strip() or len(query) > 1000:
        return []
    terms = set(_slug(query).split("-"))
    if not terms:
        return []
    limit = max(1, min(int(limit), 25))
    ensure_schema()
    with database.connection() as conn:
        rows = conn.execute(
            "SELECT n.node_id::text AS node_id,n.parent_id::text AS parent_id,n.node_type,n.slug,n.title,n.description,"
            "p.slug AS parent_slug FROM knowledge_catalog_nodes n "
            "LEFT JOIN knowledge_catalog_nodes p ON p.node_id=n.parent_id "
            "WHERE n.status='active' AND n.node_type IN ('category','subcategory','topic') "
            "AND (%s::text IS NULL OR p.slug=%s OR n.slug=%s)",
            (parent_slug, parent_slug, parent_slug),
        ).fetchall()
        aliases = conn.execute(
            "SELECT a.node_id::text AS node_id,a.normalized_alias FROM knowledge_catalog_aliases a"
        ).fetchall()
    alias_map = {}
    for alias in aliases:
        alias_map.setdefault(alias["node_id"], []).append(alias["normalized_alias"])
    ranked = []
    for row in rows:
        searchable = set(_slug(" ".join(filter(None, [row["slug"], row["title"], row["description"]]))).split("-"))
        for alias in alias_map.get(row["node_id"], []):
            searchable.update(alias.split("-"))
        overlap = terms & searchable
        if overlap:
            score = len(overlap) / max(1, len(terms))
            ranked.append({**dict(row), "score": round(score, 4), "matched_terms": sorted(overlap)})
    ranked.sort(key=lambda item: (-item["score"], item["title"]))
    return ranked[:limit]


def classify_document(document_id: str, text: str, *, requested_by: str = "catalog_engine") -> dict:
    suggestions = category_suggestions(_classification_sample(text))
    ensure_schema()
    with database.connection() as conn:
        doc = conn.execute("SELECT document_id::text AS document_id FROM knowledge_documents WHERE document_id=%s::uuid",
                           (document_id,)).fetchone()
        if not doc:
            raise ValueError("Document was not found.")
        linked = []
        for item in suggestions:
            node = conn.execute("SELECT node_id::text AS node_id FROM knowledge_catalog_nodes WHERE slug=%s AND status='active' AND parent_id IS NULL",
                                (item["category"],)).fetchone()
            if node:
                conn.execute(
                    "INSERT INTO knowledge_catalog_document_links(node_id,document_id,assignment_method,confidence) "
                    "VALUES(%s::uuid,%s::uuid,'rule',%s) ON CONFLICT(node_id,document_id) DO UPDATE SET confidence=EXCLUDED.confidence",
                    (node["node_id"], document_id, item["confidence"]),
                )
                linked.append(item)
        if not linked and text.strip():
            title = "Review: " + " ".join(text.strip().split())[:100]
            proposal = create_category(title, description="Automatically suggested from an uncategorized document; review before activation.",
                                        requested_by=requested_by, approve=False)
            _event(conn, "uncategorized_document", document_id, {"proposed_node": proposal["node_id"]}, "warning")
        _event(conn, "document_classified", document_id, {"suggestions": suggestions, "linked": linked})
    return {"document_id": document_id, "suggestions": suggestions, "linked": linked}

def scan_files() -> dict:
    ensure_schema()
    seen = set()
    stats = {"files_seen": 0, "new_or_updated": 0, "duplicates": 0, "errors": []}
    candidates = []
    for root in MANAGED_ROOTS:
        if root.exists():
            candidates.extend(p for p in root.rglob("*") if p.is_file())
    candidates = sorted(candidates)
    scan_truncated = len(candidates) > MAX_SCAN_FILES
    candidates = candidates[:MAX_SCAN_FILES]
    stats["scan_truncated"] = scan_truncated
    with database.connection() as conn:
        for path in candidates:
            rel = path.relative_to(ROOT).as_posix()
            seen.add(rel)
            stats["files_seen"] += 1
            try:
                stat = path.stat()
                kind = path.suffix.lower().lstrip(".") or "no_extension"
                if stat.st_size > 25 * 1024 * 1024:
                    digest = "0" * 64
                    status = "unsupported"
                else:
                    raw = path.read_bytes()
                    digest = hashlib.sha256(raw).hexdigest()
                    status = "indexed" if kind in SUPPORTED_FILE_KINDS else "unsupported"
                existing = conn.execute("SELECT file_id::text AS file_id,sha256 FROM knowledge_file_registry WHERE relative_path=%s",
                                         (rel,)).fetchone()
                file_id = existing["file_id"] if existing else str(uuid.uuid4())
                conn.execute(
                    "INSERT INTO knowledge_file_registry(file_id,relative_path,file_name,file_kind,sha256,size_bytes,modified_at,file_status,last_seen_at) "
                    "VALUES(%s::uuid,%s,%s,%s,%s,%s,to_timestamp(%s),%s,NOW()) "
                    "ON CONFLICT(relative_path) DO UPDATE SET file_name=EXCLUDED.file_name,file_kind=EXCLUDED.file_kind,"
                    "sha256=EXCLUDED.sha256,size_bytes=EXCLUDED.size_bytes,modified_at=EXCLUDED.modified_at,"
                    "file_status=EXCLUDED.file_status,last_seen_at=NOW()",
                    (file_id, rel, path.name, kind, digest, stat.st_size, stat.st_mtime, status),
                )
                doc = conn.execute(
                    "SELECT document_id::text AS document_id FROM knowledge_documents "
                    "WHERE metadata->>'repository_path'=%s AND document_status='active' "
                    "ORDER BY created_at DESC LIMIT 1", (rel,)
                ).fetchone()
                if doc:
                    conn.execute("UPDATE knowledge_file_registry SET document_id=%s::uuid WHERE relative_path=%s",
                                 (doc["document_id"], rel))
                    category = conn.execute(
                        "SELECT node_id::text AS node_id FROM knowledge_catalog_document_links "
                        "WHERE document_id=%s::uuid ORDER BY confidence DESC LIMIT 1", (doc["document_id"],)
                    ).fetchone()
                    if category:
                        conn.execute("UPDATE knowledge_file_registry SET category_node_id=%s::uuid WHERE relative_path=%s",
                                     (category["node_id"], rel))
                if not existing or existing["sha256"] != digest:
                    stats["new_or_updated"] += 1
            except (OSError, ValueError) as exc:
                stats["errors"].append({"path": rel, "error": type(exc).__name__})
        # Mark missing only after a complete scan. A capped/partial scan must
        # never mislabel files beyond the cap as deleted or missing.
        if not scan_truncated:
            registered = conn.execute("SELECT file_id::text AS file_id,relative_path FROM knowledge_file_registry").fetchall()
            for row in registered:
                if any(row["relative_path"].startswith(root.relative_to(ROOT).as_posix() + "/") for root in MANAGED_ROOTS) and row["relative_path"] not in seen:
                    conn.execute("UPDATE knowledge_file_registry SET file_status='missing' WHERE file_id=%s::uuid", (row["file_id"],))
                    _event(conn, "file_missing", row["relative_path"], {}, "warning")
        else:
            stats["missing_marking_skipped"] = True
        # Recompute duplicate flags from the current scan so changed files can recover.
        conn.execute("UPDATE knowledge_file_registry SET file_status='indexed',duplicate_of=NULL WHERE file_status='duplicate'")
        duplicates = conn.execute(
            "SELECT sha256,COUNT(*) AS n FROM knowledge_file_registry WHERE file_status='indexed' "
            "GROUP BY sha256 HAVING COUNT(*)>1"
        ).fetchall()
        for group in duplicates:
            files = conn.execute("SELECT file_id::text AS file_id,relative_path,document_id::text AS document_id FROM knowledge_file_registry WHERE sha256=%s AND file_status='indexed' ORDER BY relative_path",
                                 (group["sha256"],)).fetchall()
            canonical = files[0]["file_id"]
            for duplicate in files[1:]:
                conn.execute("UPDATE knowledge_file_registry SET file_status='duplicate',duplicate_of=%s::uuid WHERE file_id=%s::uuid",
                             (canonical, duplicate["file_id"]))
                # Hash matches are candidates only. Never change retrieval status here:
                # a Librarian comparison must read both files and verify byte equality.
                _event(conn, "exact_duplicate_candidate_detected", duplicate["relative_path"],
                       {"canonical_file_id": canonical, "sha256": group["sha256"],
                        "document_id": duplicate.get("document_id"),
                        "comparison_required": True, "deleted": False}, "info")
                stats["duplicates"] += 1
        _event(conn, "file_scan_completed", None, stats, "warning" if stats["errors"] else "info")
    return stats

def _compare_files_exact(canonical_path: Path, duplicate_path: Path) -> dict:
    """Read both files and verify exact byte equality; hashes alone are never proof."""
    try:
        canonical = canonical_path.read_bytes()
        duplicate = duplicate_path.read_bytes()
    except OSError as exc:
        return {"verified": False, "reason": "read_failed", "error": type(exc).__name__}
    canonical_hash = hashlib.sha256(canonical).hexdigest()
    duplicate_hash = hashlib.sha256(duplicate).hexdigest()
    exact = canonical == duplicate and canonical_hash == duplicate_hash
    return {
        "verified": exact,
        "reason": "exact_byte_match" if exact else "content_differs",
        "canonical_sha256": canonical_hash,
        "duplicate_sha256": duplicate_hash,
        "canonical_bytes": len(canonical),
        "duplicate_bytes": len(duplicate),
    }


def cleanup_verified_duplicate_files(*, limit: int = 100, delete_verified: bool = False) -> dict:
    """Compare flagged file pairs and delete only verified, unreferenced byte-identical copies.

    A hash match is only a candidate. The function reads both complete files and
    requires byte-for-byte equality and the same file kind, then confirms the
    canonical file still exists,
    and refuses deletion if either file is linked to a Matrix document or source
    provenance. With delete_verified=False it performs comparison/reporting only.
    """
    if not isinstance(delete_verified, bool):
        raise ValueError("delete_verified must be a boolean.")
    ensure_schema()
    limit = max(1, min(int(limit), 500))
    report = {"candidates_checked": 0, "verified_duplicates": 0,
              "deleted_files": 0, "retained_referenced": 0, "errors": []}
    with database.connection() as conn:
        candidates = conn.execute(
            """SELECT d.file_id::text AS duplicate_id,d.relative_path AS duplicate_path,
                      d.file_kind AS duplicate_kind,d.sha256 AS duplicate_sha256,
                      c.file_id::text AS canonical_id,c.relative_path AS canonical_path,
                      c.file_kind AS canonical_kind,c.sha256 AS canonical_sha256,
                      d.document_id::text AS duplicate_document_id,
                      c.document_id::text AS canonical_document_id
               FROM knowledge_file_registry d
               JOIN knowledge_file_registry c ON c.file_id=d.duplicate_of
               WHERE d.file_status='duplicate' AND c.file_status='indexed'
               ORDER BY d.relative_path LIMIT %s""",
            (limit,),
        ).fetchall()
        for item in candidates:
            report["candidates_checked"] += 1
            duplicate_path = (ROOT / item["duplicate_path"]).resolve()
            canonical_path = (ROOT / item["canonical_path"]).resolve()
            try:
                if not any(root.resolve() in duplicate_path.parents for root in MANAGED_ROOTS):
                    raise ValueError("duplicate path is outside managed roots")
                if not any(root.resolve() in canonical_path.parents for root in MANAGED_ROOTS):
                    raise ValueError("canonical path is outside managed roots")
                if item["duplicate_kind"] != item["canonical_kind"]:
                    report["errors"].append({"path": item["duplicate_path"], "reason": "different_file_kinds"})
                    continue
                comparison = _compare_files_exact(canonical_path, duplicate_path)
                if not comparison["verified"]:
                    report["errors"].append({"path": item["duplicate_path"], "reason": comparison["reason"]})
                    continue
                if (comparison["canonical_sha256"] != item["canonical_sha256"]
                        or comparison["duplicate_sha256"] != item["duplicate_sha256"]):
                    report["errors"].append({"path": item["duplicate_path"], "reason": "registry_hash_mismatch"})
                    continue
                report["verified_duplicates"] += 1
                # Do not remove any file with document/source provenance. A future
                # reviewed migration can reconcile those references explicitly.
                linked_documents = conn.execute(
                    """SELECT COUNT(*) AS n FROM knowledge_documents
                       WHERE metadata->>'repository_path' IN (%s,%s)""",
                    (item["duplicate_path"], item["canonical_path"]),
                ).fetchone()["n"]
                linked_sources = conn.execute(
                    """SELECT COUNT(*) AS n FROM knowledge_sources
                       WHERE metadata->>'repository_path' IN (%s,%s)""",
                    (item["duplicate_path"], item["canonical_path"]),
                ).fetchone()["n"]
                if (linked_documents or linked_sources or item["duplicate_document_id"]
                        or item["canonical_document_id"]):
                    report["retained_referenced"] += 1
                    _event(conn, "verified_duplicate_retained_for_provenance", item["duplicate_path"],
                           {"canonical_path": item["canonical_path"], "comparison": comparison,
                            "linked_document_count": linked_documents,
                            "linked_source_count": linked_sources, "deleted": False}, "warning")
                    continue
                if delete_verified:
                    duplicate_path.unlink()
                    # Keep the registry row and comparison evidence as a tombstone.
                    conn.execute(
                        "UPDATE knowledge_file_registry SET file_status='duplicate',last_seen_at=NOW(),"
                        "metadata=metadata || %s::jsonb WHERE file_id=%s::uuid",
                        (json.dumps({"verified_duplicate_deleted": True,
                                     "canonical_file_id": item["canonical_id"],
                                     "comparison": comparison}), item["duplicate_id"]),
                    )
                    _event(conn, "verified_duplicate_file_deleted", item["duplicate_path"],
                           {"canonical_path": item["canonical_path"], "comparison": comparison,
                            "physical_file_deleted": True, "registry_tombstone_retained": True}, "warning")
                    report["deleted_files"] += 1
                else:
                    _event(conn, "verified_duplicate_file_ready", item["duplicate_path"],
                           {"canonical_path": item["canonical_path"], "comparison": comparison,
                            "deletion_requested": False}, "info")
            except (OSError, ValueError) as exc:
                report["errors"].append({"path": item["duplicate_path"], "reason": type(exc).__name__})
                _event(conn, "duplicate_comparison_error", item["duplicate_path"],
                       {"error": type(exc).__name__}, "warning")
    report["complete"] = not report["errors"]
    report["deletion_enabled"] = bool(delete_verified)
    return report


def maintenance_report(*, limit: int = 100) -> dict:
    ensure_schema()
    limit = max(1, min(int(limit), 500))
    with database.connection() as conn:
        counts = {
            "files": conn.execute("SELECT COUNT(*) AS n FROM knowledge_file_registry").fetchone()["n"],
            "missing_files": conn.execute("SELECT COUNT(*) AS n FROM knowledge_file_registry WHERE file_status='missing'").fetchone()["n"],
            "duplicate_files": conn.execute("SELECT COUNT(*) AS n FROM knowledge_file_registry WHERE file_status='duplicate'").fetchone()["n"],
            "unsupported_files": conn.execute("SELECT COUNT(*) AS n FROM knowledge_file_registry WHERE file_status='unsupported'").fetchone()["n"],
            "exact_duplicate_document_groups": conn.execute(
                "SELECT COUNT(*) AS n FROM (SELECT content_sha256 FROM knowledge_documents "
                "WHERE document_status='active' GROUP BY content_sha256 "
                "HAVING COUNT(DISTINCT source_id)>1) duplicate_groups"
            ).fetchone()["n"],
            "exact_duplicate_document_records": conn.execute(
                "SELECT COALESCE(SUM(record_count-1),0) AS n FROM (SELECT COUNT(DISTINCT source_id) AS record_count "
                "FROM knowledge_documents WHERE document_status='active' GROUP BY content_sha256 "
                "HAVING COUNT(DISTINCT source_id)>1) duplicate_groups"
            ).fetchone()["n"],
            "exact_duplicate_chunk_groups": conn.execute(
                "SELECT COUNT(*) AS n FROM (SELECT k.content_sha256 FROM knowledge_chunks k "
                "JOIN knowledge_documents d ON d.document_id=k.document_id "
                "WHERE d.document_status='active' GROUP BY k.content_sha256 "
                "HAVING COUNT(DISTINCT d.document_id)>1) duplicate_chunk_groups"
            ).fetchone()["n"],
            "agent_notes_pending_review": conn.execute("SELECT COUNT(*) AS n FROM knowledge_agent_note_staging WHERE status='pending_review'").fetchone()["n"],
            "agent_notes_quarantined": conn.execute("SELECT COUNT(*) AS n FROM knowledge_agent_note_staging WHERE status='quarantined'").fetchone()["n"],
            "agent_notes_approved": conn.execute("SELECT COUNT(*) AS n FROM knowledge_agent_note_staging WHERE status='approved'").fetchone()["n"],
            "proposed_categories": conn.execute("SELECT COUNT(*) AS n FROM knowledge_catalog_nodes WHERE status='proposed'").fetchone()["n"],
            "uncategorized_documents": conn.execute("SELECT COUNT(*) AS n FROM knowledge_documents d WHERE NOT EXISTS "
                "(SELECT 1 FROM knowledge_catalog_document_links l WHERE l.document_id=d.document_id) AND d.document_status='active'").fetchone()["n"],
        }
        duplicate_candidates = conn.execute(
            "SELECT d.content_sha256,COUNT(DISTINCT d.source_id) AS source_count,"
            "array_agg(DISTINCT s.canonical_url ORDER BY s.canonical_url) AS source_urls "
            "FROM knowledge_documents d JOIN knowledge_sources s ON s.source_id=d.source_id "
            "WHERE d.document_status='active' GROUP BY d.content_sha256 "
            "HAVING COUNT(DISTINCT d.source_id)>1 ORDER BY source_count DESC LIMIT 25"
        ).fetchall()
        events = conn.execute("SELECT event_type,severity,object_ref,details,created_at FROM knowledge_maintenance_events ORDER BY created_at DESC LIMIT %s",
                              (limit,)).fetchall()
    return {"version": VERSION, "counts": counts,
            "exact_duplicate_document_candidates": [dict(x) for x in duplicate_candidates],
            "recent_events": [dict(e) for e in events],
            "maintenance_policy": ("hash matches are candidates only; cleanup reads and compares complete file bytes "
                                   "and requires matching file kinds and registry hashes; only explicitly requested, "
                                   "verified, unreferenced exact copies may be deleted; all Matrix-linked files and "
                                   "source/document/chunk provenance are retained; every comparison and deletion is audited")}

def search_catalog(query: str, *, limit: int = 10, category_slug: str | None = None,
                   jurisdiction_code: str | None = None) -> list[dict]:
    if not isinstance(query, str) or not query.strip() or len(query) > 2000:
        return []
    limit = max(1, min(int(limit), 20))
    ensure_schema()
    with database.connection() as conn:
        rows = conn.execute(
            """SELECT c.chunk_id::text AS chunk_id,d.document_id::text AS document_id,d.title,
                      c.chunk_text,s.canonical_url,s.publisher,s.authority_level,s.jurisdiction_code,
                      s.version_label,s.retrieved_at,ts_rank_cd(to_tsvector('english',c.chunk_text),
                      plainto_tsquery('english',%s)) AS rank
               FROM knowledge_chunks c
               JOIN knowledge_documents d ON d.document_id=c.document_id
               JOIN knowledge_sources s ON s.source_id=d.source_id
               WHERE d.document_status='active' AND s.review_status='approved'
                 AND to_tsvector('english',c.chunk_text) @@ plainto_tsquery('english',%s)
                 AND (%s::text IS NULL OR s.jurisdiction_code IS NULL OR s.jurisdiction_code IN ('GLOBAL',%s))
                 AND (%s::text IS NULL OR EXISTS (
                     WITH RECURSIVE requested_ancestors AS (
                       SELECT node_id,parent_id FROM knowledge_catalog_nodes WHERE slug=%s AND status='active'
                       UNION ALL
                       SELECT p.node_id,p.parent_id FROM knowledge_catalog_nodes p
                       JOIN requested_ancestors a ON a.parent_id=p.node_id
                     )
                     SELECT 1 FROM knowledge_catalog_document_links l
                     JOIN requested_ancestors a ON a.node_id=l.node_id
                     WHERE l.document_id=d.document_id))
               ORDER BY rank DESC,s.retrieved_at DESC LIMIT %s""",
            (query, query, jurisdiction_code, jurisdiction_code, category_slug, category_slug, limit),
        ).fetchall()
    return [{"document_id": r["document_id"], "chunk_id": r["chunk_id"], "title": r["title"],
             "excerpt": r["chunk_text"][:1200], "source": r["canonical_url"], "publisher": r["publisher"],
             "authority_level": r["authority_level"], "jurisdiction_code": r["jurisdiction_code"],
             "version": r["version_label"], "retrieved_at": r["retrieved_at"].isoformat(),
             "score": float(r["rank"])} for r in rows]

def handle_operation(job: dict) -> dict:
    payload = job.get("payload") or {}
    if not isinstance(payload, dict):
        raise ValueError("Work-order payload must be an object.")
    op = payload.get("operation")
    ref = job.get("work_order_id", "catalog-worker")
    if op == "catalog_tree":
        result = catalog_tree(include_proposed=bool(payload.get("include_proposed", False)))
    elif op == "create_category":
        result = create_category(payload.get("title", ""), parent_slug=payload.get("parent_slug"),
                                 description=payload.get("description", ""),
                                 requested_by=payload.get("requested_by", "coordinator"),
                                 approve=bool(payload.get("approve", False)))
    elif op == "find_subcategories":
        result = find_subcategories(payload.get("query", ""), parent_slug=payload.get("parent_slug"),
                                    limit=payload.get("limit", 10))
    elif op == "classify_document":
        result = classify_document(payload.get("document_id", ""), payload.get("text", ""),
                                   requested_by=payload.get("requested_by", "catalog_engine"))
    elif op == "scan_files":
        result = scan_files()
    elif op == "cleanup_verified_duplicate_files":
        delete_verified = payload.get("delete_verified", False)
        if not isinstance(delete_verified, bool):
            raise ValueError("delete_verified must be a boolean.")
        result = cleanup_verified_duplicate_files(
            limit=payload.get("limit", 100),
            delete_verified=delete_verified,
        )
    elif op == "maintenance_report":
        result = maintenance_report(limit=payload.get("limit", 100))
    elif op == "catalog_search":
        result = search_catalog(payload.get("query", ""), limit=payload.get("limit", 10),
                                category_slug=payload.get("category_slug"),
                                jurisdiction_code=payload.get("jurisdiction_code"))
    elif op == "category_suggestions":
        result = category_suggestions(payload.get("text", ""))
    else:
        raise ValueError("Unsupported knowledge catalog operation.")
    return {"verified": True, "completion_kind": "knowledge_catalog_" + op,
            "result": result, "evidence_ref": "knowledge-catalog:" + str(ref)}
