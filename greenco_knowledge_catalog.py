"""Catalog and non-destructive maintenance layer for the GreenCo knowledge matrix.

The catalog is an index over knowledge records and managed source files. It never
executes retrieved material and never deletes or moves source files automatically.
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
    "ethics_morality": ("ethics", "morality", "moral philosophy", "religious reference", "moral reasoning", "virtue ethics", "justice", "mercy", "stewardship"),
    "intellectual_property": ("patent", "copyright", "trademark", "licensing", "license", "intellectual property"),
    "security_privacy": ("security", "privacy", "authentication", "authorization", "encryption", "vulnerability"),
    "research_science": ("research", "experiment", "hypothesis", "scientific", "evidence", "publication", "genetics", "genomics", "genome", "dna", "rna", "bioinformatics"),
    "product_engineering": ("manufacturing", "robotics", "engineering", "prototype", "materials", "design", "verification", "validation"),
    "safety_quality_environment": ("machine guarding", "lockout", "hazardous energy", "process safety", "industrial safety", "environmental compliance", "osha", "epa", "risk assessment"),
    "accounting_ledger": ("ledger", "bookkeeping", "debits", "credits", "accounts receivable", "accounts payable", "reconciliation", "cash flow", "budget variance"),
    "writing_communication": ("technical writing", "plain language", "documentation", "communication", "writing", "user guide", "release notes"),
    "customer_delivery": ("customer delivery", "customer support", "customer request", "onboarding", "acceptance criteria", "service level", "handoff", "support process"),
    "greenco_domain": ("greenco", "recycling campus", "material recovery", "waste processing", "off-world", "planetary settlement", "recycling facility"),
    "operations_reliability": ("monitoring", "incident", "reliability", "maintenance", "recovery", "observability", "checkpoint", "rto", "rpo"),
    "records_cataloging": ("catalog", "records", "metadata", "archive", "classification", "retention", "knowledge", "source register", "reference library", "document indexing"),
    "web_design": ("web design", "html", "css", "accessibility", "user experience", "ux", "responsive layout", "semantic html"),
    "mathematics_quantitative_reasoning": ("mathematics", "calculus", "algebra", "linear algebra", "differential equation", "quantitative reasoning"),
    "physics": ("physics", "mechanics", "thermodynamics", "electromagnetism", "relativity", "quantum theory", "quantum mechanics"),
    "astronomy_astrophysics": ("astronomy", "astrophysics", "cosmology", "stellar", "galactic", "exoplanet"),
    "space_planetary_science": ("space science", "planetary science", "orbital mechanics", "space weather", "heliophysics", "planetary"),
    "chemistry": ("chemistry", "organic chemistry", "inorganic chemistry", "chemical reaction", "spectroscopy", "biochemistry"),
    "biology_life_sciences": ("biology", "cell biology", "molecular biology", "microbiology", "physiology", "evolution"),
    "genetics_genomics": ("genetics", "genomics", "genome", "dna", "rna", "inheritance", "bioinformatics"),
    "neuroscience": ("neuroscience", "neural", "brain", "nervous system", "neuron"),
    "medicine_health_science": ("medical research", "health science", "epidemiology", "public health", "clinical evidence"),
    "earth_geosciences": ("geology", "geophysics", "geochemistry", "hydrology", "earth science", "soil science"),
    "climate_environmental_science": ("climate science", "climatology", "environmental science", "atmospheric science", "climate change"),
    "oceanography": ("oceanography", "ocean current", "marine science", "seawater"),
    "ecology": ("ecology", "ecosystem", "biodiversity", "conservation biology", "habitat"),
    "computer_science": ("computer science", "algorithm", "computational theory", "data structure", "machine learning"),
    "engineering_applied_science": ("engineering", "aerospace engineering", "civil engineering", "electrical engineering", "mechanical engineering"),
    "materials_science": ("materials science", "material properties", "metallurgy", "polymer science", "composite material"),
    "agriculture_food_science": ("agriculture", "agronomy", "food science", "plant science", "animal science", "forestry"),
    "social_behavioral_science": ("social science", "behavioral science", "psychology", "sociology", "anthropology", "linguistics"),
    "interdisciplinary_research": ("interdisciplinary", "systems science", "complexity science", "cross-disciplinary"),
    "scientific_programming": ("scientific programming", "scientific computing", "numerical simulation", "computational physics", "simulation model"),
    "statistics": ("statistics", "statistical analysis", "probability", "statistical power", "uncertainty quantification"),
    "research_methods": ("research methods", "study design", "literature review", "reproducibility", "peer review"),
    "critical_thinking": ("critical thinking", "falsifiability", "competing hypothesis", "alternative explanation", "dimensional analysis"),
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
    "ethics_morality": ("Moral philosophy and ethical frameworks", "Justice, fairness, and stewardship", "Religious and philosophical reference sources", "Interpretation, context, and ethical review"),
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
    "mathematics_quantitative_reasoning": ("Mathematical foundations and logic", "Calculus, algebra, and applied mathematics", "Probability, statistics, and uncertainty", "Numerical analysis and optimization"),
    "physics": ("Classical and applied physics", "Theoretical and modern physics", "Thermodynamics and electromagnetism", "Quantum, nuclear, and particle physics"),
    "astronomy_astrophysics": ("Observational astronomy", "Stellar and galactic astrophysics", "Cosmology and exoplanets", "Astrophysical data and instruments"),
    "space_planetary_science": ("Planetary science and geology", "Orbital mechanics and astrodynamics", "Space environment and heliophysics", "Spacecraft systems and exploration concepts"),
    "chemistry": ("General, organic, and inorganic chemistry", "Physical and analytical chemistry", "Biochemistry and materials chemistry", "Chemical measurement and spectroscopy"),
    "biology_life_sciences": ("Cell and molecular biology", "Evolution and organismal biology", "Microbiology and immunology", "Physiology and systems biology"),
    "genetics_genomics": ("Classical and population genetics", "Molecular genetics and genomics", "Sequencing and bioinformatics", "Human, plant, and conservation genetics"),
    "neuroscience": ("Neurobiology and neural systems", "Cognition and behavior", "Computational neuroscience", "Neuroscience methods and ethics"),
    "medicine_health_science": ("Public health and epidemiology", "Biomedical research", "Clinical evidence literacy", "Health systems and research ethics"),
    "earth_geosciences": ("Geology and geophysics", "Hydrology and water systems", "Soil and geochemical science", "Earth observation and geospatial methods"),
    "climate_environmental_science": ("Climate systems and modeling", "Atmospheric and weather science", "Environmental chemistry and monitoring", "Mitigation, adaptation, and impacts"),
    "oceanography": ("Physical and chemical oceanography", "Marine geology and geophysics", "Marine biology and ecosystems", "Ocean observation and modeling"),
    "ecology": ("Population and community ecology", "Ecosystems and biodiversity", "Conservation and restoration", "Ecological data and field methods"),
    "computer_science": ("Algorithms and computational theory", "Data systems and architecture", "Artificial intelligence and machine learning", "Computer systems and security"),
    "engineering_applied_science": ("Mechanical and industrial engineering", "Electrical and computer engineering", "Civil, chemical, and aerospace engineering", "Systems, robotics, and energy engineering"),
    "materials_science": ("Metals, ceramics, and polymers", "Composites and advanced materials", "Material characterization and testing", "Materials processing and lifecycle"),
    "agriculture_food_science": ("Agronomy and crop science", "Animal science and welfare", "Food chemistry and processing", "Forestry, fisheries, and resource systems"),
    "social_behavioral_science": ("Psychology and behavioral research", "Sociology and anthropology", "Economics and social systems", "Human-subject methods and research ethics"),
    "interdisciplinary_research": ("Complexity and systems science", "Cross-disciplinary methods", "Emerging technologies and applications", "Integrated modeling and evidence"),
    "scientific_programming": ("Scientific software and data workflows", "Numerical methods and simulation", "Model validation and reproducibility", "Visualization and computational experiments"),
    "statistics": ("Probability and statistical foundations", "Study design and inference", "Regression and multivariate analysis", "Uncertainty and statistical computing"),
    "research_methods": ("Research questions and hypotheses", "Study design and measurement", "Evidence synthesis and literature review", "Reproducibility and peer review"),
    "critical_thinking": ("Logic and argument analysis", "Falsifiability and competing explanations", "Bias, confounding, and uncertainty", "Dimensional checks and model critique"),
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
    "ethics_morality": ("Moral principles, ethical frameworks, and source traditions", "Contextual interpretation, stewardship, and human review"),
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
    "mathematics_quantitative_reasoning": ("Foundations, proof, and symbolic reasoning", "Applied mathematics, numerical methods, and modeling"),
    "physics": ("Measurement, mechanics, and physical laws", "Theory, mathematical models, and experimental tests"),
    "astronomy_astrophysics": ("Observation, instruments, and astronomical data", "Stellar evolution, galaxies, and cosmology"),
    "space_planetary_science": ("Planets, moons, and small bodies", "Orbital environments, exploration, and spacecraft concepts"),
    "chemistry": ("Chemical structure, bonding, and reactions", "Analysis, synthesis concepts, and measurement"),
    "biology_life_sciences": ("Molecules, cells, and organisms", "Evolution, ecology, and biological systems"),
    "genetics_genomics": ("Inheritance, variation, and populations", "Molecular data, sequencing, and responsible interpretation"),
    "neuroscience": ("Neural structure and signaling", "Cognition, behavior, and computational models"),
    "medicine_health_science": ("Population evidence and prevention", "Biomedical evidence and clinical research literacy"),
    "earth_geosciences": ("Earth materials and internal processes", "Surface systems, water, and geophysical observation"),
    "climate_environmental_science": ("Climate processes and projections", "Environmental observation, impacts, and mitigation"),
    "oceanography": ("Ocean circulation and chemistry", "Marine ecosystems, geology, and observation"),
    "ecology": ("Species, populations, and communities", "Ecosystem function, conservation, and restoration"),
    "computer_science": ("Theory, algorithms, and data structures", "Systems, AI, software, and computational methods"),
    "engineering_applied_science": ("Engineering requirements and design", "Analysis, prototyping, verification, and safety"),
    "materials_science": ("Structure, properties, and characterization", "Processing, performance, and lifecycle"),
    "agriculture_food_science": ("Crops, animals, and natural resources", "Food systems, processing, and safety"),
    "social_behavioral_science": ("Theory, observation, and measurement", "Study design, analysis, and research ethics"),
    "interdisciplinary_research": ("Integrated questions and methods", "Cross-domain models and validation"),
    "scientific_programming": ("Scientific code and data engineering", "Simulation, numerical stability, and validation"),
    "statistics": ("Probability, estimation, and inference", "Experimental design, uncertainty, and model checking"),
    "research_methods": ("Question formation and study design", "Evidence synthesis, replication, and reporting"),
    "critical_thinking": ("Reasoning, logic, and source evaluation", "Falsifiability, alternatives, and uncertainty"),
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


def verify_catalog_schema() -> dict:
    """Verify catalog tables through the dedicated read-only Clone Matrix role."""
    import greenco_knowledge_matrix as matrix
    matrix.require_clone_owner()
    if not database.matrix_read_only_enabled():
        raise RuntimeError("Dedicated Matrix read-only database URL is not configured.")
    required = tuple(table for schema, table in database.MATRIX_READ_TABLES if schema == "public")
    with database.matrix_read_only_connection() as conn:
        missing = []
        for table in required:
            row = conn.execute("SELECT to_regclass(%s) AS relation", (table,)).fetchone()
            if not row or row["relation"] is None:
                missing.append(table)
    if missing:
        raise RuntimeError("Librarian catalog schema is incomplete: " + ",".join(missing))
    return {"ready": True, "read_only": True, "checked_tables": list(required)}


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
                    requested_by: str = "catalog_engine", approve: bool = False,
                    approved_by: str | None = None, approval_ref: str | None = None) -> dict:
    if not isinstance(title, str) or not title.strip() or len(title) > 240:
        raise ValueError("Category title must be 1–240 characters.")
    if not isinstance(description, str) or len(description) > 4000:
        raise ValueError("Description is too long.")
    if not isinstance(approve, bool):
        raise ValueError("approve must be a boolean.")
    if approve:
        if not isinstance(approved_by, str) or not approved_by.strip() or len(approved_by) > 160:
            raise ValueError("An approving owner identity is required to activate a category.")
        if not isinstance(approval_ref, str) or not approval_ref.strip() or len(approval_ref) > 200:
            raise ValueError("An owner approval reference is required to activate a category.")
        try:
            approval_ref = str(uuid.UUID(approval_ref))
        except (ValueError, TypeError, AttributeError):
            raise ValueError("A valid approved work-order UUID is required to activate a category.")
    ensure_schema()
    with database.connection() as conn:
        if approve:
            approval = conn.execute(
                "SELECT approval_id FROM concierge_work_order_approval_audit "
                "WHERE work_order_id=%s::uuid AND approved_by=%s AND action='approved' LIMIT 1",
                (approval_ref, approved_by.strip()),
            ).fetchone()
            if not approval:
                raise PermissionError("Category activation requires a matching approved work-order audit record.")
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
            row = dict(
                existing,
                title=title.strip(),
                description=description,
                status="active" if approve else existing["status"],
            )
        else:
            row = conn.execute(
                "INSERT INTO knowledge_catalog_nodes(node_id,parent_id,node_type,slug,title,description,status,created_by) "
                "VALUES(%s::uuid,%s::uuid,%s,%s,%s,%s,%s,%s) "
                "RETURNING node_id::text AS node_id,slug,title,node_type,status",
                (str(uuid.uuid4()), parent_id, node_type, _slug(title), title.strip(),
                 description, "active" if approve else "proposed", requested_by),
            ).fetchone()
        _event(conn, ("category_activated" if existing else "category_created") if approve else "category_proposed", row["node_id"],
               {"title": title, "parent_slug": parent_slug, "requested_by": requested_by,
             "approved_by": approved_by if approve else None,
             "approval_ref": approval_ref if approve else None})
        return dict(row)

def retire_category(slug: str, *, approved_by: str, approval_ref: str,
                   requested_by: str = "coordinator") -> dict:
    """Retire a taxonomy node without deleting records, files, or document links.

    A durable owner-approved work-order reference is mandatory. Domain roots and
    nodes with active children cannot be retired until their taxonomy is reconciled.
    """
    if not isinstance(slug, str) or not slug.strip() or len(slug) > 120:
        raise ValueError("A valid category slug is required.")
    if not isinstance(approved_by, str) or not approved_by.strip() or len(approved_by) > 160:
        raise ValueError("An approving owner identity is required.")
    if not isinstance(approval_ref, str) or not approval_ref.strip() or len(approval_ref) > 200:
        raise ValueError("An owner approval reference is required.")
    try:
        approval_ref = str(uuid.UUID(approval_ref))
    except (ValueError, TypeError, AttributeError):
        raise ValueError("A valid approved work-order UUID is required.")
    ensure_schema()
    with database.connection() as conn:
        approval = conn.execute(
            "SELECT approval_id FROM concierge_work_order_approval_audit "
            "WHERE work_order_id=%s::uuid AND approved_by=%s AND action='approved' LIMIT 1",
            (approval_ref, approved_by.strip()),
        ).fetchone()
        if not approval:
            raise PermissionError("Section retirement requires a matching approved work-order audit record.")
        nodes = conn.execute(
            "SELECT node_id::text AS node_id,node_type,title,status FROM knowledge_catalog_nodes "
            "WHERE slug=%s AND status <> 'retired' ORDER BY created_at LIMIT 2",
            (_slug(slug),),
        ).fetchall()
        if len(nodes) != 1:
            raise ValueError("Category slug must identify exactly one non-retired node.")
        target = nodes[0]
        if target["node_type"] == "domain":
            raise ValueError("Domain roots cannot be retired through the category operation.")
        children = conn.execute(
            "SELECT COUNT(*) AS n FROM knowledge_catalog_nodes WHERE parent_id=%s::uuid AND status='active'",
            (target["node_id"],),
        ).fetchone()["n"]
        if children:
            raise ValueError("Reconcile or retire active child sections before retiring this section.")
        conn.execute(
            "UPDATE knowledge_catalog_nodes SET status='retired',updated_at=NOW() WHERE node_id=%s::uuid",
            (target["node_id"],),
        )
        _event(conn, "category_retired", target["node_id"], {
            "slug": _slug(slug), "title": target["title"],
            "requested_by": requested_by, "approved_by": approved_by,
            "approval_ref": approval_ref, "physical_delete": False,
        }, "warning")
        return {"node_id": target["node_id"], "slug": _slug(slug),
                "title": target["title"], "status": "retired",
                "physical_delete": False, "approval_ref": approval_ref}

def catalog_tree(*, include_proposed: bool = False) -> list[dict]:
    verify_catalog_schema()
    with database.matrix_read_only_connection() as conn:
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

def open_section(slug: str, *, limit: int = 50) -> dict:
    """Open an active catalog section and return its approved, linked knowledge records."""
    import greenco_knowledge_matrix as matrix
    matrix.require_clone_owner()
    if not isinstance(slug, str) or not slug.strip() or len(slug) > 120:
        raise ValueError("A valid section slug is required.")
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        raise ValueError("Section result limit must be an integer.") from None
    if isinstance(limit, bool) or not 1 <= limit <= 100:
        raise ValueError("Section result limit must be from 1 to 100.")
    verify_catalog_schema()
    normalized = _slug(slug)
    with database.matrix_read_only_connection() as conn:
        section = conn.execute(
            "SELECT node_id::text AS node_id,parent_id::text AS parent_id,node_type,slug,title,description,status "
            "FROM knowledge_catalog_nodes WHERE slug=%s AND status='active' LIMIT 1",
            (normalized,),
        ).fetchone()
        if not section:
            raise ValueError("Active knowledge section was not found.")
        documents = conn.execute(
            """WITH RECURSIVE section_tree AS (
                   SELECT node_id FROM knowledge_catalog_nodes WHERE node_id=%s::uuid
                   UNION ALL
                   SELECT child.node_id FROM knowledge_catalog_nodes child
                   JOIN section_tree parent ON child.parent_id=parent.node_id
                   WHERE child.status='active'
               )
               SELECT DISTINCT d.document_id::text AS document_id,d.title,
                      s.canonical_url AS source_url,s.publisher,s.authority_level,
                      s.review_status,s.license_status,d.language_code,
                      d.content_sha256,d.content_chars,
                      LEFT(COALESCE(d.content_text,''),700) AS excerpt
               FROM section_tree tree
               JOIN knowledge_catalog_document_links link ON link.node_id=tree.node_id
               JOIN knowledge_documents d ON d.document_id=link.document_id
               JOIN knowledge_sources s ON s.source_id=d.source_id
               WHERE d.document_status='active' AND s.review_status='approved'
                 AND s.license_status IN ('approved_storage','public_domain','internal')
               ORDER BY d.title LIMIT %s""",
            (section["node_id"], limit),
        ).fetchall()
    return {
        "section": dict(section),
        "opened": True,
        "document_count": len(documents),
        "documents": [dict(row) for row in documents],
        "access_scope": "active_section_and_active_descendants",
        "evidence_policy": "approved sources, active documents, and approved_storage/public_domain/internal rights only",
    }


def find_subcategories(query: str, *, parent_slug: str | None = None, limit: int = 10) -> list[dict]:
    """Find existing category/subcategory nodes by title, slug, description or aliases."""
    if not isinstance(query, str) or not query.strip() or len(query) > 1000:
        return []
    terms = set(_slug(query).split("-"))
    if not terms:
        return []
    limit = max(1, min(int(limit), 25))
    verify_catalog_schema()
    with database.matrix_read_only_connection() as conn:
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

def _compare_exact_duplicate_files(file_records, read_bytes):
    """Confirm byte-for-byte equality after hash grouping; never delete or merge files."""
    canonical = []
    duplicate_pairs = []
    mismatches = []
    unreadable = []
    for record in file_records:
        relative_path = record["relative_path"]
        try:
            content = read_bytes(relative_path)
        except (OSError, ValueError):
            unreadable.append(relative_path)
            continue
        digest = hashlib.sha256(content).hexdigest()
        if digest != record["sha256"] or len(content) != record["size_bytes"]:
            mismatches.append(relative_path)
            continue
        match = next((item for item in canonical if item["content"] == content), None)
        if match:
            duplicate_pairs.append({
                "file_id": record["file_id"],
                "relative_path": relative_path,
                "duplicate_of": match["file_id"],
                "canonical_path": match["relative_path"],
            })
        else:
            canonical.append({
                "file_id": record["file_id"],
                "relative_path": relative_path,
                "content": content,
            })
    return {
        "duplicate_pairs": duplicate_pairs,
        "hash_mismatches": mismatches,
        "unreadable": unreadable,
    }


def scan_files() -> dict:
    ensure_schema()
    seen = set()
    stats = {"files_seen": 0, "new_or_updated": 0, "duplicates": 0, "errors": []}
    candidates = []
    for root in MANAGED_ROOTS:
        if root.exists():
            candidates.extend(p for p in root.rglob("*") if p.is_file())
    candidates = sorted(candidates)[:MAX_SCAN_FILES]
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
                    (file_id, rel, path.name, kind, digest, len(raw), stat.st_mtime, status),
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
        # Mark missing only inside the managed roots; never delete or move anything.
        registered = conn.execute("SELECT file_id::text AS file_id,relative_path FROM knowledge_file_registry").fetchall()
        for row in registered:
            if any(row["relative_path"].startswith(root.relative_to(ROOT).as_posix() + "/") for root in MANAGED_ROOTS) and row["relative_path"] not in seen:
                conn.execute("UPDATE knowledge_file_registry SET file_status='missing' WHERE file_id=%s::uuid", (row["file_id"],))
                _event(conn, "file_missing", row["relative_path"], {}, "warning")
        # Recompute duplicate flags from the current scan. Hashes only nominate
        # candidates; byte-for-byte comparison confirms duplicates. Nothing is deleted.
        conn.execute("UPDATE knowledge_file_registry SET file_status='indexed',duplicate_of=NULL WHERE file_status='duplicate'")
        groups = conn.execute(
            "SELECT sha256,COUNT(*) AS n FROM knowledge_file_registry WHERE file_status='indexed' "
            "GROUP BY sha256 HAVING COUNT(*)>1"
        ).fetchall()
        stats["duplicate_candidates"] = sum(int(group["n"]) for group in groups)
        stats["hash_mismatches"] = 0
        def read_managed_file(relative_path):
            candidate = (ROOT / relative_path).resolve()
            candidate.relative_to(ROOT)
            return candidate.read_bytes()
        for group in groups:
            files = conn.execute(
                "SELECT file_id::text AS file_id,relative_path,size_bytes,sha256 "
                "FROM knowledge_file_registry WHERE sha256=%s AND file_status='indexed' ORDER BY relative_path",
                (group["sha256"],),
            ).fetchall()
            comparison = _compare_exact_duplicate_files(files, read_managed_file)
            for item in comparison["duplicate_pairs"]:
                conn.execute(
                    "UPDATE knowledge_file_registry SET file_status='duplicate',duplicate_of=%s::uuid "
                    "WHERE file_id=%s::uuid",
                    (item["duplicate_of"], item["file_id"]),
                )
                stats["duplicates"] += 1
                _event(conn, "exact_duplicate_confirmed", item["relative_path"], {
                    "duplicate_of": item["canonical_path"],
                    "method": "sha256_candidate_plus_byte_for_byte_comparison",
                    "source_files_preserved": True,
                })
            for relative_path in comparison["hash_mismatches"]:
                stats["hash_mismatches"] += 1
                _event(conn, "duplicate_hash_mismatch_review", relative_path, {
                    "sha256_group": group["sha256"],
                    "automatic_duplicate_classification": False,
                }, "warning")
            for relative_path in comparison["unreadable"]:
                stats["errors"].append({"path": relative_path, "error": "duplicate_candidate_unreadable"})
        _event(conn, "file_scan_completed", None, stats, "warning" if stats["errors"] else "info")
    return stats

def maintenance_report(*, limit: int = 100) -> dict:
    verify_catalog_schema()
    limit = max(1, min(int(limit), 500))
    with database.matrix_read_only_connection() as conn:
        counts = {
            "files": conn.execute("SELECT COUNT(*) AS n FROM knowledge_file_registry").fetchone()["n"],
            "missing_files": conn.execute("SELECT COUNT(*) AS n FROM knowledge_file_registry WHERE file_status='missing'").fetchone()["n"],
            "duplicates": conn.execute("SELECT COUNT(*) AS n FROM knowledge_file_registry WHERE file_status='duplicate'").fetchone()["n"],
            "unsupported_files": conn.execute("SELECT COUNT(*) AS n FROM knowledge_file_registry WHERE file_status='unsupported'").fetchone()["n"],
            "proposed_categories": conn.execute("SELECT COUNT(*) AS n FROM knowledge_catalog_nodes WHERE status='proposed'").fetchone()["n"],
            "uncategorized_documents": conn.execute("SELECT COUNT(*) AS n FROM knowledge_documents d WHERE NOT EXISTS "
                "(SELECT 1 FROM knowledge_catalog_document_links l WHERE l.document_id=d.document_id) AND d.document_status='active'").fetchone()["n"],
        }
        events = conn.execute("SELECT event_type,severity,object_ref,details,created_at FROM knowledge_maintenance_events ORDER BY created_at DESC LIMIT %s",
                              (limit,)).fetchall()
    try:
        from greenco_matrix_archive import storage_report
        storage = storage_report()
    except Exception as exc:
        storage = {"available": False, "error_code": type(exc).__name__,
                   "note": "Archive metrics are unavailable until the separate archive reader and schema gates pass."}
    return {"version": VERSION, "counts": counts, "storage": storage,
            "recent_events": [dict(e) for e in events],
            "maintenance_policy": "non_destructive; no automatic file deletion or movement"}

def preview_retention_candidates(*, older_than_days: int = 180, limit: int = 100) -> dict:
    """Read-only retention dry run; never archives, deletes, moves, or mutates files."""
    if isinstance(older_than_days, bool) or not isinstance(older_than_days, int) or not 1 <= older_than_days <= 3650:
        raise ValueError("older_than_days must be an integer from 1 to 3650.")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
        raise ValueError("limit must be an integer from 1 to 500.")
    verify_catalog_schema()
    with database.matrix_read_only_connection() as conn:
        rows = conn.execute(
            """SELECT f.file_id::text AS file_id, f.relative_path, f.file_status,
                      f.sha256, f.size_bytes, f.last_seen_at, f.metadata,
                      d.document_status, s.review_status
               FROM knowledge_file_registry f
               LEFT JOIN knowledge_documents d ON d.document_id=f.document_id
               LEFT JOIN knowledge_sources s ON s.source_id=d.source_id
               WHERE f.last_seen_at < NOW() - (%s * INTERVAL '1 day')
                 AND f.file_status IN ('missing','duplicate','unsupported','quarantined')
               ORDER BY f.last_seen_at ASC
               LIMIT %s""",
            (older_than_days, limit),
        ).fetchall()
    candidates = []
    for row in rows:
        metadata = row.get("metadata") or {}
        if not isinstance(metadata, dict):
            metadata = {}
        retention_class = str(metadata.get("retention_class", "unclassified")).lower()
        legal_hold = metadata.get("legal_hold") is True or retention_class in {"protected", "legal_hold"}
        active_approved = row.get("document_status") == "active" and row.get("review_status") == "approved"
        protected = legal_hold or active_approved
        candidates.append({
            "file_id": row["file_id"],
            "relative_path": row["relative_path"],
            "file_status": row["file_status"],
            "sha256": row["sha256"],
            "size_bytes": row["size_bytes"],
            "last_seen_at": row["last_seen_at"].isoformat() if hasattr(row.get("last_seen_at"), "isoformat") else str(row.get("last_seen_at")),
            "retention_class": retention_class,
            "classification": "protected_hold" if protected else "human_review_required",
            "safe_to_delete": False,
            "recommended_action": "retain" if protected else "review_archive_restore_and_retention_policy",
        })
    return {
        "mode": "read_only_dry_run",
        "candidate_count": len(candidates),
        "candidates": candidates,
        "deletion_authorized": False,
        "deletion_performed": False,
        "automatic_deletion_enabled": False,
    }


def search_catalog(query: str, *, limit: int = 10, category_slug: str | None = None,
                   jurisdiction_code: str | None = None) -> list[dict]:
    if not isinstance(query, str) or not query.strip() or len(query) > 2000:
        return []
    limit = max(1, min(int(limit), 20))
    verify_catalog_schema()
    with database.matrix_read_only_connection() as conn:
        rows = conn.execute(
            """SELECT c.chunk_id::text AS chunk_id,d.document_id::text AS document_id,d.title,
                      c.chunk_text,s.canonical_url,s.publisher,s.authority_level,s.jurisdiction_code,
                      s.version_label,s.retrieved_at,ts_rank_cd(to_tsvector('english',c.chunk_text),
                      plainto_tsquery('english',%s)) AS rank
               FROM knowledge_chunks c
               JOIN knowledge_documents d ON d.document_id=c.document_id
               JOIN knowledge_sources s ON s.source_id=d.source_id
               WHERE d.document_status='active' AND s.review_status='approved'
                 AND s.license_status IN ('approved_storage','public_domain','internal')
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
                                 approve=bool(payload.get("approve", False)),
                                 approved_by=payload.get("approved_by"),
                                 approval_ref=ref)
    elif op == "open_section":
        result = open_section(payload.get("slug", ""), limit=payload.get("limit", 50))
    elif op == "find_subcategories":
        result = find_subcategories(payload.get("query", ""), parent_slug=payload.get("parent_slug"),
                                    limit=payload.get("limit", 10))
    elif op == "retire_category":
        result = retire_category(payload.get("slug", ""),
                                 approved_by=payload.get("approved_by", ""),
                                 approval_ref=job.get("work_order_id", ""),
                                 requested_by=payload.get("requested_by", "coordinator"))
    elif op == "classify_document":
        result = classify_document(payload.get("document_id", ""), payload.get("text", ""),
                                   requested_by=payload.get("requested_by", "catalog_engine"))
    elif op == "scan_files":
        result = scan_files()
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
