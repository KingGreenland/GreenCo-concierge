"""PostgreSQL persistence for the temporary Connection Checker control plane."""
from __future__ import annotations
import hashlib, ipaddress, json, re, uuid
from datetime import datetime, timezone
from urllib.parse import urlparse
import database

VERSION = "connection-checker-store/1.0.0"
DDL = (
"""CREATE TABLE IF NOT EXISTS connection_checker_sessions (
 session_id UUID PRIMARY KEY, opened_by VARCHAR(180) NOT NULL, purpose VARCHAR(500) NOT NULL,
 status VARCHAR(16) NOT NULL DEFAULT 'active' CHECK(status IN ('active','closed')),
 sealed BOOLEAN NOT NULL DEFAULT FALSE, close_reason VARCHAR(64),
 opened_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), closed_at TIMESTAMPTZ)""",
"""CREATE TABLE IF NOT EXISTS connection_checker_transfers (
 transfer_id UUID PRIMARY KEY, session_id UUID NOT NULL REFERENCES connection_checker_sessions(session_id) ON DELETE RESTRICT,
 url TEXT NOT NULL, requester VARCHAR(180) NOT NULL,
 status VARCHAR(20) NOT NULL DEFAULT 'requested' CHECK(status IN ('requested','transferring','quarantined','registered','failed')),
 content_sha256 CHAR(64), bytes_received BIGINT NOT NULL DEFAULT 0,
 quarantine_ref VARCHAR(180), registration_ref VARCHAR(180), error_code VARCHAR(80),
 requested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 registered_at TIMESTAMPTZ)""",
"CREATE INDEX IF NOT EXISTS connection_checker_transfers_session_idx ON connection_checker_transfers(session_id, status)",
"""CREATE TABLE IF NOT EXISTS connection_checker_quarantine (
 quarantine_id UUID PRIMARY KEY, session_id UUID NOT NULL REFERENCES connection_checker_sessions(session_id),
 transfer_id UUID NOT NULL REFERENCES connection_checker_transfers(transfer_id),
 requested_url TEXT NOT NULL, final_url TEXT NOT NULL, content_type VARCHAR(120) NOT NULL,
 byte_count BIGINT NOT NULL, sha256 CHAR(64) NOT NULL, content BYTEA NOT NULL,
 review_status VARCHAR(16) NOT NULL DEFAULT 'pending' CHECK(review_status IN ('pending','approved','rejected')),
 reviewed_by VARCHAR(180), reviewed_at TIMESTAMPTZ, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""",
"""CREATE TABLE IF NOT EXISTS connection_checker_events (
 event_id BIGSERIAL PRIMARY KEY, session_id UUID NOT NULL, transfer_id UUID,
 event_type VARCHAR(48) NOT NULL, actor VARCHAR(180) NOT NULL, details JSONB NOT NULL DEFAULT '{}'::jsonb,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""",
"CREATE INDEX IF NOT EXISTS connection_checker_events_session_idx ON connection_checker_events(session_id, created_at)"
)

class CheckerError(ValueError): pass

def validate_url(url):
 if not isinstance(url,str) or len(url)>2048: raise CheckerError("Invalid source URL")
 try:
  p=urlparse(url.strip()); hostname=p.hostname; port=p.port
 except ValueError:
  raise CheckerError("Malformed source URL") from None
 if p.scheme.lower()!="https" or not hostname or p.username or p.password: raise CheckerError("Only credential-free HTTPS URLs are permitted")
 host=hostname.rstrip(".").lower()
 if host=="localhost" or host.endswith((".localhost",".local")): raise CheckerError("Local destinations are prohibited")
 try: ip=ipaddress.ip_address(host)
 except ValueError: ip=None
 if ip is not None and not ip.is_global: raise CheckerError("Non-public IP destinations are prohibited")
 if port not in (None,443): raise CheckerError("Only standard HTTPS port is permitted")
 return url.strip()

def initialize():
 raise CheckerError("Runtime schema creation is disabled; apply the reviewed migration only after Clone/Master database isolation is proven")

