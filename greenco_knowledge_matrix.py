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
SENSITIVE_NOTE_RE=re.compile(
    r"(?i)(?:\b(?:sk_live|sk_test|rk_live|rk_test)_[A-Za-z0-9]{12,}\b|"
    r"\bgh[pousr]_[A-Za-z0-9]{20,}\b|\bAKIA[0-9A-Z]{16}\b|"
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|"
    r"\b(?:password|passwd|api[_ -]?key|access[_ -]?token|secret)\s*[:=]\s*\S+)"
)
TOPICS=(
("web_design","Web design, UX and accessibility"),("software_engineering","Programming and software engineering"),
("ai_agent_engineering","AI systems and agent engineering"),("system_administration","System administration"),
("cloud_server_operations","Cloud and web server administration"),("networking","Networking, IP and DNS"),
("database_information","Database engineering and information architecture"),("business_administration","Business administration"),
("law_compliance","Law, compliance and governance"),("intellectual_property","Patents, copyright and licensing"),
("product_engineering","Product engineering and manufacturing"),("safety_quality_environment","Safety, quality and environment"),
("accounting_ledger","Accounting, ledger and audit"),("writing_communication","Advanced writing and communication"),
("records_cataloging","Cataloging and records management"),("research_science","Research methods and scientific practice"),
("security_privacy","Security and privacy engineering"),("operations_reliability","Operations and reliability"),
("customer_delivery","Customer delivery and service management"),("greenco_domain","GreenCo projects, robotics and manufacturing"))
JURISDICTIONS=(("GLOBAL","Global / cross-border","global"),("US","United States","country"),("EU","European Union","regional"))
_SCHEMA_KEY=741092814
_SCHEMA_READY=None

class KnowledgeMatrixError(ValueError): pass

def _text(value, field, maximum, required=True):
    if value is None and not required: return None
    if not isinstance(value,str): raise KnowledgeMatrixError(f"{field} must be text.")
    value=value.strip()
    if required and not value: raise KnowledgeMatrixError(f"{field} is required.")
    if len(value)>maximum: raise KnowledgeMatrixError(f"{field} is too long.")
    return value or None

def _url(value):
    value=_text(value,"canonical_url",2000); p=urlparse(value)
    if p.scheme not in {"https","http"} or not p.netloc or p.username or p.password:
        raise KnowledgeMatrixError("canonical_url must be HTTP(S), without embedded credentials.")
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

