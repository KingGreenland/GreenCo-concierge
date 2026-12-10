"""Auditable, human-reviewed investment-agent advancement workflow.

This module stores rank evidence and owner decisions. It never changes tools,
permissions, spending limits, approval authority, or agent mandates.
"""
from __future__ import annotations

import hashlib
import json
import uuid
from datetime import date

import database
from advancement_classification import (
    ADVANCEMENT_EVIDENCE_CRITERIA,
    INVESTMENT_ADVANCEMENT_RANKS,
)

class AdvancementReviewError(ValueError):
    """Invalid advancement evidence or review transition."""

TRACK = "investment_agent"
REQUIRED_EVIDENCE = tuple(
    key for key in ADVANCEMENT_EVIDENCE_CRITERIA
    if key != "net_profitability_where_applicable"
)

def _text(value, field, limit, required=True):
    if value is None and not required:
        return None
    if not isinstance(value, str):
        raise AdvancementReviewError(field + " must be text")
    value = value.strip()
    if required and not value:
        raise AdvancementReviewError(field + " is required")
    if len(value) > limit:
        raise AdvancementReviewError(field + " is too long")
    return value or None

def ensure_schema():
    if not database.database_url():
        raise RuntimeError("DATABASE_URL is not configured")
    database.initialize_once()
    import greenco_ai_registry
    greenco_ai_registry.ensure_schema()
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ai_advancement_state (
                ai_id VARCHAR(80) PRIMARY KEY REFERENCES greenco_ai_registry(ai_id) ON DELETE RESTRICT,
                track VARCHAR(40) NOT NULL CHECK (track='investment_agent'),
                current_rank VARCHAR(40) NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ai_advancement_reviews (
                review_id UUID PRIMARY KEY,
                ai_id VARCHAR(80) NOT NULL REFERENCES greenco_ai_registry(ai_id) ON DELETE RESTRICT,
                track VARCHAR(40) NOT NULL CHECK (track='investment_agent'),
                current_rank VARCHAR(40) NOT NULL,
                proposed_rank VARCHAR(40) NOT NULL,
                review_period_start DATE NOT NULL,
                review_period_end DATE NOT NULL,
                evidence JSONB NOT NULL,
                evidence_sha256 CHAR(64) NOT NULL,
                status VARCHAR(20) NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending','approved','rejected')),
                proposed_by VARCHAR(254) NOT NULL,
                reviewed_by VARCHAR(254),
                review_note VARCHAR(1000),
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                reviewed_at TIMESTAMPTZ,
                CHECK (review_period_end > review_period_start)
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS ai_advancement_reviews_status_idx ON ai_advancement_reviews(status, created_at DESC)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ai_advancement_events (
                event_id BIGSERIAL PRIMARY KEY,
                ai_id VARCHAR(80) NOT NULL REFERENCES greenco_ai_registry(ai_id) ON DELETE RESTRICT,
                review_id UUID REFERENCES ai_advancement_reviews(review_id) ON DELETE RESTRICT,
                event_type VARCHAR(24) NOT NULL CHECK (event_type IN ('rank_initialized','promotion_proposed','promotion_approved','promotion_rejected')),
                previous_rank VARCHAR(40),
                new_rank VARCHAR(40),
                actor VARCHAR(254) NOT NULL,
                details JSONB NOT NULL DEFAULT '{}'::jsonb,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS ai_advancement_events_ai_idx ON ai_advancement_events(ai_id, created_at DESC)")

def _normalize_evidence(evidence):
    if not isinstance(evidence, list) or len(evidence) < len(REQUIRED_EVIDENCE) or len(evidence) > 20:
        raise AdvancementReviewError("Evidence must cover every required criterion.")
    normalized = {}
    allowed = set(ADVANCEMENT_EVIDENCE_CRITERIA)
    for item in evidence:
        if not isinstance(item, dict) or set(item) - {"criterion","evidence_ref","summary","observed_value"}:
            raise AdvancementReviewError("Evidence entries must contain criterion, evidence_ref, summary and optional observed_value only.")
        criterion = _text(item.get("criterion"), "criterion", 80)
        if criterion not in allowed or criterion in normalized:
            raise AdvancementReviewError("Evidence criteria must be recognized and unique.")
        normalized[criterion] = {
            "criterion": criterion,
            "evidence_ref": _text(item.get("evidence_ref"), "evidence_ref", 500),
            "summary": _text(item.get("summary"), "summary", 1000),
            "observed_value": _text(item.get("observed_value"), "observed_value", 160, False),
        }
    missing = set(REQUIRED_EVIDENCE) - set(normalized)
    if missing:
        raise AdvancementReviewError("Missing required evidence criteria: " + ", ".join(sorted(missing)))
    return [normalized[key] for key in sorted(normalized)]

def propose_advancement(*, ai_id, proposed_rank, evidence, period_start, period_end, proposed_by):
    ai_id = _text(ai_id, "ai_id", 80)
    import greenco_ai_registry
    ai_id = greenco_ai_registry._scope_ai_id(ai_id)
    proposed_by = _text(proposed_by, "proposed_by", 254)
    proposed_rank = _text(proposed_rank, "proposed_rank", 40)
    if proposed_rank not in INVESTMENT_ADVANCEMENT_RANKS:
        raise AdvancementReviewError("Unsupported investment-agent rank.")
    try:
        start, end = date.fromisoformat(period_start), date.fromisoformat(period_end)
    except (TypeError, ValueError):
        raise AdvancementReviewError("Review period dates must use YYYY-MM-DD.")
    if end <= start:
        raise AdvancementReviewError("Review period end must be after its start.")
    normalized = _normalize_evidence(evidence)
    evidence_json = json.dumps(normalized, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(evidence_json.encode("utf-8")).hexdigest()
    review_id = str(uuid.uuid4())
    ensure_schema()
    with database.connection() as conn:
        ai = conn.execute("SELECT ai_id,domain,role FROM greenco_ai_registry WHERE ai_id=%s", (ai_id,)).fetchone()
        if not ai:
            raise AdvancementReviewError("AI must exist in the registry before an advancement review.")
        if ai["domain"] != "investment" and "investment" not in (ai.get("role") or "").casefold():
            raise AdvancementReviewError("Investment advancement ranks are restricted to registered investment agents.")
        state = conn.execute("SELECT current_rank FROM ai_advancement_state WHERE ai_id=%s FOR UPDATE", (ai_id,)).fetchone()
        if state is None:
            current_rank = INVESTMENT_ADVANCEMENT_RANKS[0]
            conn.execute("INSERT INTO ai_advancement_state(ai_id,track,current_rank) VALUES(%s,'investment_agent',%s)", (ai_id,current_rank))
            conn.execute("INSERT INTO ai_advancement_events(ai_id,event_type,new_rank,actor,details) VALUES(%s,'rank_initialized',%s,%s,'{}'::jsonb)", (ai_id,current_rank,proposed_by))
        else:
            current_rank = state["current_rank"]
        current_index = INVESTMENT_ADVANCEMENT_RANKS.index(current_rank)
        if current_index >= len(INVESTMENT_ADVANCEMENT_RANKS)-1 or INVESTMENT_ADVANCEMENT_RANKS[current_index+1] != proposed_rank:
            raise AdvancementReviewError("Only the next sequential rank may be proposed.")
        row = conn.execute("""
            INSERT INTO ai_advancement_reviews
                (review_id,ai_id,track,current_rank,proposed_rank,review_period_start,review_period_end,evidence,evidence_sha256,proposed_by)
            VALUES(%s::uuid,%s,'investment_agent',%s,%s,%s,%s,%s::jsonb,%s,%s)
            RETURNING review_id::text AS review_id,status,ai_id,current_rank,proposed_rank,evidence_sha256,created_at
        """, (review_id,ai_id,current_rank,proposed_rank,start,end,evidence_json,digest,proposed_by)).fetchone()
        conn.execute("INSERT INTO ai_advancement_events(ai_id,review_id,event_type,previous_rank,new_rank,actor,details) VALUES(%s,%s::uuid,'promotion_proposed',%s,%s,%s,%s::jsonb)",
                     (ai_id,review_id,current_rank,proposed_rank,proposed_by,json.dumps({"evidence_sha256":digest,"period_start":str(start),"period_end":str(end)})))
    return dict(row)

def list_reviews(*, status="pending", limit=50):
    if status not in {"pending","approved","rejected","all"}:
        raise AdvancementReviewError("Unsupported review status.")
    if isinstance(limit,bool) or not isinstance(limit,int) or not 1 <= limit <= 100:
        raise AdvancementReviewError("limit must be between 1 and 100.")
    ensure_schema()
    with database.connection() as conn:
        rows=conn.execute("""
            SELECT review_id::text AS review_id,ai_id,track,current_rank,proposed_rank,
                   review_period_start,review_period_end,evidence,evidence_sha256,status,
                   proposed_by,reviewed_by,review_note,created_at,reviewed_at
            FROM ai_advancement_reviews
            WHERE (%s='all' OR status=%s)
            ORDER BY created_at DESC LIMIT %s
        """,(status,status,limit)).fetchall()
    return [dict(row) for row in rows]

def decide_review(*, review_id, decision, reviewed_by, note=None):
    try:
        review_id=str(uuid.UUID(str(review_id)))
    except (TypeError,ValueError,AttributeError):
        raise AdvancementReviewError("review_id must be a UUID.") from None
    if decision not in {"approved","rejected"}:
        raise AdvancementReviewError("Decision must be approved or rejected.")
    reviewer=_text(reviewed_by,"reviewed_by",254)
    note=_text(note,"note",1000,False)
    if decision == "approved" and not note:
        raise AdvancementReviewError("An owner review note is required to attest that supporting evidence was inspected.")
    ensure_schema()
    with database.connection() as conn:
        review=conn.execute("SELECT * FROM ai_advancement_reviews WHERE review_id=%s::uuid FOR UPDATE",(review_id,)).fetchone()
        if not review:
            raise AdvancementReviewError("Advancement review not found.")
        if review["status"] != "pending":
            raise AdvancementReviewError("Advancement review has already been decided.")
        canonical_evidence = json.dumps(review["evidence"], sort_keys=True, separators=(",", ":"))
        current_digest = hashlib.sha256(canonical_evidence.encode("utf-8")).hexdigest()
        if current_digest != review["evidence_sha256"]:
            raise AdvancementReviewError("Evidence snapshot integrity check failed; reject this review and investigate the audit trail.")
        if decision == "approved":
            state=conn.execute("SELECT current_rank FROM ai_advancement_state WHERE ai_id=%s FOR UPDATE",(review["ai_id"],)).fetchone()
            if not state or state["current_rank"] != review["current_rank"]:
                raise AdvancementReviewError("The worker's rank changed; create a fresh review.")
            conn.execute("UPDATE ai_advancement_state SET current_rank=%s,updated_at=NOW() WHERE ai_id=%s",(review["proposed_rank"],review["ai_id"]))
        conn.execute("""
            UPDATE ai_advancement_reviews SET status=%s,reviewed_by=%s,review_note=%s,reviewed_at=NOW()
            WHERE review_id=%s::uuid
        """,(decision,reviewer,note,review_id))
        conn.execute("""
            INSERT INTO ai_advancement_events(ai_id,review_id,event_type,previous_rank,new_rank,actor,details)
            VALUES(%s,%s::uuid,%s,%s,%s,%s,%s::jsonb)
        """,(review["ai_id"],review_id,"promotion_approved" if decision=="approved" else "promotion_rejected",
              review["current_rank"],review["proposed_rank"] if decision=="approved" else review["current_rank"],
              reviewer,json.dumps({"note":note or ""})))
    return {"review_id":review_id,"ai_id":review["ai_id"],"decision":decision,
            "current_rank":review["proposed_rank"] if decision=="approved" else review["current_rank"],
            "evidence_reviewed_by_owner":decision=="approved",
            "authority_changed":False,"permissions_changed":False}

def advancement_status(ai_id):
    ai_id=_text(ai_id,"ai_id",80)
    import greenco_ai_registry
    ai_id=greenco_ai_registry._scope_ai_id(ai_id)
    ensure_schema()
    with database.connection() as conn:
        state=conn.execute("SELECT ai_id,track,current_rank,updated_at FROM ai_advancement_state WHERE ai_id=%s",(ai_id,)).fetchone()
        pending=conn.execute("SELECT COUNT(*) AS count FROM ai_advancement_reviews WHERE ai_id=%s AND status='pending'",(ai_id,)).fetchone()
        events=conn.execute("SELECT event_type,previous_rank,new_rank,actor,details,created_at FROM ai_advancement_events WHERE ai_id=%s ORDER BY created_at DESC LIMIT 20",(ai_id,)).fetchall()
    return {"state":dict(state) if state else None,"pending_reviews":pending["count"],"history":[dict(x) for x in events]}