def verify_schema():
 """Read-only schema check; request handlers must never run DDL."""
 required = (
  "connection_checker_sessions",
  "connection_checker_transfers",
  "connection_checker_quarantine",
  "connection_checker_events",
 )
 query = """SELECT
  to_regclass('connection_checker_sessions') AS sessions,
  to_regclass('connection_checker_transfers') AS transfers,
  to_regclass('connection_checker_quarantine') AS quarantine,
  to_regclass('connection_checker_events') AS events"""
 with database.connection() as conn:
  row = conn.execute(query).fetchone()
 if not row:
  raise CheckerError("Connection Checker schema is unavailable")
 # Use explicit result aliases above; fail closed on absent tables.
 missing = [name for name, alias in (
  ("connection_checker_sessions", "sessions"),
  ("connection_checker_transfers", "transfers"),
  ("connection_checker_quarantine", "quarantine"),
  ("connection_checker_events", "events"),
 ) if not row.get(alias)]
 if missing:
  raise CheckerError("Connection Checker schema is incomplete: " + ",".join(missing))
 return {"ready": True, "tables": list(required)}

def _event(conn,sid,kind,actor,tid=None,details=None):
 conn.execute("INSERT INTO connection_checker_events(session_id,transfer_id,event_type,actor,details) VALUES(%s,%s,%s,%s,%s::jsonb)",
              (sid,tid,kind,actor,json.dumps(details or {})))

def _snapshot(conn,sid):
 s=conn.execute("SELECT * FROM connection_checker_sessions WHERE session_id=%s",(sid,)).fetchone()
 if not s: raise CheckerError("Connection session not found")
 ts=conn.execute("SELECT * FROM connection_checker_transfers WHERE session_id=%s ORDER BY requested_at,transfer_id",(sid,)).fetchall()
 return {"session_id":str(s["session_id"]),"opened_by":s["opened_by"],"purpose":s["purpose"],"status":s["status"],
         "sealed":s["sealed"],"opened_at":s["opened_at"],"closed_at":s["closed_at"],"close_reason":s["close_reason"],
         "transfers":[{k:(str(v) if k in ("transfer_id","session_id") else v) for k,v in t.items() if k not in ("requested_at","updated_at")} for t in ts]}

def activate(actor,purpose):
 if not actor or len(actor)>180 or not isinstance(purpose,str) or not purpose.strip() or len(purpose)>500: raise CheckerError("Actor and bounded purpose are required")
 sid=uuid.uuid4()
 with database.connection() as c:
  c.execute("INSERT INTO connection_checker_sessions(session_id,opened_by,purpose,status) VALUES(%s,%s,%s,'active')",(sid,actor,purpose.strip()))
  _event(c,sid,"activated",actor)
  return _snapshot(c,sid)

def request_download(sid,actor,url):
 url=validate_url(url); tid=uuid.uuid4()
 with database.connection() as c:
  s=c.execute("SELECT * FROM connection_checker_sessions WHERE session_id=%s FOR UPDATE",(sid,)).fetchone()
  if not s or s["status"]!="active" or s["sealed"]: raise CheckerError("Session is not accepting requests")
  c.execute("INSERT INTO connection_checker_transfers(transfer_id,session_id,url,requester,status) VALUES(%s,%s,%s,%s,'requested')",(tid,sid,url,actor))
  _event(c,sid,"download_requested",actor,tid,{"url":url})
  return _snapshot(c,sid)

def update_transfer(sid,tid,actor,action,content=None,quarantine_ref=None,registration_ref=None,error_code=None):
 with database.connection() as c:
  s=c.execute("SELECT * FROM connection_checker_sessions WHERE session_id=%s FOR UPDATE",(sid,)).fetchone()
  if not s or s["status"]!="active": raise CheckerError("Session is not active")
  t=c.execute("SELECT * FROM connection_checker_transfers WHERE transfer_id=%s AND session_id=%s FOR UPDATE",(tid,sid)).fetchone()
  if not t: raise CheckerError("Transfer not found")
  if action=="start" and t["status"]=="requested":
   c.execute("UPDATE connection_checker_transfers SET status='transferring',updated_at=NOW() WHERE transfer_id=%s",(tid,))
  elif action=="quarantine" and t["status"]=="transferring":
   if not isinstance(content,bytes) or not quarantine_ref or len(quarantine_ref)>180: raise CheckerError("Quarantined bytes and durable quarantine reference required")
   c.execute("""UPDATE connection_checker_transfers SET status='quarantined',content_sha256=%s,bytes_received=%s,
    quarantine_ref=%s,updated_at=NOW() WHERE transfer_id=%s""",
    (hashlib.sha256(content).hexdigest(),len(content),quarantine_ref,tid))
  elif action=="complete" and t["status"]=="transferring":
   if not isinstance(content,bytes) or not registration_ref or len(registration_ref)>180: raise CheckerError("Bytes and durable Librarian registration reference required")
   c.execute("""UPDATE connection_checker_transfers SET status='registered',content_sha256=%s,bytes_received=%s,
    registration_ref=%s,registered_at=NOW(),updated_at=NOW() WHERE transfer_id=%s""",
    (hashlib.sha256(content).hexdigest(),len(content),registration_ref,tid))
  elif action=="fail" and t["status"] in ("requested","transferring"):
   if not isinstance(error_code,str) or not re.fullmatch(r"[a-z0-9_]{1,80}",error_code): raise CheckerError("Invalid bounded failure code")
   c.execute("UPDATE connection_checker_transfers SET status='failed',error_code=%s,updated_at=NOW() WHERE transfer_id=%s",(error_code,tid))
  else: raise CheckerError("Invalid transfer state transition")
  _event(c,sid,{"start":"download_started","quarantine":"download_quarantined","complete":"download_registered","fail":"download_failed"}[action],actor,tid)
  _auto_close(c,sid)
  return _snapshot(c,sid)

