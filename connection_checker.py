"""Connection Checker: bounded outbound research sessions for Concierge and Librarian.

The checker never exposes Matrix/database endpoints to the public Internet. It manages
outbound research batches only. A session stays open until its request batch is sealed
AND every registered transfer is terminal; a single completed file never closes a
batch that still has pending work.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import re
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from urllib.parse import urlparse

VERSION = "connection-checker/1.0.0"
_ALLOWED_ROLES = {"concierge", "librarian", "administrator"}
_ALLOWED_SCHEMES = {"https"}
_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,159}$")


class ConnectionCheckerError(ValueError):
    """A request violates the Connection Checker contract."""


def validate_source_url(url: str) -> str:
    """Accept HTTPS public hostnames only; reject credentials and literal private IPs.

    The HTTP fetch adapter must repeat DNS/IP checks for every redirect and connection.
    This validation is a policy gate, not a complete SSRF defense by itself.
    """
    if not isinstance(url, str) or len(url) > 2048:
        raise ConnectionCheckerError("Source URL is invalid.")
    try:
        parsed = urlparse(url.strip())
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        raise ConnectionCheckerError("Source URL is malformed.") from None
    if parsed.scheme.lower() not in _ALLOWED_SCHEMES or not hostname:
        raise ConnectionCheckerError("Only HTTPS source URLs are permitted.")
    if parsed.username or parsed.password:
        raise ConnectionCheckerError("Credentials embedded in source URLs are prohibited.")
    host = hostname.rstrip(".").lower()
    if host == "localhost" or host.endswith(".localhost") or host.endswith(".local"):
        raise ConnectionCheckerError("Local network destinations are prohibited.")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None and (not address.is_global):
        raise ConnectionCheckerError("Non-public IP destinations are prohibited.")
    if port not in (None, 443):
        raise ConnectionCheckerError("Only the standard HTTPS port is permitted.")
    return url.strip()


@dataclass
class Transfer:
    transfer_id: str
    url: str
    requester: str
    status: str = "requested"
    content_sha256: str | None = None
    bytes_received: int = 0
    registration_ref: str | None = None
    error_code: str | None = None
    registered_at: str | None = None


@dataclass
class Session:
    session_id: str
    opened_by: str
    purpose: str
    status: str = "active"
    sealed: bool = False
    transfers: dict[str, Transfer] = field(default_factory=dict)
    opened_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    closed_at: str | None = None
    close_reason: str | None = None


class ConnectionChecker:
    """Thread-safe state machine; persist events through the supplied audit callback.

    Production wiring must supply a durable audit callback and a fetch adapter that
    enforces DNS/IP checks, redirect limits, byte/time limits, malware scanning and
    quarantine before calling register_complete().
    """

    def __init__(self, audit=None):
        self._lock = threading.RLock()
        self._sessions: dict[str, Session] = {}
        self._audit = audit or (lambda event: None)

    @staticmethod
    def _actor(actor: str, role: str) -> str:
        if role not in _ALLOWED_ROLES:
            raise ConnectionCheckerError("Actor role is not authorized.")
        if not isinstance(actor, str) or not _ID_RE.fullmatch(actor):
            raise ConnectionCheckerError("A valid authenticated actor ID is required.")
        return actor

    def activate(self, *, actor: str, role: str, purpose: str) -> dict:
        actor = self._actor(actor, role)
        if not isinstance(purpose, str) or not purpose.strip() or len(purpose) > 500:
            raise ConnectionCheckerError("A bounded session purpose is required.")
        with self._lock:
            session = Session(str(uuid.uuid4()), actor, purpose.strip())
            self._sessions[session.session_id] = session
            self._record("session_activated", session, actor=actor, role=role)
            return self._snapshot(session)

    def request_download(self, session_id: str, *, actor: str, role: str, url: str) -> dict:
        actor = self._actor(actor, role)
        url = validate_source_url(url)
        with self._lock:
            session = self._get_active(session_id)
            if session.sealed:
                raise ConnectionCheckerError("This request batch is sealed.")
            transfer = Transfer(str(uuid.uuid4()), url, actor)
            session.transfers[transfer.transfer_id] = transfer
            self._record("download_requested", session, transfer=transfer, actor=actor)
            return self._transfer_snapshot(transfer)

    def mark_transferring(self, session_id: str, transfer_id: str, *, actor: str, role: str) -> dict:
        actor = self._actor(actor, role)
        with self._lock:
            session = self._get_active(session_id)
            transfer = self._get_transfer(session, transfer_id)
            if transfer.status != "requested":
                raise ConnectionCheckerError("Only a requested transfer can start.")
            transfer.status = "transferring"
            self._record("download_started", session, transfer=transfer, actor=actor)
            return self._transfer_snapshot(transfer)

    def register_complete(self, session_id: str, transfer_id: str, *, actor: str,
                          role: str, content: bytes, registration_ref: str) -> dict:
        actor = self._actor(actor, role)
        if not isinstance(content, bytes):
            raise ConnectionCheckerError("Completed download content must be bytes.")
        if not isinstance(registration_ref, str) or not _ID_RE.fullmatch(registration_ref):
            raise ConnectionCheckerError("A durable Librarian registration reference is required.")
        with self._lock:
            session = self._get_active(session_id)
            transfer = self._get_transfer(session, transfer_id)
            if transfer.status != "transferring":
                raise ConnectionCheckerError("Transfer must be active before completion.")
            transfer.content_sha256 = hashlib.sha256(content).hexdigest()
            transfer.bytes_received = len(content)
            transfer.registration_ref = registration_ref
            transfer.registered_at = datetime.now(timezone.utc).isoformat()
            transfer.status = "registered"
            self._record("download_registered", session, transfer=transfer, actor=actor)
            self._close_if_drained(session)
            return self._transfer_snapshot(transfer)

    def mark_failed(self, session_id: str, transfer_id: str, *, actor: str,
                    role: str, error_code: str) -> dict:
        actor = self._actor(actor, role)
        if not isinstance(error_code, str) or not re.fullmatch(r"[a-z0-9_]{1,80}", error_code):
            raise ConnectionCheckerError("A bounded error code is required.")
        with self._lock:
            session = self._get_active(session_id)
            transfer = self._get_transfer(session, transfer_id)
            if transfer.status not in {"requested", "transferring"}:
                raise ConnectionCheckerError("Only an unfinished transfer can fail.")
            transfer.status = "failed"
            transfer.error_code = error_code
            self._record("download_failed", session, transfer=transfer, actor=actor)
            self._close_if_drained(session)
            return self._transfer_snapshot(transfer)

    def seal_batch(self, session_id: str, *, actor: str, role: str) -> dict:
        actor = self._actor(actor, role)
        with self._lock:
            session = self._get_active(session_id)
            session.sealed = True
            self._record("batch_sealed", session, actor=actor)
            self._close_if_drained(session)
            return self._snapshot(session)

    def close(self, session_id: str, *, actor: str, role: str) -> dict:
        actor = self._actor(actor, role)
        if role != "administrator":
            raise ConnectionCheckerError("Manual close requires administrator authority.")
        with self._lock:
            session = self._get_active(session_id)
            unfinished = any(t.status in {"requested", "transferring"} for t in session.transfers.values())
            if unfinished:
                raise ConnectionCheckerError(
                    "Cannot close while transfers are pending; seal the batch and wait for terminal transfer states."
                )
            session.status = "closed"
            session.closed_at = datetime.now(timezone.utc).isoformat()
            session.close_reason = "administrator_manual_close"
            self._record("session_manually_closed", session, actor=actor)
            return self._snapshot(session)

    def status(self, session_id: str) -> dict:
        with self._lock:
            return self._snapshot(self._get(session_id))

    def _close_if_drained(self, session: Session) -> None:
        # Do not close on an individual completion while requests remain open.
        unfinished = any(t.status in {"requested", "transferring"} for t in session.transfers.values())
        if session.sealed and not unfinished:
            session.status = "closed"
            session.closed_at = datetime.now(timezone.utc).isoformat()
            session.close_reason = "batch_drained"
            self._record("session_auto_closed", session)

    def _record(self, event: str, session: Session, **extra) -> None:
        payload = {"event": event, "session_id": session.session_id,
                   "at": datetime.now(timezone.utc).isoformat(), **extra}
        if "transfer" in payload:
            payload["transfer"] = self._transfer_snapshot(payload["transfer"])
        self._audit(payload)

    def _get(self, session_id: str) -> Session:
        try:
            return self._sessions[session_id]
        except KeyError:
            raise ConnectionCheckerError("Connection session was not found.") from None

    def _get_active(self, session_id: str) -> Session:
        session = self._get(session_id)
        if session.status != "active":
            raise ConnectionCheckerError("Connection session is not active.")
        return session

    @staticmethod
    def _get_transfer(session: Session, transfer_id: str) -> Transfer:
        try:
            return session.transfers[transfer_id]
        except KeyError:
            raise ConnectionCheckerError("Download request was not found.") from None

    @staticmethod
    def _transfer_snapshot(t: Transfer) -> dict:
        return {"transfer_id": t.transfer_id, "url": t.url, "requester": t.requester,
                "status": t.status, "content_sha256": t.content_sha256,
                "bytes_received": t.bytes_received, "registration_ref": t.registration_ref,
                "error_code": t.error_code, "registered_at": t.registered_at}

    @classmethod
    def _snapshot(cls, s: Session) -> dict:
        return {"session_id": s.session_id, "opened_by": s.opened_by, "purpose": s.purpose,
                "status": s.status, "sealed": s.sealed, "opened_at": s.opened_at,
                "closed_at": s.closed_at, "close_reason": s.close_reason,
                "transfers": [cls._transfer_snapshot(t) for t in s.transfers.values()]}