def ensure_schema():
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
"""CREATE TABLE IF NOT EXISTS knowledge_ingestion_runs(run_id UUID PRIMARY KEY,source_id UUID REFERENCES knowledge_sources(source_id) ON DELETE RESTRICT,status VARCHAR(24) NOT NULL,documents_seen INTEGER NOT NULL DEFAULT 0,documents_added INTEGER NOT NULL DEFAULT 0,chunks_added INTEGER NOT NULL DEFAULT 0,error_code VARCHAR(80),started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),completed_at TIMESTAMPTZ)""",
"""CREATE TABLE IF NOT EXISTS knowledge_access_audit(audit_id BIGSERIAL PRIMARY KEY,actor VARCHAR(160) NOT NULL,action VARCHAR(80) NOT NULL,object_type VARCHAR(32) NOT NULL,object_ref VARCHAR(240),details JSONB NOT NULL DEFAULT '{}'::jsonb,created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""",
"""CREATE TABLE IF NOT EXISTS knowledge_test_cases(test_case_id UUID PRIMARY KEY,topic_key VARCHAR(80) REFERENCES knowledge_topics(topic_key),question TEXT NOT NULL,expected_source_ids JSONB NOT NULL DEFAULT '[]'::jsonb,expected_terms JSONB NOT NULL DEFAULT '[]'::jsonb,status VARCHAR(24) NOT NULL DEFAULT 'active' CHECK(status IN ('active','retired')),created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""",
"""CREATE TABLE IF NOT EXISTS knowledge_agent_note_staging(
note_id UUID PRIMARY KEY,ai_id VARCHAR(80) NOT NULL,workspace_id UUID,work_order_id UUID,
note_type VARCHAR(24) NOT NULL,note_text TEXT,evidence JSONB NOT NULL DEFAULT '{}'::jsonb,
content_sha256 CHAR(64) NOT NULL,status VARCHAR(24) NOT NULL DEFAULT 'pending_review'
CHECK(status IN ('pending_review','quarantined','approved','rejected')),
quarantine_reason VARCHAR(120),created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""",
"""CREATE INDEX IF NOT EXISTS knowledge_agent_note_staging_status_idx
ON knowledge_agent_note_staging(status,created_at)"""
        ]
        for sql in statements: c.execute(sql)
        for sql in ("CREATE INDEX IF NOT EXISTS knowledge_sources_review_idx ON knowledge_sources(review_status,authority_level)","CREATE INDEX IF NOT EXISTS knowledge_documents_source_idx ON knowledge_documents(source_id,document_status)","CREATE INDEX IF NOT EXISTS knowledge_chunks_document_idx ON knowledge_chunks(document_id,chunk_index)","CREATE INDEX IF NOT EXISTS knowledge_research_tasks_due_idx ON knowledge_research_tasks(status,priority DESC,created_at)","CREATE INDEX IF NOT EXISTS knowledge_audit_created_idx ON knowledge_access_audit(created_at DESC)","CREATE INDEX IF NOT EXISTS knowledge_chunks_fts_idx ON knowledge_chunks USING GIN (to_tsvector('english', chunk_text))"): c.execute(sql)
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
ON CONFLICT(canonical_url,version_label) DO UPDATE SET title=EXCLUDED.title,publisher=EXCLUDED.publisher,updated_at=NOW()
RETURNING source_id::text AS source_id,review_status,license_status""",(sid,url,title,publisher,source_type,authority_level,jurisdiction_code,version_label,license_status,review_status,json.dumps(metadata or {}))).fetchone()
        c.execute("INSERT INTO knowledge_access_audit(actor,action,object_type,object_ref,details) VALUES('system','source_register','source',%s,%s::jsonb)",(row["source_id"],json.dumps({"url":url,"review_status":row["review_status"]})))
    return dict(row)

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
        existing=c.execute(
            "SELECT document_id::text AS document_id FROM knowledge_documents WHERE source_id=%s::uuid AND content_sha256=%s",
            (source_id,digest),
        ).fetchone()
        existing_chunks=0
        if existing:
            existing_chunks=c.execute(
                "SELECT COUNT(*) AS n FROM knowledge_chunks WHERE document_id=%s::uuid",
                (existing["document_id"],),
            ).fetchone()["n"]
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
        stored=c.execute(
            "SELECT d.content_sha256,d.content_chars,COUNT(k.chunk_id) AS chunk_count "
            "FROM knowledge_documents d LEFT JOIN knowledge_chunks k ON k.document_id=d.document_id "
            "WHERE d.document_id=%s::uuid GROUP BY d.document_id,d.content_sha256,d.content_chars",
            (did,),
        ).fetchone()
        if not stored or stored["content_sha256"]!=digest or stored["content_chars"]!=len(content) or stored["chunk_count"]!=len(chunks):
            raise KnowledgeMatrixError("Post-ingestion verification failed: stored document/hash/chunk count does not match submitted content.")
        chunks_added=max(0,len(chunks)-int(existing_chunks))
        c.execute("INSERT INTO knowledge_access_audit(actor,action,object_type,object_ref,details) VALUES('system','document_ingest','document',%s,%s::jsonb)",(did,json.dumps({"source_id":source_id,"chunks_seen":len(chunks),"chunks_added":chunks_added,"sha256":digest,"verified":True})))
    return {"document_id":did,"content_sha256":digest,"chunks_seen":len(chunks),
            "chunks_added":chunks_added,"chunks_reused":len(chunks)-chunks_added,
            "document_created":existing is None,"document_reused":existing is not None,"verified":True}

def stage_agent_note(*, note_id, ai_id, workspace_id, work_order_id=None,
                     note_type="progress", note_text, evidence=None):
    """Durably stage an AI workspace note in the Matrix without making it searchable.

    Notes remain pending human review. Potential credentials/secrets are quarantined
    without copying the sensitive body into the Matrix staging table; the original
    remains in the access-controlled AI workspace for authorized review.
    """
    try:
        note_id=str(uuid.UUID(str(note_id)))
        workspace_id=str(uuid.UUID(str(workspace_id))) if workspace_id else None
        work_order_id=str(uuid.UUID(str(work_order_id))) if work_order_id else None
    except (TypeError,ValueError,AttributeError):
        raise KnowledgeMatrixError("Agent note identifiers must be valid UUIDs.") from None
    ai_id=_text(ai_id,"ai_id",80)
    note_type=_text(note_type,"note_type",24)
    if note_type not in {"self_report","assignment","progress","result","handoff","observation","decision"}:
        raise KnowledgeMatrixError("Unsupported agent note type.")
    note_text=_text(note_text,"note_text",12000)
    if not isinstance(evidence or {},dict):
        raise KnowledgeMatrixError("Agent note evidence must be an object.")
    evidence_json=json.dumps(evidence or {},sort_keys=True,separators=(",",":"),default=str)
    digest=hashlib.sha256((note_text+"\n"+evidence_json).encode("utf-8")).hexdigest()
    sensitive=bool(SENSITIVE_NOTE_RE.search(note_text+"\n"+evidence_json))
    status="quarantined" if sensitive else "pending_review"
    stored_text=None if sensitive else note_text
    stored_evidence={"quarantine_reason":"potential_secret_detected"} if sensitive else (evidence or {})
    reason="potential_secret_detected" if sensitive else None
    ensure_schema()
    with database.connection() as c:
        row=c.execute("""INSERT INTO knowledge_agent_note_staging
