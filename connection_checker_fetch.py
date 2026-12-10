"""Bounded outbound HTTPS fetcher. Files are quarantined, never executed or auto-indexed."""
from __future__ import annotations
import http.client, ipaddress, socket, ssl, uuid, hashlib, mimetypes, os
from urllib.parse import urljoin, urlparse
import connection_checker_store as store
import database

MAX_BYTES=5*1024*1024
TIMEOUT=15
MAX_REDIRECTS=3
ALLOWED_TYPES={"text/plain","text/html","text/csv","application/pdf","application/json","application/xml","text/xml"}

class FetchError(ValueError): pass


def clamd_scanner(data: bytes) -> bool:
    """Return True only when the configured ClamAV daemon explicitly reports clean."""
    if not isinstance(data, bytes) or not data:
        raise FetchError("invalid_scan_payload")
    import artifact_security
    return artifact_security.scan_with_clamd(data) == "clean"


def malware_scanner_readiness() -> dict:
    import artifact_security
    return artifact_security.scanner_self_test()


def require_malware_scanner() -> dict:
    readiness = malware_scanner_readiness()
    if readiness.get("ready") is not True:
        raise FetchError("malware_scanner_unavailable")
    return readiness

def _resolve_public(host,port):
 try: rows=socket.getaddrinfo(host,port,type=socket.SOCK_STREAM)
 except OSError as e: raise FetchError("dns_resolution_failed") from e
 ips=[]
 for row in rows:
  ip=ipaddress.ip_address(row[4][0])
  if not ip.is_global: raise FetchError("destination_resolves_to_non_public_address")
  if str(ip) not in ips: ips.append(str(ip))
 if not ips: raise FetchError("no_public_address")
 return ips

class _PinnedHTTPSConnection(http.client.HTTPSConnection):
 def __init__(self,hostname,ip,port,timeout,context):
  super().__init__(hostname,port=port,timeout=timeout,context=context)
  self._pinned_ip=ip
 def connect(self):
  raw=socket.create_connection((self._pinned_ip,self.port),self.timeout,self.source_address)
  self.sock=self._context.wrap_socket(raw,server_hostname=self.host)

def _one(url):
 p=urlparse(store.validate_url(url)); host=p.hostname.encode("idna").decode("ascii")
 ips=_resolve_public(host,443)
 ctx=ssl.create_default_context()
 last=None
 for ip in ips:
  conn=_PinnedHTTPSConnection(host,ip,443,TIMEOUT,ctx)
  try:
   target=p.path or "/"
   if p.query: target+="?"+p.query
   conn.request("GET",target,headers={"Host":host,"User-Agent":"GreenCo-ConnectionChecker/temporary","Accept":"text/plain,text/html,application/pdf,application/json,application/xml,text/csv"})
   response=conn.getresponse()
   return conn,response,host
  except Exception as exc:
   conn.close(); last=exc
 if last: raise FetchError("https_connection_failed") from last
 raise FetchError("https_connection_failed")

def fetch_to_quarantine(session_id,transfer_id,actor):
 if os.getenv("GREENCO_CONNECTION_CHECKER_KILL_SWITCH", "").strip().lower() == "true":
  raise FetchError("connection_checker_emergency_disabled")
 state=store.status(session_id)
 item=next((x for x in state["transfers"] if x["transfer_id"]==str(transfer_id)),None)
 if not item or item["status"]!="requested": raise FetchError("transfer_not_requested")
 store.update_transfer(session_id,transfer_id,actor,"start")
 current=item["url"]
 try:
  for hop in range(MAX_REDIRECTS+1):
   conn,response,host=_one(current)
   try:
    if response.status in (301,302,303,307,308):
     loc=response.getheader("Location")
     response.read(1024)
     if not loc or hop==MAX_REDIRECTS: raise FetchError("redirect_limit_or_invalid_location")
     current=urljoin(current,loc)
     store.validate_url(current)
     continue
    if response.status!=200: raise FetchError("http_status_"+str(response.status))
    mime=(response.getheader("Content-Type") or "").split(";",1)[0].strip().lower()
    if mime not in ALLOWED_TYPES: raise FetchError("content_type_not_allowed")
    length=response.getheader("Content-Length")
    if length and int(length)>MAX_BYTES: raise FetchError("response_too_large")
    chunks=[]; total=0
    while True:
     part=response.read(min(65536,MAX_BYTES+1-total))
     if not part: break
     total+=len(part)
     if total>MAX_BYTES: raise FetchError("response_too_large")
     chunks.append(part)
    body=b"".join(chunks)
    qid=uuid.uuid4()
    digest=hashlib.sha256(body).hexdigest()
    with database.connection() as db:
     db.execute("""INSERT INTO connection_checker_quarantine
       (quarantine_id,session_id,transfer_id,requested_url,final_url,content_type,byte_count,sha256,content,review_status)
       VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,'pending')""",
       (qid,session_id,transfer_id,item["url"],current,mime,len(body),digest,body))
    store.update_transfer(session_id,transfer_id,actor,"quarantine",content=body,quarantine_ref="quarantine:"+str(qid))
    return {"quarantine_id":str(qid),"transfer_id":str(transfer_id),"status":"quarantined_pending_review",
            "sha256":digest,"bytes":len(body),"content_type":mime,"final_url":current}
   finally: conn.close()
  raise FetchError("redirect_limit")
 except Exception as exc:
  code=str(exc)[:80].lower().replace("-","_").replace(" ","_")
  try: store.update_transfer(session_id,transfer_id,actor,"fail",error_code=code if code.replace("_","").isalnum() else "fetch_failed")
  except Exception: pass
  if isinstance(exc,FetchError): raise
  raise FetchError("fetch_failed") from exc

