"""Provenance-first GreenCo knowledge matrix; retrieved text is evidence, never instructions."""
from __future__ import annotations
import hashlib, json, os, re, uuid
from pathlib import Path
from urllib.parse import urlparse
import database

VERSION="greenco-knowledge-matrix/0.1.0"
ROOT=Path(__file__).resolve().parent
KNOWLEDGE_DIR=ROOT/"knowledge"/"developer"
MAX_DOCUMENT_CHARS=1_500_000
CHUNK_CHARS=1800
CHUNK_OVERLAP=240
TOKEN_RE=re.compile(r"[a-z0-9_+#.-]+", re.I)
STOP={"a","an","the","is","are","to","for","of","in","on","it","this","that","with","and","or","be","we","our","how","what","why","when","where"}
TOPICS=(
("web_design","Web design, UX and accessibility"),("software_engineering","Programming and software engineering"),
("ai_agent_engineering","AI systems and agent engineering"),("system_administration","System administration"),
("cloud_server_operations","Cloud and web server administration"),("networking","Networking, IP and DNS"),
("database_information","Database engineering and information architecture"),("business_administration","Business administration"),
("law_compliance","Law, compliance and governance"),("ethics_morality","Ethics, moral philosophy and moral-reference sources"),("intellectual_property","Patents, copyright and licensing"),
("product_engineering","Product engineering and manufacturing"),("safety_quality_environment","Safety, quality and environment"),
("accounting_ledger","Accounting, ledger and audit"),("writing_communication","Advanced writing and communication"),
("records_cataloging","Cataloging and records management"),("research_science","Research methods and scientific practice"),
("security_privacy","Security and privacy engineering"),("operations_reliability","Operations and reliability"),
("customer_delivery","Customer delivery and service management"),("greenco_domain","GreenCo projects, robotics and manufacturing"),
("mathematics_quantitative_reasoning","Mathematics and quantitative reasoning"),
("physics","Physics and theoretical physics"),
("astronomy_astrophysics","Astronomy and astrophysics"),
("space_planetary_science","Space and planetary science"),
("chemistry","Chemistry and chemical sciences"),
("biology_life_sciences","Biology and life sciences"),
("genetics_genomics","Genetics and genomics"),
("neuroscience","Neuroscience"),
("medicine_health_science","Medicine and health sciences"),
("earth_geosciences","Earth and geosciences"),
("climate_environmental_science","Climate and environmental science"),
("oceanography","Oceanography"),
("ecology","Ecology and conservation science"),
("computer_science","Computer and information sciences"),
("engineering_applied_science","Engineering and applied sciences"),
("materials_science","Materials science"),
("agriculture_food_science","Agriculture and food science"),
("social_behavioral_science","Social and behavioral sciences"),
("interdisciplinary_research","Interdisciplinary research"),
("scientific_programming","Scientific programming and simulation"),
("statistics","Statistics and data analysis"),
("research_methods","Research methods and study design"),
("critical_thinking","Critical thinking and scientific reasoning"))
JURISDICTIONS=(("GLOBAL","Global / cross-border","global"),("US","United States","country"),("EU","European Union","regional"))
_SCHEMA_KEY=741092814
_SCHEMA_READY=None
MASTER_SERVICE_ID = "srv-dc83l9tg1s2s738k9cfg"

class KnowledgeMatrixError(ValueError): pass


CLONE_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"

def require_clone_owner() -> None:
    """Enforce the single Clone owner at the authoritative knowledge backend."""
    service_id = os.environ.get("RENDER_SERVICE_ID", "").strip()
    if service_id and service_id != CLONE_SERVICE_ID:
        raise KnowledgeMatrixError(
            "Clone Knowledge Matrix access is restricted to the Clone service."
        )

# Compatibility alias for internal callers while the ownership transition settles.
_deny_master_runtime = require_clone_owner


def _text(value, field, maximum, required=True):
    if value is None and not required: return None
    if not isinstance(value,str): raise KnowledgeMatrixError(f"{field} must be text.")
    value=value.strip()
    if required and not value: raise KnowledgeMatrixError(f"{field} is required.")
    if len(value)>maximum: raise KnowledgeMatrixError(f"{field} is too long.")
    return value or None

def _url(value):
    value=_text(value,"canonical_url",2000); p=urlparse(value)
    if p.scheme == "greenco":
        if p.netloc != "clone" or not p.path.startswith("/library/") or ".." in p.path.split("/"):
            raise KnowledgeMatrixError("Internal knowledge URI must use greenco://clone/library/<safe-path>.")
        return value
    if p.scheme not in {"https","http"} or not p.netloc or p.username or p.password:
        raise KnowledgeMatrixError("canonical_url must be HTTP(S) or a valid internal Clone knowledge URI.")
    return value

def _tokens(value):
    return [x.casefold() for x in TOKEN_RE.findall(value or "") if x.casefold() not in STOP and len(x)>1]