def _auto_close(c,sid):
 s=c.execute("SELECT * FROM connection_checker_sessions WHERE session_id=%s FOR UPDATE",(sid,)).fetchone()
 pending=c.execute("SELECT COUNT(*) AS n FROM connection_checker_transfers WHERE session_id=%s AND status IN ('requested','transferring')",(sid,)).fetchone()["n"]
 if s and s["status"]=="active" and s["sealed"] and pending==0:
  c.execute("UPDATE connection_checker_sessions SET status='closed',closed_at=NOW(),close_reason='batch_drained' WHERE session_id=%s",(sid,))
  _event(c,sid,"session_auto_closed","system")

def seal(sid,actor):
 with database.connection() as c:
  s=c.execute("SELECT * FROM connection_checker_sessions WHERE session_id=%s FOR UPDATE",(sid,)).fetchone()
  if not s or s["status"]!="active": raise CheckerError("Session is not active")
  c.execute("UPDATE connection_checker_sessions SET sealed=TRUE WHERE session_id=%s",(sid,))
  _event(c,sid,"batch_sealed",actor); _auto_close(c,sid)
  return _snapshot(c,sid)

def close(sid,actor):
 with database.connection() as c:
  s=c.execute("SELECT * FROM connection_checker_sessions WHERE session_id=%s FOR UPDATE",(sid,)).fetchone()
  if not s or s["status"]!="active": raise CheckerError("Session is not active")
  pending=c.execute("SELECT COUNT(*) AS n FROM connection_checker_transfers WHERE session_id=%s AND status IN ('requested','transferring')",(sid,)).fetchone()["n"]
  if pending:
   raise CheckerError("Cannot close while transfers are pending; seal the batch and wait for terminal transfer states")
  c.execute("UPDATE connection_checker_sessions SET status='closed',closed_at=NOW(),close_reason='administrator_manual_close' WHERE session_id=%s",(sid,))
  _event(c,sid,"session_manually_closed",actor)
  return _snapshot(c,sid)

def status(sid):
 with database.connection() as c: return _snapshot(c,sid)

def recent(limit=50):
 limit=max(1,min(int(limit),100))
 with database.connection() as c:
  ids=c.execute("SELECT session_id FROM connection_checker_sessions ORDER BY opened_at DESC LIMIT %s",(limit,)).fetchall()
  return [_snapshot(c,r["session_id"]) for r in ids]


def request_owner_close(sid, actor):
    """Seal an owner-operated session and durably audit the explicit close request."""
    if not actor or len(actor) > 180:
        raise CheckerError("Owner actor is required")
    with database.connection() as c:
        s = c.execute(
            "SELECT * FROM connection_checker_sessions WHERE session_id=%s FOR UPDATE",
            (sid,),
        ).fetchone()
        if not s:
            raise CheckerError("Connection session not found")
        if s["status"] == "closed":
            return _snapshot(c, sid)
        pending = c.execute(
            "SELECT COUNT(*) AS n FROM connection_checker_transfers "
            "WHERE session_id=%s AND status IN ('requested','transferring')",
            (sid,),
        ).fetchone()["n"]
        if not s["sealed"]:
            c.execute(
                "UPDATE connection_checker_sessions SET sealed=TRUE WHERE session_id=%s",
                (sid,),
            )
        _event(c, sid, "owner_close_requested", actor,
               details={"pending_transfers": int(pending)})
        _auto_close(c, sid)
        return _snapshot(c, sid)