def fetch_to_librarian_staging(session_id,transfer_id,actor):
 if os.getenv("GREENCO_CONNECTION_CHECKER_KILL_SWITCH", "").strip().lower() == "true":
  raise FetchError("connection_checker_emergency_disabled")
 """Fetch bounded HTTPS into quarantine but keep transfer in 'transferring'.

 The Librarian must scan, review source rights, and durably register the Matrix
 source before calling the intentional transferring->registered transition.
 This is deliberately distinct from the generic quarantine-only fetch route.
 """
 require_malware_scanner()
 state=store.status(session_id)
 item=next((x for x in state["transfers"] if x["transfer_id"]==str(transfer_id)),None)
 if not item or item["status"]!="requested":
  raise FetchError("transfer_not_requested")
 store.update_transfer(session_id,transfer_id,actor,"start")
 current=item["url"]
 try:
  for hop in range(MAX_REDIRECTS+1):
   conn,response,host=_one(current)
   try:
    if response.status in (301,302,303,307,308):
     loc=response.getheader("Location")
     response.read(1024)
     if not loc or hop==MAX_REDIRECTS:
      raise FetchError("redirect_limit_or_invalid_location")
     current=urljoin(current,loc)
     store.validate_url(current)
     continue
    if response.status!=200:
     raise FetchError("http_status_"+str(response.status))
    mime=(response.getheader("Content-Type") or "").split(";",1)[0].strip().lower()
    if mime not in ALLOWED_TYPES:
     raise FetchError("content_type_not_allowed")
    length=response.getheader("Content-Length")
    if length and int(length)>MAX_BYTES:
     raise FetchError("response_too_large")
    chunks=[]; total=0
    while True:
     part=response.read(min(65536,MAX_BYTES+1-total))
     if not part: break
     total+=len(part)
     if total>MAX_BYTES:
      raise FetchError("response_too_large")
     chunks.append(part)
    body=b"".join(chunks)
    if not body:
     raise FetchError("empty_response")
    qid=uuid.uuid4()
    digest=hashlib.sha256(body).hexdigest()
    with database.connection() as db:
     db.execute("""INSERT INTO connection_checker_quarantine
       (quarantine_id,session_id,transfer_id,requested_url,final_url,content_type,byte_count,sha256,content,review_status)
       VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,'pending')""",
       (qid,session_id,transfer_id,item["url"],current,mime,len(body),digest,body))
    return {"quarantine_id":str(qid),"transfer_id":str(transfer_id),
            "status":"quarantined_pending_librarian_review","sha256":digest,
            "bytes":len(body),"content_type":mime,"final_url":current,"content":body}
   finally:
    conn.close()
  raise FetchError("redirect_limit")
 except Exception as exc:
  code=str(exc)[:80].lower().replace("-","_").replace(" ","_")
  try:
   store.update_transfer(session_id,transfer_id,actor,"fail",
                         error_code=code if code.replace("_","").isalnum() else "fetch_failed")
  except Exception:
   pass
  if isinstance(exc,FetchError):
   raise
  raise FetchError("fetch_failed") from exc


def quarantine_review(quarantine_id,decision,actor,*,scanner=None):
 if decision not in {"approved","rejected"}: raise FetchError("invalid_review_decision")
 if decision=="approved" and not callable(scanner):
  raise FetchError("malware_scanner_unavailable")
 with database.connection() as db:
  row=db.execute(
   "SELECT quarantine_id,content,review_status FROM connection_checker_quarantine WHERE quarantine_id=%s FOR UPDATE",
   (quarantine_id,)
  ).fetchone()
  if not row or row["review_status"]!="pending":
   raise FetchError("quarantine_item_not_found_or_already_reviewed")
  if decision=="approved":
   try:
    clean=scanner(bytes(row["content"]))
   except Exception as exc:
    raise FetchError("malware_scan_failed") from exc
   if clean is not True:
    raise FetchError("malware_not_cleared")
  updated=db.execute(
   "UPDATE connection_checker_quarantine SET review_status=%s,reviewed_by=%s,reviewed_at=NOW() WHERE quarantine_id=%s AND review_status='pending' RETURNING quarantine_id,review_status",
   (decision,actor,quarantine_id)
  ).fetchone()
  if not updated: raise FetchError("quarantine_item_not_found_or_already_reviewed")
  return {"quarantine_id":str(updated["quarantine_id"]),"review_status":updated["review_status"]}

def read_quarantine(quarantine_id):
 with database.connection() as db:
  row=db.execute("SELECT quarantine_id,session_id,transfer_id,requested_url,final_url,content_type,byte_count,sha256,review_status,created_at FROM connection_checker_quarantine WHERE quarantine_id=%s",(quarantine_id,)).fetchone()
  if not row: raise FetchError("quarantine_item_not_found")
  return {k:(str(v) if k in {"quarantine_id","session_id","transfer_id"} else v) for k,v in row.items()}

def list_quarantine(limit=50):
 limit=max(1,min(int(limit),100))
 with database.connection() as db:
  rows=db.execute("SELECT quarantine_id,session_id,transfer_id,requested_url,final_url,content_type,byte_count,sha256,review_status,created_at FROM connection_checker_quarantine ORDER BY created_at DESC LIMIT %s",(limit,)).fetchall()
  return [{k:(str(v) if k in {"quarantine_id","session_id","transfer_id"} else v) for k,v in row.items()} for row in rows]
