"""Clone-local, provider-independent progress ledger.

Append-only JSONL records belong to the running program, not a provider dashboard.
Set GREENCO_INTERNAL_PROGRESS_LOG_PATH to a mounted data directory to preserve
records across host replacement. The project-local default may be ephemeral.
"""
from __future__ import annotations
import hashlib, json, os, re, threading, uuid
from datetime import datetime, timezone
from pathlib import Path
import greenco_runtime_identity

VERSION = "greenco-internal-progress/1.0.1"
_LOCK = threading.RLock()
_SECRET_KEYS = ("password","passwd","secret","token","authorization","cookie","credential","api_key","apikey","private_key","database_url","connection_string","dsn","access_key","refresh_key")
_SECRET_PATTERNS = (re.compile(r"(?i)\bBearer\s+[^\s,;]+"), re.compile(r"(?i)(://)[^/@\s:]+:[^/@\s]+@"), re.compile(r"(?i)\b(sk-[A-Za-z0-9_-]{12,})\b"))
_MAX_EVENT_BYTES, _MAX_FIELD_TEXT, _MAX_READ = 24000, 1200, 1000

class InternalProgressError(ValueError):
    """Invalid internal progress event or query."""

def ledger_path() -> Path:
    configured = os.environ.get("GREENCO_INTERNAL_PROGRESS_LOG_PATH", "").strip()
    return Path(configured).expanduser() if configured else Path(__file__).resolve().parent / "data" / "operations" / "internal_progress.jsonl"

def storage_status() -> dict:
    """Describe ledger persistence without claiming an untested mount is durable."""
    persistent_declared = os.environ.get("GREENCO_STORAGE_PERSISTENT", "").strip().lower() == "true"
    restart_verified = os.environ.get("GREENCO_STORAGE_PERSISTENCE_VERIFIED", "").strip().lower() == "true"
    durable = persistent_declared and restart_verified
    scope = (
        "persistent_mount_verified" if durable else
        "persistent_mount_declared" if persistent_declared else
        "container_local"
    )
    return {
        "storage_scope": scope,
        "durable": durable,
        "persistent_mount_declared": persistent_declared,
        "restart_verified": restart_verified,
        "path": str(ledger_path()),
    }


def _safe(value, depth=0):
    if depth > 5: return "[depth-limited]"
    if value is None or isinstance(value,(bool,int,float)): return value
    if isinstance(value,str):
        value=value[:_MAX_FIELD_TEXT]
        for pattern,replacement in zip(_SECRET_PATTERNS,("Bearer [REDACTED]",r"\1[REDACTED]@","[REDACTED]")): value=pattern.sub(replacement,value)
        return value
    if isinstance(value,dict):
        return {str(k)[:100]:("[REDACTED]" if any(part in str(k).lower() for part in _SECRET_KEYS) else _safe(v,depth+1)) for k,v in list(value.items())[:100]}
    if isinstance(value,(list,tuple,set)): return [_safe(v,depth+1) for v in list(value)[:100]]
    return type(value).__name__

def _event_hash(event):
    body={k:v for k,v in event.items() if k!="event_hash"}
    return hashlib.sha256(json.dumps(body,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()

def record_event(component_id: str,event_type: str,*,severity="info",actor_id=None,correlation_id=None,metadata=None)->dict:
    if not isinstance(component_id,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,119}",component_id.strip()): raise InternalProgressError("valid component_id required")
    if greenco_runtime_identity.is_clone_runtime() and component_id.strip() in {
        "greenco-master-control", "greenco-coordination-ai", "greenco-master-concierge"
    }:
        raise InternalProgressError("Master-bound identities are excluded from the Clone progress ledger.")
    if not isinstance(event_type,str) or not re.fullmatch(r"[a-z][a-z0-9_.:-]{0,79}",event_type): raise InternalProgressError("valid event_type required")
    if severity not in {"info","warning","error","critical"}: raise InternalProgressError("unsupported severity")
    if metadata is not None and not isinstance(metadata,dict): raise InternalProgressError("metadata must be a mapping")
    path=ledger_path()
    try:
        with _LOCK:
            path.parent.mkdir(parents=True,exist_ok=True)
            previous_hash=None
            if path.exists():
                with path.open("rb") as existing:
                    existing.seek(0,os.SEEK_END); size=existing.tell()
                    if size:
                        existing.seek(max(0,size-32768))
                        tail=existing.read().decode("utf-8",errors="replace").splitlines()
                        for old_line in reversed(tail):
                            try:
                                old=json.loads(old_line); previous_hash=old.get("event_hash"); break
                            except (ValueError,TypeError): continue
            event={
                "event_id":str(uuid.uuid4()),"occurred_at":datetime.now(timezone.utc).isoformat(),
                "component_id":component_id.strip(),"event_type":event_type,"severity":severity,
                "actor_id":str(actor_id)[:120] if actor_id else None,
                "correlation_id":str(correlation_id)[:120] if correlation_id else None,
                "service_id":greenco_runtime_identity.logical_service_id(),
                "metadata":_safe(metadata or {}),"previous_hash":previous_hash,
            }
            event["event_hash"]=_event_hash(event)
            line=json.dumps(event,sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n"
            if len(line.encode("utf-8"))>_MAX_EVENT_BYTES: raise InternalProgressError("event exceeds local ledger size limit")
            with path.open("a",encoding="utf-8") as handle:
                handle.write(line); handle.flush(); os.fsync(handle.fileno())
        storage = storage_status()
        return {
            "recorded": True,
            **storage,
            "event_id": event["event_id"],
            "event_hash": event["event_hash"],
        }
    except OSError as exc:
        return {"recorded":False,"durable":False,"error_code":type(exc).__name__}

def read_events(*,component_id=None,limit=100)->list[dict]:
    if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=_MAX_READ: raise InternalProgressError("limit must be between 1 and 1000")
    if component_id is not None and not isinstance(component_id,str): raise InternalProgressError("component_id must be text")
    path=ledger_path()
    if not path.exists(): return []
    with _LOCK: lines=path.read_text(encoding="utf-8").splitlines()
    events=[]
    for line in reversed(lines):
        try: event=json.loads(line)
        except (ValueError,TypeError): continue
        if component_id is None or event.get("component_id")==component_id:
            events.append(event)
            if len(events)>=limit: break
    return events

def verify_ledger(*,limit=1000)->dict:
    if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=_MAX_READ: raise InternalProgressError("limit must be between 1 and 1000")
    path=ledger_path()
    if not path.exists(): return {"verified":True,"checked":0,"reason":"ledger_not_created"}
    with _LOCK: lines=path.read_text(encoding="utf-8").splitlines()
    if len(lines)>limit: lines=lines[-limit:]
    previous=None; checked=0
    for index,line in enumerate(lines):
        try: event=json.loads(line)
        except (ValueError,TypeError): return {"verified":False,"checked":checked,"reason":"invalid_json"}
        if event.get("event_hash")!=_event_hash(event): return {"verified":False,"checked":checked,"reason":"event_hash_mismatch"}
        if index and event.get("previous_hash")!=previous: return {"verified":False,"checked":checked,"reason":"chain_link_mismatch"}
        previous=event["event_hash"]; checked+=1
    return {"verified":True,"checked":checked}

def export_jsonl(*,limit=1000)->str:
    if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=_MAX_READ: raise InternalProgressError("limit must be between 1 and 1000")
    path=ledger_path()
    if not path.exists(): return ""
    with _LOCK: lines=path.read_text(encoding="utf-8").splitlines()[-limit:]
    return "\n".join(lines)+("\n" if lines else "")