(note_id,ai_id,workspace_id,work_order_id,note_type,note_text,evidence,content_sha256,status,quarantine_reason)
VALUES(%s::uuid,%s,%s::uuid,%s::uuid,%s,%s,%s::jsonb,%s,%s,%s)
ON CONFLICT(note_id) DO UPDATE SET updated_at=NOW()
WHERE knowledge_agent_note_staging.content_sha256=EXCLUDED.content_sha256
RETURNING note_id::text AS note_id,content_sha256,status,quarantine_reason""",
            (note_id,ai_id,workspace_id,work_order_id,note_type,stored_text,
             json.dumps(stored_evidence,sort_keys=True,separators=(",",":"),default=str),
             digest,status,reason)).fetchone()
        if not row:
            raise KnowledgeMatrixError("Agent note ID already exists with different content; reconciliation required.")
        c.execute("INSERT INTO knowledge_access_audit(actor,action,object_type,object_ref,details) "
                  "VALUES('greenco-librarian','agent_note_stage','agent_note',%s,%s::jsonb)",
                  (note_id,json.dumps({"ai_id":ai_id,"status":row["status"],"sha256":digest},sort_keys=True)))
    return {"note_id":note_id,"content_sha256":digest,"status":row["status"],
            "verified":True,"searchable":row["status"]=="approved",
            "quarantine_reason":row["quarantine_reason"]}


def index_local_library():
    ensure_schema(); run_id=str(uuid.uuid4())
    out={"run_id":run_id,"documents_seen":0,"documents_added":0,"documents_reused":0,
         "documents_verified":0,"chunks_seen":0,"chunks_added":0,"chunks_reused":0,"errors":[]}
    with database.connection() as c:
        c.execute("INSERT INTO knowledge_ingestion_runs(run_id,status) VALUES(%s::uuid,'running')",(run_id,))
    if KNOWLEDGE_DIR.parent.exists():
        # All supported knowledge artifacts, including the durable inbox, are
        # included. Temporary credentials, runtime caches and application code
        # are intentionally outside this knowledge corpus.
        knowledge_root = KNOWLEDGE_DIR.parent
        allowed_suffixes = {".md", ".txt", ".rst", ".yaml", ".yml", ".json"}
        revision = (os.environ.get("GREENCO_KNOWLEDGE_REVISION") or os.environ.get("GITHUB_SHA") or os.environ.get("RENDER_GIT_COMMIT") or "working-tree")[:120]
        git_ref = os.environ.get("GREENCO_KNOWLEDGE_GIT_REF") or os.environ.get("GITHUB_REF_NAME") or os.environ.get("RENDER_GIT_COMMIT") or "main"
        for path in sorted(p for p in knowledge_root.rglob("*")
                           if p.is_file() and p.suffix.lower() in allowed_suffixes):
            out["documents_seen"]+=1
            rel = path.relative_to(ROOT).as_posix()
            try:
                content=path.read_text(encoding="utf-8")
                url="https://github.com/KingGreenland/GreenCo-concierge/blob/"+git_ref+"/"+rel
                src=register_source(canonical_url=url,title=path.stem.replace("-"," ").replace("_"," "),publisher="GreenCo Global",source_type="internal_repository",license_status="internal",review_status="approved",version_label=revision,metadata={"repository_path":rel,"revision":revision,"sha256":hashlib.sha256(content.encode()).hexdigest()})
                result=ingest_document(src["source_id"],content,title=path.stem,metadata={"repository_path":rel,"revision":revision})
                if not result.get("verified"):
                    raise KnowledgeMatrixError("Document ingestion returned without a verification receipt.")
                out["documents_verified"]+=1
                out["chunks_seen"]+=result["chunks_seen"]
                out["chunks_added"]+=result["chunks_added"]
                out["chunks_reused"]+=result["chunks_reused"]
                if result["document_created"]:
                    out["documents_added"]+=1
                else:
                    out["documents_reused"]+=1
                try:
                    import greenco_knowledge_catalog
                    greenco_knowledge_catalog.classify_document(result["document_id"], path.stem + "\n" + content)
                except Exception as exc:
                    out["errors"].append({"path":rel,"error_code":"catalog_"+type(exc).__name__})
            except Exception as exc:
                out["errors"].append({"path":rel,"error_code":type(exc).__name__})
    with database.connection() as c:
        c.execute("UPDATE knowledge_ingestion_runs SET status=%s,documents_seen=%s,documents_added=%s,chunks_added=%s,error_code=%s,completed_at=NOW() WHERE run_id=%s::uuid",("partial" if out["errors"] or out["documents_verified"]!=out["documents_seen"] else "completed",out["documents_seen"],out["documents_added"],out["chunks_added"],"ingestion_or_verification_errors" if out["errors"] or out["documents_verified"]!=out["documents_seen"] else None,run_id))
    try:
        import greenco_knowledge_catalog
        out["catalog_scan"] = greenco_knowledge_catalog.scan_files()
    except Exception as exc:
        out["errors"].append({"path":"knowledge_catalog_scan","error_code":type(exc).__name__})
    out["complete"] = not out["errors"] and out["documents_verified"] == out["documents_seen"]
    return out

def search(query,*,limit=5,jurisdiction_code=None,source_url=None):
    query=_text(query,"query",2000); terms=sorted(set(_tokens(query)))
    if source_url is not None: source_url=_url(source_url)
    if not terms: return []
    if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=20: raise KnowledgeMatrixError("limit must be between 1 and 20.")
    ensure_schema()
    with database.connection() as c:
        rows=c.execute("""WITH RECURSIVE jurisdiction_scope(code,parent_code) AS (
    SELECT jurisdiction_code,parent_code FROM knowledge_jurisdictions WHERE jurisdiction_code=%s
    UNION ALL
    SELECT j.jurisdiction_code,j.parent_code FROM knowledge_jurisdictions j
    JOIN jurisdiction_scope p ON j.jurisdiction_code=p.parent_code
)
SELECT c.chunk_id::text AS chunk_id,c.chunk_text,d.title,s.source_id::text AS source_id,s.canonical_url,s.publisher,s.authority_level,s.jurisdiction_code,s.version_label,s.retrieved_at
FROM knowledge_chunks c JOIN knowledge_documents d ON d.document_id=c.document_id JOIN knowledge_sources s ON s.source_id=d.source_id
WHERE d.document_status='active' AND s.review_status='approved'
AND (s.jurisdiction_code IS NULL OR %s::text IS NULL OR s.jurisdiction_code='GLOBAL' OR s.jurisdiction_code IN (SELECT code FROM jurisdiction_scope))
AND (%s::text IS NULL OR s.canonical_url=%s)
AND to_tsvector('english',c.chunk_text) @@ plainto_tsquery('english',%s)
ORDER BY CASE s.authority_level WHEN 'primary' THEN 1 WHEN 'official_guidance' THEN 2 WHEN 'standards' THEN 3 WHEN 'secondary' THEN 4 WHEN 'community' THEN 5 ELSE 6 END,s.retrieved_at DESC LIMIT 500""",(jurisdiction_code,jurisdiction_code,source_url,source_url,query)).fetchall()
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


def matrix_status():
    ensure_schema()
    with database.connection() as c:
        out={k:c.execute("SELECT COUNT(*) AS n FROM "+t).fetchone()["n"] for t,k in (("knowledge_sources","sources"),("knowledge_documents","documents"),("knowledge_chunks","chunks"),("knowledge_research_tasks","research_tasks"),("knowledge_test_cases","test_cases"))}
        out["approved_sources"]=c.execute("SELECT COUNT(*) AS n FROM knowledge_sources WHERE review_status='approved'").fetchone()["n"]
        out["pending_sources"]=c.execute("SELECT COUNT(*) AS n FROM knowledge_sources WHERE review_status='pending'").fetchone()["n"]
        out["agent_notes_pending_review"]=c.execute("SELECT COUNT(*) AS n FROM knowledge_agent_note_staging WHERE status='pending_review'").fetchone()["n"]
        out["agent_notes_quarantined"]=c.execute("SELECT COUNT(*) AS n FROM knowledge_agent_note_staging WHERE status='quarantined'").fetchone()["n"]
        out["agent_notes_approved"]=c.execute("SELECT COUNT(*) AS n FROM knowledge_agent_note_staging WHERE status='approved'").fetchone()["n"]
    return {"version":VERSION,"database_schema":"initialized",**out}

def build_worker_adapter():
    def handle(job):
        p=job.get("payload") or {}
        if not isinstance(p,dict): raise KnowledgeMatrixError("Work-order payload must be an object.")
        op=p.get("operation")
        if op=="index_local_library":
            result=index_local_library()
            return {"verified":result.get("complete") is True,"completion_kind":"local_library_index",
                    "storage_state":"verified" if result.get("complete") is True else "incomplete",
                    "result":result,"evidence_ref":"knowledge-index:"+job["work_order_id"]}
        if op=="search":
            result=search(p.get("query",""),limit=p.get("limit",5),jurisdiction_code=p.get("jurisdiction_code"))
            return {"verified":True,"completion_kind":"knowledge_retrieval","results":result,"evidence_ref":"knowledge-search:"+job["work_order_id"]}
        if op=="create_research_task":
            task=create_research_task(p.get("query",""),jurisdiction_code=p.get("jurisdiction_code"),requested_by=p.get("requested_by","coordinator"),priority=p.get("priority",50))
            return {"verified":True,"completion_kind":"research_task_registered","task":task,"evidence_ref":"knowledge-task:"+task["task_id"]}
        if op=="matrix_status":
            return {"verified":True,"completion_kind":"knowledge_matrix_status","result":matrix_status(),"evidence_ref":"knowledge-status:"+job["work_order_id"]}
        if op in {"catalog_tree","create_category","find_subcategories","classify_document","scan_files","maintenance_report","catalog_search","category_suggestions","cleanup_verified_duplicate_files"}:
            import greenco_knowledge_catalog
            return greenco_knowledge_catalog.handle_operation(job)
        raise KnowledgeMatrixError("Unsupported knowledge operation.")
    return handle