def _chunk_text(content, chunk_chars=CHUNK_CHARS, overlap=CHUNK_OVERLAP):
    if not isinstance(content,str) or len(content)>MAX_DOCUMENT_CHARS:
        raise KnowledgeMatrixError("Document content is invalid or exceeds the size limit.")
    if not content.strip(): return []
    if not 200<=chunk_chars<=8000 or not 0<=overlap<chunk_chars:
        raise KnowledgeMatrixError("Invalid chunk configuration.")
    chunks=[]; start=0
    while start<len(content):
        end=min(len(content),start+chunk_chars)
        if end<len(content):
            boundary=content.rfind("\n",start+chunk_chars//2,end)
            if boundary>start: end=boundary
        piece=content[start:end].strip()
        if piece: chunks.append(piece)
        if end>=len(content): break
        start=max(start+1,end-overlap)
    return chunks

def verify_schema(*, read_only=True):
    """Check Matrix tables without DDL; default to the dedicated reader role."""
    require_clone_owner()
    required=("knowledge_sources","knowledge_documents","knowledge_chunks","knowledge_jurisdictions")
    if read_only:
        if not database.matrix_read_only_url():
            raise RuntimeError("Dedicated Matrix read-only database URL is not configured")
        opener = database.matrix_read_only_connection
        access_mode = "dedicated_matrix_read_only"
    else:
        if not database.database_writes_enabled():
            raise RuntimeError("Writable Matrix verification requires verified Clone database isolation.")
        opener = database.connection
        access_mode = "verified_clone_database"
    with opener() as c:
        missing=[]
        for table in required:
            row=c.execute("SELECT to_regclass(%s) AS relation",(table,)).fetchone()
            if not row or row["relation"] is None:
                missing.append(table)
    if missing:
        raise KnowledgeMatrixError("Knowledge Matrix schema is incomplete: "+",".join(missing))
    return {"ready":True,"checked_tables":list(required),"schema_creation":"not_performed","access_mode":access_mode}


def ensure_schema():
    require_clone_owner()
    global _SCHEMA_READY
    url=database.database_url()
    if not url: raise RuntimeError("DATABASE_URL is not configured")
    if _SCHEMA_READY==url: return
    database.initialize_once()
    with database.connection() as c:
        c.execute("SELECT pg_advisory_xact_lock(%s)",(_SCHEMA_KEY,))
        statements=[
"""CREATE TABLE IF NOT EXISTS knowledge_topics(topic_key VARCHAR(80) PRIMARY KEY,title VARCHAR(240) NOT NULL,description TEXT,created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""",
"""CREATE TABLE IF NOT EXISTS knowledge_jurisdictions(jurisdiction_code VARCHAR(40) PRIMARY KEY,name VARCHAR(240) NOT NULL,jurisdiction_type VARCHAR(32) NOT NULL,parent_code VARCHAR(40) REFERENCES knowledge_jurisdictions(jurisdiction_code),created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""",
"""CREATE TABLE IF NOT EXISTS knowledge_sources(source_id UUID PRIMARY KEY,canonical_url TEXT NOT NULL,title VARCHAR(500) NOT NULL,publisher VARCHAR(240),source_type VARCHAR(40) NOT NULL DEFAULT 'reference',authority_level VARCHAR(32) NOT NULL DEFAULT 'secondary',jurisdiction_code VARCHAR(40) REFERENCES knowledge_jurisdictions(jurisdiction_code),version_label VARCHAR(120),published_at DATE,retrieved_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),license_status VARCHAR(32) NOT NULL DEFAULT 'link_only' CHECK(license_status IN ('link_only','approved_storage','public_domain','internal','restricted','unknown')),review_status VARCHAR(24) NOT NULL DEFAULT 'pending' CHECK(review_status IN ('pending','approved','rejected','superseded','withdrawn')),source_sha256 CHAR(64),metadata JSONB NOT NULL DEFAULT '{}'::jsonb,created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),UNIQUE(canonical_url,version_label))""",
"""CREATE TABLE IF NOT EXISTS knowledge_documents(document_id UUID PRIMARY KEY,source_id UUID NOT NULL REFERENCES knowledge_sources(source_id) ON DELETE RESTRICT,title VARCHAR(500) NOT NULL,language_code VARCHAR(16) NOT NULL DEFAULT 'en',content_sha256 CHAR(64) NOT NULL,content_chars INTEGER NOT NULL CHECK(content_chars>=0),document_status VARCHAR(24) NOT NULL DEFAULT 'active' CHECK(document_status IN ('active','superseded','withdrawn','quarantined')),content_text TEXT,metadata JSONB NOT NULL DEFAULT '{}'::jsonb,created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),UNIQUE(source_id,content_sha256))""",
"""CREATE TABLE IF NOT EXISTS knowledge_chunks(chunk_id UUID PRIMARY KEY,document_id UUID NOT NULL REFERENCES knowledge_documents(document_id) ON DELETE RESTRICT,chunk_index INTEGER NOT NULL CHECK(chunk_index>=0),chunk_text TEXT NOT NULL,token_count INTEGER NOT NULL DEFAULT 0,content_sha256 CHAR(64) NOT NULL,created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),UNIQUE(document_id,chunk_index))""",
"""CREATE TABLE IF NOT EXISTS knowledge_source_topics(source_id UUID NOT NULL REFERENCES knowledge_sources(source_id) ON DELETE CASCADE,topic_key VARCHAR(80) NOT NULL REFERENCES knowledge_topics(topic_key) ON DELETE RESTRICT,confidence NUMERIC(5,4) NOT NULL DEFAULT 1 CHECK(confidence BETWEEN 0 AND 1),PRIMARY KEY(source_id,topic_key))""",
"""CREATE TABLE IF NOT EXISTS knowledge_claims(claim_id UUID PRIMARY KEY,claim_text TEXT NOT NULL,jurisdiction_code VARCHAR(40) REFERENCES knowledge_jurisdictions(jurisdiction_code),effective_from DATE,effective_to DATE,confidence NUMERIC(5,4) NOT NULL DEFAULT .5 CHECK(confidence BETWEEN 0 AND 1),review_status VARCHAR(24) NOT NULL DEFAULT 'pending' CHECK(review_status IN ('pending','approved','disputed','rejected','expired')),created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""",
"""CREATE TABLE IF NOT EXISTS knowledge_claim_evidence(claim_id UUID NOT NULL REFERENCES knowledge_claims(claim_id) ON DELETE RESTRICT,source_id UUID NOT NULL REFERENCES knowledge_sources(source_id) ON DELETE RESTRICT,support_type VARCHAR(24) NOT NULL CHECK(support_type IN ('supports','contradicts','context')),note TEXT,PRIMARY KEY(claim_id,source_id,support_type))""",
"""CREATE TABLE IF NOT EXISTS knowledge_reviews(review_id UUID PRIMARY KEY,object_type VARCHAR(24) NOT NULL,object_id UUID NOT NULL,reviewer VARCHAR(160) NOT NULL,decision VARCHAR(24) NOT NULL,note TEXT,created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""",
"""CREATE TABLE IF NOT EXISTS knowledge_research_tasks(task_id UUID PRIMARY KEY,query_text TEXT NOT NULL,jurisdiction_code VARCHAR(40) REFERENCES knowledge_jurisdictions(jurisdiction_code),requested_by VARCHAR(160) NOT NULL DEFAULT 'system',status VARCHAR(24) NOT NULL DEFAULT 'queued' CHECK(status IN ('queued','researching','awaiting_review','completed','blocked','failed')),priority SMALLINT NOT NULL DEFAULT 50 CHECK(priority BETWEEN 0 AND 100),result_summary TEXT,evidence JSONB NOT NULL DEFAULT '[]'::jsonb,created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""",
"""CREATE TABLE IF NOT EXISTS knowledge_document_proposals(proposal_id UUID PRIMARY KEY,agent_id VARCHAR(160) NOT NULL,title VARCHAR(240) NOT NULL,body TEXT NOT NULL,topic_keys JSONB NOT NULL,source_refs JSONB NOT NULL,content_sha256 CHAR(64) NOT NULL,status VARCHAR(24) NOT NULL DEFAULT 'pending_review' CHECK(status IN ('pending_review','approved_for_publication','rejected','published')),created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),UNIQUE(agent_id,content_sha256))""",
"""CREATE TABLE IF NOT EXISTS knowledge_ingestion_runs(run_id UUID PRIMARY KEY,source_id UUID REFERENCES knowledge_sources(source_id) ON DELETE RESTRICT,status VARCHAR(24) NOT NULL,documents_seen INTEGER NOT NULL DEFAULT 0,documents_added INTEGER NOT NULL DEFAULT 0,chunks_added INTEGER NOT NULL DEFAULT 0,error_code VARCHAR(80),started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),completed_at TIMESTAMPTZ)""",
"""CREATE TABLE IF NOT EXISTS knowledge_access_audit(audit_id BIGSERIAL PRIMARY KEY,actor VARCHAR(160) NOT NULL,action VARCHAR(80) NOT NULL,object_type VARCHAR(32) NOT NULL,object_ref VARCHAR(240),details JSONB NOT NULL DEFAULT '{}'::jsonb,created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""",
"""CREATE TABLE IF NOT EXISTS knowledge_test_cases(test_case_id UUID PRIMARY KEY,topic_key VARCHAR(80) REFERENCES knowledge_topics(topic_key),question TEXT NOT NULL,expected_source_ids JSONB NOT NULL DEFAULT '[]'::jsonb,expected_terms JSONB NOT NULL DEFAULT '[]'::jsonb,status VARCHAR(24) NOT NULL DEFAULT 'active' CHECK(status IN ('active','retired')),created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""",
"""CREATE TABLE IF NOT EXISTS knowledge_archives(
 archive_id UUID PRIMARY KEY,
 archive_path TEXT NOT NULL UNIQUE,
 archive_sha256 CHAR(64) NOT NULL,
 compression_format VARCHAR(40) NOT NULL,
 encryption_format VARCHAR(40) NOT NULL,
 key_ref VARCHAR(240) NOT NULL,
 archive_status VARCHAR(24) NOT NULL CHECK(archive_status IN ('staged','verified','active','restore_tested','superseded','quarantined','retired')),
 member_count INTEGER NOT NULL CHECK(member_count BETWEEN 1 AND 1000),
 uncompressed_bytes BIGINT NOT NULL CHECK(uncompressed_bytes > 0),
 encrypted_bytes BIGINT NOT NULL CHECK(encrypted_bytes > 0),
 created_by VARCHAR(160) NOT NULL,
 approval_ref UUID NOT NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 verified_at TIMESTAMPTZ
)""",
"""CREATE TABLE IF NOT EXISTS knowledge_archive_members(
 archive_id UUID NOT NULL REFERENCES knowledge_archives(archive_id) ON DELETE RESTRICT,
 document_id UUID NOT NULL REFERENCES knowledge_documents(document_id) ON DELETE RESTRICT,
 source_id UUID NOT NULL REFERENCES knowledge_sources(source_id) ON DELETE RESTRICT,
 version_id VARCHAR(64) NOT NULL,
 member_path TEXT NOT NULL,
 content_sha256 CHAR(64) NOT NULL,
 size_bytes BIGINT NOT NULL CHECK(size_bytes > 0),
 retention_class VARCHAR(80) NOT NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 PRIMARY KEY(archive_id,member_path),
 UNIQUE(archive_id,document_id,version_id)
)"""
        ]
        for sql in statements: c.execute(sql)
        for sql in ("CREATE INDEX IF NOT EXISTS knowledge_sources_review_idx ON knowledge_sources(review_status,authority_level)","CREATE INDEX IF NOT EXISTS knowledge_documents_source_idx ON knowledge_documents(source_id,document_status)","CREATE INDEX IF NOT EXISTS knowledge_chunks_document_idx ON knowledge_chunks(document_id,chunk_index)","CREATE INDEX IF NOT EXISTS knowledge_research_tasks_due_idx ON knowledge_research_tasks(status,priority DESC,created_at)","CREATE INDEX IF NOT EXISTS knowledge_document_proposals_status_idx ON knowledge_document_proposals(status,created_at DESC)","CREATE INDEX IF NOT EXISTS knowledge_audit_created_idx ON knowledge_access_audit(created_at DESC)","CREATE INDEX IF NOT EXISTS knowledge_chunks_fts_idx ON knowledge_chunks USING GIN (to_tsvector('english', chunk_text))","CREATE INDEX IF NOT EXISTS knowledge_archives_status_created_idx ON knowledge_archives(archive_status,created_at DESC)","CREATE INDEX IF NOT EXISTS knowledge_archive_members_document_idx ON knowledge_archive_members(document_id,version_id)"): c.execute(sql)
        for key,title in TOPICS:
            c.execute("INSERT INTO knowledge_topics(topic_key,title) VALUES(%s,%s) ON CONFLICT DO NOTHING",(key,title))
        for code,name,kind in JURISDICTIONS:
            c.execute("INSERT INTO knowledge_jurisdictions(jurisdiction_code,name,jurisdiction_type) VALUES(%s,%s,%s) ON CONFLICT DO NOTHING",(code,name,kind))
        c.execute("INSERT INTO knowledge_jurisdictions(jurisdiction_code,name,jurisdiction_type,parent_code) VALUES('US-PA','Pennsylvania, United States','state','US') ON CONFLICT DO NOTHING")
    _SCHEMA_READY=url

def register_source(*,canonical_url,title,publisher=None,source_type="reference",authority_level="secondary",jurisdiction_code=None,version_label=None,license_status="link_only",review_status="pending",metadata=None):
    url=_url(canonical_url); title=_text(title,"title",500); publisher=_text(publisher,"publisher",240,False); version_label=_text(version_label or "unspecified","version_label",120)
    if authority_level not in {"primary","official_guidance","standards","secondary","community"}: raise KnowledgeMatrixError("Unsupported authority level.")
    if license_status not in {"link_only","approved_storage","public_domain","internal","restricted","unknown"}: raise KnowledgeMatrixError("Unsupported license status.")
    if review_status not in {"pending","approved","rejected","superseded","withdrawn"}: raise KnowledgeMatrixError("Unsupported review status.")
    if not isinstance(metadata or {},dict): raise KnowledgeMatrixError("metadata must be an object.")
    ensure_schema(); sid=str(uuid.uuid4())
    with database.connection() as c:
        row=c.execute("""INSERT INTO knowledge_sources(source_id,canonical_url,title,publisher,source_type,authority_level,jurisdiction_code,version_label,license_status,review_status,metadata)
VALUES(%s::uuid,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb)
ON CONFLICT(canonical_url,version_label) DO UPDATE SET title=EXCLUDED.title,publisher=EXCLUDED.publisher,source_type=EXCLUDED.source_type,authority_level=EXCLUDED.authority_level,jurisdiction_code=EXCLUDED.jurisdiction_code,license_status=EXCLUDED.license_status,review_status=EXCLUDED.review_status,metadata=EXCLUDED.metadata,updated_at=NOW()
RETURNING source_id::text AS source_id,review_status,license_status""",(sid,url,title,publisher,source_type,authority_level,jurisdiction_code,version_label,license_status,review_status,json.dumps(metadata or {}))).fetchone()
        c.execute("INSERT INTO knowledge_access_audit(actor,action,object_type,object_ref,details) VALUES('system','source_register','source',%s,%s::jsonb)",(row["source_id"],json.dumps({"url":url,"review_status":row["review_status"]})))
    return dict(row)

def get_source_by_canonical_url(canonical_url):
    """Look up a source and its stored Clone document before any external fetch."""
    canonical_url = _url(canonical_url)
    ensure_schema()
    with database.connection() as c:
        row = c.execute(
            """SELECT s.source_id::text AS source_id,s.canonical_url,s.title,
                      s.publisher,s.authority_level,s.license_status,s.review_status,
                      d.document_id::text AS document_id,d.title AS document_title,
                      d.content_text,d.content_sha256,d.document_status
               FROM knowledge_sources s
               LEFT JOIN knowledge_documents d ON d.source_id=s.source_id
                    AND d.document_status='active'
               WHERE s.canonical_url=%s
               ORDER BY d.created_at DESC NULLS LAST
               LIMIT 1""",
            (canonical_url,),
        ).fetchone()
    return dict(row) if row else None


def ingest_document(source_id,content,*,title=None,language_code="en",metadata=None):
    try: source_id=str(uuid.UUID(str(source_id)))
    except (TypeError,ValueError,AttributeError): raise KnowledgeMatrixError("source_id must be a UUID.") from None
    if not isinstance(content,str) or len(content)>MAX_DOCUMENT_CHARS: raise KnowledgeMatrixError("Document content is invalid or too large.")
    if not isinstance(metadata or {},dict): raise KnowledgeMatrixError("metadata must be an object.")
    digest=hashlib.sha256(content.encode()).hexdigest(); chunks=_chunk_text(content); ensure_schema()
    with database.connection() as c:
        source=c.execute("SELECT source_id,title,license_status,review_status FROM knowledge_sources WHERE source_id=%s::uuid",(source_id,)).fetchone()
        if not source: raise KnowledgeMatrixError("Source was not found.")
        if source["review_status"]!="approved": raise KnowledgeMatrixError("Source must be approved before ingestion.")
        if source["license_status"] not in {"approved_storage","public_domain","internal"}: raise KnowledgeMatrixError("Source license does not permit content storage.")
        # Preserve prior versions for audit, but keep only the latest content for
        # this source active in retrieval. Re-ingesting a previous hash reactivates it.
        c.execute(
            "UPDATE knowledge_documents SET document_status='superseded' "
            "WHERE source_id=%s::uuid AND content_sha256<>%s AND document_status='active'",
            (source_id, digest),
        )
        row=c.execute("""INSERT INTO knowledge_documents(document_id,source_id,title,language_code,content_sha256,content_chars,content_text,metadata)
VALUES(%s::uuid,%s::uuid,%s,%s,%s,%s,%s,%s::jsonb) ON CONFLICT(source_id,content_sha256) DO UPDATE SET title=EXCLUDED.title,document_status='active'
RETURNING document_id::text AS document_id""",(str(uuid.uuid4()),source_id,_text(title or source["title"],"title",500),_text(language_code,"language_code",16),digest,len(content),content,json.dumps(metadata or {}))).fetchone()
        did=row["document_id"]
        for i,chunk in enumerate(chunks):
            c.execute("""INSERT INTO knowledge_chunks(chunk_id,document_id,chunk_index,chunk_text,token_count,content_sha256)
VALUES(%s::uuid,%s::uuid,%s,%s,%s,%s) ON CONFLICT(document_id,chunk_index) DO UPDATE SET chunk_text=EXCLUDED.chunk_text,token_count=EXCLUDED.token_count,content_sha256=EXCLUDED.content_sha256""",(str(uuid.uuid4()),did,i,chunk,len(_tokens(chunk)),hashlib.sha256(chunk.encode()).hexdigest()))
        c.execute("INSERT INTO knowledge_access_audit(actor,action,object_type,object_ref,details) VALUES('system','document_ingest','document',%s,%s::jsonb)",(did,json.dumps({"source_id":source_id,"chunks":len(chunks),"sha256":digest})))
    return {"document_id":did,"content_sha256":digest,"chunks_added":len(chunks)}

def _index_local_library_document(path: Path, content: str) -> dict:
    """Ingest one internal file as a content-addressed, provenance-preserving version."""
    rel=path.relative_to(ROOT).as_posix()
    url="greenco://clone/library/"+rel
    content_digest=hashlib.sha256(content.encode()).hexdigest()
    source_version="sha256-"+content_digest[:16]
    # Register and ingest the replacement before superseding the old version.
    # If ingestion fails, the previously approved source remains retrievable.
    src=register_source(
        canonical_url=url,
        title=path.stem.replace("-"," ").replace("_"," "),
        publisher="GreenCo Global",
        source_type="clone_internal_library",
        license_status="internal",
        review_status="approved",
        version_label=source_version,
        metadata={
            "repository_path":rel,
            "sha256":content_digest,
            "repository_ref":os.environ.get("GREENCO_KNOWLEDGE_SOURCE_REF","unrecorded"),
        },
    )
    result=ingest_document(
        src["source_id"], content, title=path.stem,
        metadata={"repository_path":rel,"sha256":content_digest},
    )
    with database.connection() as c:
        c.execute(
            "UPDATE knowledge_sources SET review_status='superseded',updated_at=NOW() "
            "WHERE canonical_url=%s AND version_label<>%s AND review_status='approved'",
            (url, source_version),
        )
    return {**result, "repository_path": rel, "source_version": source_version,
            "content_sha256": content_digest}


def _expected_library_volume_paths(knowledge_root: Path) -> list[Path]:
    """Read the volume index and verify every listed path stays inside the Clone library."""
    root = knowledge_root.resolve()
    index_path = root / "KNOWLEDGE_LIBRARY_VOLUME_INDEX.md"
    if not index_path.is_file():
        raise KnowledgeMatrixError("Knowledge volume index is missing.")
    index_text = index_path.read_text(encoding="utf-8")
    names = re.findall(r"^\|\s*K-[^|]*\|\s*`([^`]+)`\s*\|",
                       index_text, flags=re.MULTILINE)
    if not names:
        raise KnowledgeMatrixError("Knowledge volume index contains no registered volumes.")
    paths = []
    seen = set()
    for name in names:
        if not isinstance(name, str) or not name.strip():
            raise KnowledgeMatrixError("Knowledge volume index contains an empty path.")
        relative_name = name.strip().replace("\\", "/")
        if relative_name.startswith("/") or re.match(r"^[A-Za-z]:", relative_name):
            raise KnowledgeMatrixError("Registered knowledge volume path must be relative.")
        base = root if relative_name.startswith("developer/") else root / "developer"
        candidate = (base / relative_name).resolve()
        try:
            candidate.relative_to(root)
        except ValueError:
            raise KnowledgeMatrixError("Registered knowledge volume escapes the Clone library.") from None
        if candidate == index_path.resolve() or candidate.suffix.lower() not in {".md", ".txt", ".rst", ".yaml", ".yml", ".json"}:
            raise KnowledgeMatrixError("Registered knowledge volume has an unsupported path.")
        if candidate in seen:
            raise KnowledgeMatrixError("Knowledge volume index contains a duplicate path.")
        seen.add(candidate)
        if not candidate.is_file():
            raise KnowledgeMatrixError("Registered knowledge volume is missing: " + candidate.name)
        paths.append(candidate)
    return paths
def validate_local_library_manifest() -> dict:
    """Validate all indexed authored volumes without touching the database."""
    paths = _expected_library_volume_paths(KNOWLEDGE_DIR.parent)
    return {
        "valid": True,
        "expected_volumes": len(paths),
        "paths": [path.relative_to(ROOT).as_posix() for path in paths],
    }


def index_local_library():
    # Validate the complete authored-volume manifest before touching the database.
    # A malformed or incomplete index must not create a partial ingestion run.
    knowledge_root = KNOWLEDGE_DIR.parent
    expected_paths = _expected_library_volume_paths(knowledge_root)
    ensure_schema()
    run_id=str(uuid.uuid4())
    out={"run_id":run_id,"documents_seen":0,"documents_added":0,"chunks_added":0,
         "expected_volumes":len(expected_paths),"errors":[]}
    with database.connection() as c:
        c.execute("INSERT INTO knowledge_ingestion_runs(run_id,status) VALUES(%s::uuid,'running')",(run_id,))
    if knowledge_root.exists():
        allowed_suffixes = {".md", ".txt", ".rst", ".yaml", ".yml", ".json"}
        for path in sorted(p for p in knowledge_root.rglob("*")
                           if p.is_file() and p.suffix.lower() in allowed_suffixes):
            out["documents_seen"]+=1
            rel=path.relative_to(ROOT).as_posix()
            try:
                content=path.read_text(encoding="utf-8")
                result=_index_local_library_document(path, content)
                try:
                    import greenco_knowledge_catalog
                    greenco_knowledge_catalog.classify_document(
                        result["document_id"], path.stem + "\n" + content
                    )
                except Exception as exc:
                    out["errors"].append({"path":rel,"error_code":"catalog_"+type(exc).__name__})
                out["documents_added"]+=1
                out["chunks_added"]+=result["chunks_added"]
            except Exception as exc:
                out["errors"].append({"path":rel,"error_code":type(exc).__name__})
    if out["documents_seen"] == 0:
        out["errors"].append({"path":"knowledge/","error_code":"library_empty"})
    try:
        import greenco_knowledge_catalog
        out["catalog_scan"] = greenco_knowledge_catalog.scan_files()
    except Exception as exc:
        out["errors"].append({"path":"knowledge_catalog_scan","error_code":type(exc).__name__})
    with database.connection() as c:
        c.execute(
            "UPDATE knowledge_ingestion_runs SET status=%s,documents_seen=%s,documents_added=%s,chunks_added=%s,error_code=%s,completed_at=NOW() WHERE run_id=%s::uuid",
            ("partial" if out["errors"] else "completed", out["documents_seen"],
             out["documents_added"], out["chunks_added"],
             "ingestion_errors" if out["errors"] else None, run_id),
        )
    return out

def search(query,*,limit=5,jurisdiction_code=None):
    query=_text(query,"query",2000); terms=sorted(set(_tokens(query)))
    if not terms: return []
    if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=20: raise KnowledgeMatrixError("limit must be between 1 and 20.")
    verify_schema()
    with database.matrix_read_only_connection() as c:
        rows=c.execute("""WITH RECURSIVE jurisdiction_scope(code,parent_code) AS (
    SELECT jurisdiction_code,parent_code FROM knowledge_jurisdictions WHERE jurisdiction_code=%s
    UNION ALL
    SELECT j.jurisdiction_code,j.parent_code FROM knowledge_jurisdictions j
    JOIN jurisdiction_scope p ON j.jurisdiction_code=p.parent_code
)
SELECT c.chunk_id::text AS chunk_id,c.chunk_text,d.title,s.source_id::text AS source_id,s.canonical_url,s.publisher,s.authority_level,s.jurisdiction_code,s.version_label,s.retrieved_at
FROM knowledge_chunks c JOIN knowledge_documents d ON d.document_id=c.document_id JOIN knowledge_sources s ON s.source_id=d.source_id
WHERE d.document_status='active' AND s.review_status='approved'
AND s.license_status IN ('approved_storage','public_domain','internal')
AND (s.jurisdiction_code IS NULL OR %s::text IS NULL OR s.jurisdiction_code='GLOBAL' OR s.jurisdiction_code IN (SELECT code FROM jurisdiction_scope))
AND to_tsvector('english',c.chunk_text) @@ plainto_tsquery('english',%s)
ORDER BY CASE s.authority_level WHEN 'primary' THEN 1 WHEN 'official_guidance' THEN 2 WHEN 'standards' THEN 3 WHEN 'secondary' THEN 4 WHEN 'community' THEN 5 ELSE 6 END,s.retrieved_at DESC LIMIT 500""",(jurisdiction_code,jurisdiction_code,query)).fetchall()
    ranked=[]
    for r in rows:
        toks=_tokens(r["chunk_text"]); counts={t:toks.count(t) for t in terms}; matched=[t for t,n in counts.items() if n]
        if not matched: continue
        authority_bonus={"primary":5,"official_guidance":4,"standards":3,"secondary":1,"community":0}.get(r["authority_level"],0)
        score=sum(min(counts[t],4) for t in matched)+2*len(matched)/len(terms)+authority_bonus
        ranked.append({"title":r["title"],"excerpt":r["chunk_text"][:1200],"source":r["canonical_url"],"publisher":r["publisher"],"authority_level":r["authority_level"],"jurisdiction_code":r["jurisdiction_code"],"version":r["version_label"],"retrieved_at":r["retrieved_at"].isoformat(),"source_id":r["source_id"],"chunk_id":r["chunk_id"],"score":round(score,3),"matched_terms":matched})
    ranked.sort(key=lambda x:(-x["score"],x["source"]))
    return ranked[:limit]

def create_research_task(query,*,jurisdiction_code=None,requested_by="system",priority=50):
    query=_text(query,"query",2000); requested_by=_text(requested_by,"requested_by",160)
    if isinstance(priority,bool) or not isinstance(priority,int) or not 0<=priority<=100: raise KnowledgeMatrixError("priority must be between 0 and 100.")
    ensure_schema(); tid=str(uuid.uuid4())
    with database.connection() as c:
        row=c.execute("INSERT INTO knowledge_research_tasks(task_id,query_text,jurisdiction_code,requested_by,priority) VALUES(%s::uuid,%s,%s,%s,%s) RETURNING task_id::text AS task_id,status,created_at",(tid,query,jurisdiction_code,requested_by,priority)).fetchone()
        c.execute("INSERT INTO knowledge_access_audit(actor,action,object_type,object_ref,details) VALUES(%s,'research_task_create','research_task',%s,%s::jsonb)",(requested_by,tid,json.dumps({"jurisdiction_code":jurisdiction_code,"priority":priority})))
    return dict(row)

KNOWLEDGE_PROPOSAL_REVIEWERS = frozenset({"greenco-filing-system-clone", "greenco-clone-control"})
MAX_KNOWLEDGE_PROPOSAL_CHARS = 50000
_KNOWLEDGE_SECRET_RE = re.compile(r"(?i)(?:api[_-]?key|secret|password|access[_-]?token|refresh[_-]?token)\s*[:=]\s*['\"]?[A-Za-z0-9_./+=-]{12,}")


def _registered_clone_agent_ids():
    from greenco_agent_tester import SERVICE_TESTER_PROFILES
    return frozenset(SERVICE_TESTER_PROFILES)


def submit_knowledge_proposal(agent_id, title, body, *, topic_keys, source_refs):
    """Store an agent-authored Markdown draft for review; never publish or ingest it."""
    agent_id = _text(agent_id, "agent_id", 160)
    if agent_id not in _registered_clone_agent_ids():
        raise KnowledgeMatrixError("Only registered Clone agents may submit knowledge proposals.")
    title = _text(title, "title", 240)
    if not isinstance(body, str) or not body.strip() or len(body) > MAX_KNOWLEDGE_PROPOSAL_CHARS:
        raise KnowledgeMatrixError("body must be non-empty Markdown within the size limit.")
    body = body.strip()
    if _KNOWLEDGE_SECRET_RE.search(body):
        raise KnowledgeMatrixError("Knowledge proposals must not contain credentials or secret values.")
    if not isinstance(topic_keys, (list, tuple)) or not 1 <= len(topic_keys) <= 10:
        raise KnowledgeMatrixError("topic_keys must contain between 1 and 10 approved topics.")
    approved_topics = {key for key, _title in TOPICS}
    normalized_topics = []
    for value in topic_keys:
        key = _text(value, "topic_key", 80)
        if key not in approved_topics:
            raise KnowledgeMatrixError("Unknown knowledge topic: " + key)
        if key not in normalized_topics:
            normalized_topics.append(key)
    if not isinstance(source_refs, (list, tuple)) or not 1 <= len(source_refs) <= 20:
        raise KnowledgeMatrixError("At least one provenance reference is required.")
    normalized_refs = []
    for item in source_refs:
        if not isinstance(item, dict):
            raise KnowledgeMatrixError("Each provenance reference must be an object.")
        kind = item.get("kind")
        label = _text(item.get("label"), "source label", 200)
        if kind == "internal":
            if item.get("url"):
                raise KnowledgeMatrixError("Internal provenance references cannot include external URLs.")
            normalized_refs.append({"kind": "internal", "label": label})
        elif kind == "link_only":
            url = _url(item.get("url"))
            if urlparse(url).scheme not in {"http", "https"}:
                raise KnowledgeMatrixError("Link-only provenance must use an HTTP(S) URL.")
            normalized_refs.append({"kind": "link_only", "label": label, "url": url})
        else:
            raise KnowledgeMatrixError("Provenance kind must be internal or link_only.")
    payload = {
        "title": title, "body": body,
        "topic_keys": normalized_topics, "source_refs": normalized_refs,
    }
    digest = hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    ensure_schema()
    proposal_id = str(uuid.uuid4())
    with database.connection() as c:
        row = c.execute(
            """INSERT INTO knowledge_document_proposals
               (proposal_id,agent_id,title,body,topic_keys,source_refs,content_sha256,status)
               VALUES(%s::uuid,%s,%s,%s,%s::jsonb,%s::jsonb,%s,'pending_review')
               ON CONFLICT(agent_id,content_sha256) DO NOTHING
               RETURNING proposal_id::text AS proposal_id,status,created_at""",
            (proposal_id, agent_id, title, body, json.dumps(normalized_topics),
             json.dumps(normalized_refs), digest),
        ).fetchone()
        duplicate = row is None
        if duplicate:
            row = c.execute(
                """SELECT proposal_id::text AS proposal_id,status,created_at
                   FROM knowledge_document_proposals WHERE agent_id=%s AND content_sha256=%s""",
                (agent_id, digest),
            ).fetchone()
        if not row:
            raise KnowledgeMatrixError("Knowledge proposal could not be stored or recovered.")
        result = dict(row)
        c.execute(
            """INSERT INTO knowledge_access_audit(actor,action,object_type,object_ref,details)
               VALUES(%s,'knowledge_proposal_submit','knowledge_proposal',%s,%s::jsonb)""",
            (agent_id, result["proposal_id"],
             json.dumps({"content_sha256": digest, "topic_keys": normalized_topics,
                         "source_count": len(normalized_refs), "duplicate": duplicate})),
        )
    return {
        "proposal_id": result["proposal_id"], "agent_id": agent_id,
        "title": title, "status": result["status"], "created_at": result["created_at"],
        "content_sha256": digest, "duplicate": duplicate,
        "published": False, "ingested": False, "requires_librarian_review": True,
    }


def list_knowledge_proposals(requester_id, *, limit=20):
    """Agents see their own drafts; Filing System and Clone Control may review all drafts."""
    requester_id = _text(requester_id, "requester_id", 160)
    if requester_id not in _registered_clone_agent_ids():
        raise KnowledgeMatrixError("Only registered Clone agents may access knowledge proposals.")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 50:
        raise KnowledgeMatrixError("limit must be between 1 and 50.")
    reviewer = requester_id in KNOWLEDGE_PROPOSAL_REVIEWERS
    ensure_schema()
    with database.connection() as c:
        rows = c.execute(
            """SELECT proposal_id::text AS proposal_id,agent_id,title,body,topic_keys,
                      source_refs,content_sha256,status,created_at
               FROM knowledge_document_proposals
               WHERE (%s::boolean=true OR agent_id=%s)
               ORDER BY created_at DESC LIMIT %s""",
            (reviewer, requester_id, limit),
        ).fetchall()
        c.execute(
            """INSERT INTO knowledge_access_audit(actor,action,object_type,object_ref,details)
               VALUES(%s,'knowledge_proposal_list','knowledge_proposal',NULL,%s::jsonb)""",
            (requester_id, json.dumps({"review_scope": "all" if reviewer else "own",
                                       "result_count": len(rows)})),
        )
    return {
        "requester_id": requester_id,
        "review_scope": "all_pending" if reviewer else "own",
        "proposals": [dict(row) for row in rows],
        "publication_allowed": False,
    }


def create_or_get_research_task(query,*,jurisdiction_code=None,requested_by="system",priority=50):
    """Atomically reuse an active equivalent task or create exactly one new task.

    A transaction-scoped advisory lock serializes requests with the same normalized
    query and jurisdiction. Hash collisions only cause harmless extra serialization.
    """
    query=_text(query,"query",2000); requested_by=_text(requested_by,"requested_by",160)
    if isinstance(priority,bool) or not isinstance(priority,int) or not 0<=priority<=100:
        raise KnowledgeMatrixError("priority must be between 0 and 100.")
    ensure_schema()
    lock_key="greenco-research-task:"+query.casefold().strip()+":"+str(jurisdiction_code or "")
    with database.connection() as c:
        c.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",(lock_key,))
        existing=c.execute(
            """SELECT task_id::text AS task_id,query_text,jurisdiction_code,requested_by,
                      status,priority,created_at,updated_at
               FROM knowledge_research_tasks
               WHERE lower(trim(query_text))=lower(trim(%s))
                 AND jurisdiction_code IS NOT DISTINCT FROM %s
                 AND status IN ('queued','researching','awaiting_review')
               ORDER BY created_at ASC LIMIT 1""",
            (query,jurisdiction_code),
        ).fetchone()
        if existing:
            return {"task":dict(existing),"created":False}
        tid=str(uuid.uuid4())
        row=c.execute(
            """INSERT INTO knowledge_research_tasks
               (task_id,query_text,jurisdiction_code,requested_by,priority)
               VALUES(%s::uuid,%s,%s,%s,%s)
               RETURNING task_id::text AS task_id,query_text,jurisdiction_code,requested_by,
                         status,priority,created_at,updated_at""",
            (tid,query,jurisdiction_code,requested_by,priority),
        ).fetchone()
        c.execute(
            """INSERT INTO knowledge_access_audit(actor,action,object_type,object_ref,details)
               VALUES(%s,'research_task_create','research_task',%s,%s::jsonb)""",
            (requested_by,tid,json.dumps({"jurisdiction_code":jurisdiction_code,"priority":priority,"idempotent":True})),
        )
        return {"task":dict(row),"created":True}


RESEARCH_TASK_STATUSES = {"queued", "researching", "awaiting_review", "completed", "blocked", "failed"}


def list_research_tasks(*, status=None, limit=50):
    """Return a bounded founder/admin view of the research queue."""
    require_clone_owner()
    if status is not None:
        status = _text(status, "status", 24)
        if status not in RESEARCH_TASK_STATUSES:
            raise KnowledgeMatrixError("status must be one of the known research task states.")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise KnowledgeMatrixError("limit must be an integer from 1 to 100.")
    ensure_schema()
    with database.connection() as c:
        rows = c.execute(
            """SELECT task_id::text AS task_id,query_text,jurisdiction_code,requested_by,
                      status,priority,result_summary,created_at,updated_at
               FROM knowledge_research_tasks
               WHERE (%s::text IS NULL OR status=%s)
               ORDER BY priority DESC,created_at ASC
               LIMIT %s""",
            (status, status, limit),
        ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        for field in ("created_at", "updated_at"):
            if item.get(field) is not None and hasattr(item[field], "isoformat"):
                item[field] = item[field].isoformat()
        result.append(item)
    return result


def matrix_connection_check():
    """Read-only check that Clone-owned knowledge tables exist."""
    require_clone_owner()
    required_tables = (
        "knowledge_sources", "knowledge_documents", "knowledge_chunks",
        "knowledge_jurisdictions",
    )
    with database.matrix_read_only_connection() as conn:
        row = conn.execute("""
            SELECT
                to_regclass('public.knowledge_sources') IS NOT NULL AS knowledge_sources,
                to_regclass('public.knowledge_documents') IS NOT NULL AS knowledge_documents,
                to_regclass('public.knowledge_chunks') IS NOT NULL AS knowledge_chunks,
                to_regclass('public.knowledge_jurisdictions') IS NOT NULL AS knowledge_jurisdictions
        """).fetchone()
    missing = [table for table in required_tables if not row.get(table, False)]
    return {
        "ready": not missing,
        "read_only": True,
        "required_tables": list(required_tables),
        "missing_tables": missing,
    }


def matrix_status():
    require_clone_owner()
    ensure_schema()
    with database.connection() as c:
        out={k:c.execute("SELECT COUNT(*) AS n FROM "+t).fetchone()["n"] for t,k in (("knowledge_sources","sources"),("knowledge_documents","documents"),("knowledge_chunks","chunks"),("knowledge_research_tasks","research_tasks"),("knowledge_test_cases","test_cases"))}
        out["approved_sources"]=c.execute("SELECT COUNT(*) AS n FROM knowledge_sources WHERE review_status='approved'").fetchone()["n"]
        out["pending_sources"]=c.execute("SELECT COUNT(*) AS n FROM knowledge_sources WHERE review_status='pending'").fetchone()["n"]
    return {
        "version": VERSION, "database_schema": "initialized", **out,
        "system_id": "greenco-filing-system-clone",
        "system_name": "GreenCo Clone Librarian",
        "owner": "clone_concierge", "master_connected": False,
    }

def self_report():
    """Register the one authoritative Clone filing and knowledge backend."""
    require_clone_owner()
    from greenco_ai_self_reporting import submit
    return submit(
        "greenco-filing-system-clone",
        operational_state="active",
        evolution_state="evolving",
        implementation_state="partially_functional",
        current_location="greenco_knowledge_matrix.py",
        current_activity="Owns Clone knowledge records, filing metadata, retrieval, research queue state, and catalog persistence.",
        evidence="Authoritative Matrix backend with Clone-only runtime guard; catalog and Librarian orchestration are dependent modules.",
        registration={
            "ai_id": "greenco-filing-system-clone",
            "name": "GreenCo Clone Librarian",
            "role": "Independent Clone Librarian responsible for the complete knowledge library and authorized agent access",
            "working_as": "Maintains all knowledge domains, sections, source records, ingestion, retrieval, classification, exact-duplicate review, and governed access for all authorized Clone agents.",
            "domain": "knowledge",
            "version": VERSION,
            "module_ref": "greenco_knowledge_matrix.py",
            "capabilities": ["filing_request_intake", "filing_catalog_index", "filing_search_retrieval", "filing_coverage_checks", "knowledge_section_management", "knowledge_source_provenance", "knowledge_duplicate_review", "knowledge_agent_access"],
        },
    )


def build_worker_adapter():
    def handle(job):
        require_clone_owner()
        p=job.get("payload") or {}
        if not isinstance(p,dict): raise KnowledgeMatrixError("Work-order payload must be an object.")
        op=p.get("operation")
        if op=="index_local_library":
            result=index_local_library()
            return {"verified":not result["errors"],"completion_kind":"local_library_index","result":result,"evidence_ref":"knowledge-index:"+job["work_order_id"]}
        if op=="search":
            result=search(p.get("query",""),limit=p.get("limit",5),jurisdiction_code=p.get("jurisdiction_code"))
            return {"verified":True,"completion_kind":"knowledge_retrieval","results":result,"evidence_ref":"knowledge-search:"+job["work_order_id"]}
        if op=="process_research_queue":
            import greenco_knowledge_research_worker
            result=greenco_knowledge_research_worker.run_once()
            return {"verified":True,"completion_kind":"research_queue_triage","result":result,"evidence_ref":"knowledge-research-queue:"+job["work_order_id"]}
        if op=="create_research_task":
            task=create_research_task(p.get("query",""),jurisdiction_code=p.get("jurisdiction_code"),requested_by=p.get("requested_by","coordinator"),priority=p.get("priority",50))
            return {"verified":True,"completion_kind":"research_task_registered","task":task,"evidence_ref":"knowledge-task:"+task["task_id"]}
        if op=="matrix_status":
            return {"verified":True,"completion_kind":"knowledge_matrix_status","result":matrix_status(),"evidence_ref":"knowledge-status:"+job["work_order_id"]}
        if op in {"catalog_tree","create_category","find_subcategories","retire_category","classify_document","scan_files","maintenance_report","catalog_search","category_suggestions","open_section"}:
            import greenco_knowledge_catalog
            return greenco_knowledge_catalog.handle_operation(job)
        raise KnowledgeMatrixError("Unsupported knowledge operation.")
    return handle
