"""Privacy-conscious complaint intake and encrypted evidence preservation.

Sensitive report fields, evidence filenames and evidence bytes are encrypted with
a dedicated Fernet key before database storage. Access is restricted to the existing
administrator session. This module does not identify suspects, geolocate visitors,
or transmit reports to authorities.
"""
import base64
import hashlib
import json
import os
import re
from datetime import datetime, timezone

import psycopg
from psycopg.rows import dict_row
from cryptography.fernet import Fernet, InvalidToken
import artifact_security
import email_validation

MAX_EVIDENCE_FILES = 4
MAX_EVIDENCE_BYTES = 2 * 1024 * 1024
MAX_TOTAL_EVIDENCE_BYTES = 5 * 1024 * 1024
ALLOWED_SEVERITIES = {"standard", "elevated", "high", "critical"}
ALLOWED_STATUSES = {"received", "reviewing", "awaiting_information", "referred", "closed"}
ALLOWED_TYPES = {
    "scam", "impersonation", "payment_fraud", "account_takeover",
    "phishing", "non_delivery", "extortion", "other",
}
ALLOWED_MEDIA_TYPES = {
    "application/pdf", "image/jpeg", "image/png", "image/gif", "image/webp",
    "text/plain", "message/rfc822", "application/octet-stream",
}


class ComplaintValidationError(ValueError):
    pass


class ComplaintEncryptionUnavailable(RuntimeError):
    pass


def _fernet():
    key = os.environ.get("COMPLAINT_DATA_ENCRYPTION_KEY", "").strip()
    if not key:
        raise ComplaintEncryptionUnavailable(
            "Complaint data encryption is not configured; report storage is unavailable."
        )
    try:
        return Fernet(key.encode("ascii"))
    except (ValueError, UnicodeEncodeError):
        raise ComplaintEncryptionUnavailable(
            "Complaint data encryption key is invalid; report storage is unavailable."
        ) from None


def _encrypt_json(fernet, value):
    return fernet.encrypt(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def _decrypt_json(fernet, ciphertext):
    if not ciphertext:
        raise ComplaintEncryptionUnavailable(
            "Encrypted complaint data is unavailable; the encryption key or stored record must be checked."
        )
    try:
        return json.loads(fernet.decrypt(bytes(ciphertext)).decode("utf-8"))
    except (InvalidToken, ValueError, UnicodeDecodeError):
        raise ComplaintEncryptionUnavailable(
            "Complaint data could not be decrypted; verify the configured encryption key."
        ) from None


def _decrypt_report(row):
    result = dict(row)
    payload = _decrypt_json(_fernet(), result.get("reporter_data_ciphertext"))
    result.update(payload)
    result.pop("reporter_data_ciphertext", None)
    return result


def _decrypt_evidence_metadata(row):
    result = dict(row)
    metadata = _decrypt_json(_fernet(), result.get("metadata_ciphertext"))
    result.update(metadata)
    result.pop("metadata_ciphertext", None)
    return result


def _migrate_legacy_plaintext(conn):
    legacy_reports = conn.execute("""
        SELECT id, reporter_name, reporter_email, incident_type, incident_date,
               description, claimed_loss_minor, currency, payment_rail,
               transaction_reference, suspect_reference, relevant_urls, immediate_risk
        FROM complaint_reports WHERE reporter_data_ciphertext IS NULL
    """).fetchall()
    legacy_evidence = conn.execute("""
        SELECT id, filename, content FROM complaint_evidence
        WHERE metadata_ciphertext IS NULL
    """).fetchall()
    legacy_audit = conn.execute("""
        SELECT id, details FROM complaint_audit_events
        WHERE details_ciphertext IS NULL
    """).fetchall()
    if not legacy_reports and not legacy_evidence and not legacy_audit:
        return
    fernet = _fernet()
    for row in legacy_reports:
        payload = {
            "reporter_name": row["reporter_name"],
            "reporter_email": row["reporter_email"],
            "incident_type": row["incident_type"],
            "incident_date": row["incident_date"],
            "description": row["description"],
            "claimed_loss_minor": row["claimed_loss_minor"],
            "currency": row["currency"],
            "payment_rail": row["payment_rail"],
            "transaction_reference": row["transaction_reference"],
            "suspect_reference": row["suspect_reference"],
            "relevant_urls": row["relevant_urls"],
            "immediate_risk": row["immediate_risk"],
        }
        conn.execute("""
            UPDATE complaint_reports
            SET reporter_name='[encrypted]', reporter_email='[encrypted]',
                incident_type='other', incident_date=NULL, description='[encrypted]',
                claimed_loss_minor=NULL, currency=NULL, payment_rail='',
                transaction_reference='', suspect_reference='', relevant_urls='',
                immediate_risk=FALSE, reporter_data_ciphertext=%s
            WHERE id=%s
        """, (_encrypt_json(fernet, payload), row["id"]))
    for row in legacy_evidence:
        encrypted_content = fernet.encrypt(bytes(row["content"]))
        encrypted_metadata = _encrypt_json(fernet, {"filename": row["filename"]})
        conn.execute("""
            UPDATE complaint_evidence
            SET filename='[encrypted]', content=%s, metadata_ciphertext=%s
            WHERE id=%s
        """, (encrypted_content, encrypted_metadata, row["id"]))
    for row in legacy_audit:
        conn.execute("""
            UPDATE complaint_audit_events
            SET details='{}'::jsonb, details_ciphertext=%s
            WHERE id=%s
        """, (_encrypt_json(fernet, row["details"]), row["id"]))


def _db():
    import database
    database._require_clone_database_isolation()
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        raise RuntimeError("DATABASE_URL is not configured")
    connection = psycopg.connect(url, row_factory=dict_row, connect_timeout=5)
    import greenco_database_identity
    greenco_database_identity.verify_clone_database_connection(connection)
    return connection


def initialize():
    with _db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS complaint_reports (
                id BIGSERIAL PRIMARY KEY,
                public_ref VARCHAR(32) NOT NULL UNIQUE,
                reporter_name VARCHAR(120) NOT NULL,
                reporter_email VARCHAR(180) NOT NULL,
                reporter_data_ciphertext BYTEA,
                incident_type VARCHAR(32) NOT NULL CHECK (incident_type IN
                    ('scam','impersonation','payment_fraud','account_takeover','phishing','non_delivery','extortion','other')),
                incident_date TEXT,
                description TEXT NOT NULL,
                claimed_loss_minor BIGINT CHECK (claimed_loss_minor IS NULL OR claimed_loss_minor >= 0),
                currency VARCHAR(12),
                payment_rail VARCHAR(80),
                transaction_reference VARCHAR(220),
                suspect_reference TEXT,
                relevant_urls TEXT,
                immediate_risk BOOLEAN NOT NULL DEFAULT FALSE,
                authority_disclosure_consent BOOLEAN NOT NULL DEFAULT FALSE,
                status VARCHAR(32) NOT NULL DEFAULT 'received'
                    CHECK (status IN ('received','reviewing','awaiting_information','referred','closed')),
                severity VARCHAR(16) NOT NULL DEFAULT 'standard'
                    CHECK (severity IN ('standard','elevated','high','critical')),
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("ALTER TABLE complaint_reports ADD COLUMN IF NOT EXISTS reporter_data_ciphertext BYTEA")
        conn.execute("CREATE INDEX IF NOT EXISTS complaint_reports_queue_idx ON complaint_reports (severity, created_at DESC)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS complaint_evidence (
                id BIGSERIAL PRIMARY KEY,
                report_id BIGINT NOT NULL REFERENCES complaint_reports(id) ON DELETE RESTRICT,
                filename VARCHAR(180) NOT NULL,
                media_type VARCHAR(120) NOT NULL,
                byte_length BIGINT NOT NULL CHECK (byte_length BETWEEN 1 AND 2097152),
                sha256 CHAR(64) NOT NULL,
                content BYTEA NOT NULL,
                metadata_ciphertext BYTEA,
                uploaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("ALTER TABLE complaint_evidence ADD COLUMN IF NOT EXISTS metadata_ciphertext BYTEA")
        conn.execute("CREATE INDEX IF NOT EXISTS complaint_evidence_report_idx ON complaint_evidence (report_id, uploaded_at)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS complaint_audit_events (
                id BIGSERIAL PRIMARY KEY,
                report_id BIGINT NOT NULL REFERENCES complaint_reports(id) ON DELETE RESTRICT,
                actor_type VARCHAR(24) NOT NULL CHECK (actor_type IN ('reporter','administrator')),
                event_type VARCHAR(48) NOT NULL,
                details JSONB NOT NULL DEFAULT '{}'::jsonb,
                details_ciphertext BYTEA,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("ALTER TABLE complaint_audit_events ADD COLUMN IF NOT EXISTS details_ciphertext BYTEA")
        conn.execute("CREATE INDEX IF NOT EXISTS complaint_audit_report_idx ON complaint_audit_events (report_id, created_at)")
        _migrate_legacy_plaintext(conn)


def _text(data, key, maximum, required=False):
    value = data.get(key, "")
    if not isinstance(value, str):
        raise ComplaintValidationError(key + " must be text")
    value = value.strip()
    if any((ord(ch) < 32 and ch not in "\n\r\t") or ord(ch) == 127 for ch in value):
        raise ComplaintValidationError(key + " contains unsupported control characters")
    if required and not value:
        raise ComplaintValidationError(key + " is required")
    if len(value) > maximum:
        raise ComplaintValidationError(key + " is too long")
    return value


def _evidence_items(items):
    if items is None:
        return []
    if not isinstance(items, list) or len(items) > MAX_EVIDENCE_FILES:
        raise ComplaintValidationError("Attach up to four evidence files")
    parsed, total = [], 0
    for item in items:
        if not isinstance(item, dict):
            raise ComplaintValidationError("Invalid evidence item")
        filename = _text(item, "filename", 180, True)
        media_type = _text(item, "media_type", 120, True).lower()
        if media_type not in ALLOWED_MEDIA_TYPES:
            raise ComplaintValidationError("Evidence file type is not supported")
        encoded = item.get("content_base64")
        if not isinstance(encoded, str) or not encoded:
            raise ComplaintValidationError("Evidence file content is required")
        if len(encoded) > ((MAX_EVIDENCE_BYTES + 2) // 3) * 4:
            raise ComplaintValidationError("Evidence file exceeds the encoded size limit")
        try:
            raw = base64.b64decode(encoded, validate=True)
        except (ValueError, base64.binascii.Error):
            raise ComplaintValidationError("Evidence file encoding is invalid")
        if not raw or len(raw) > MAX_EVIDENCE_BYTES:
            raise ComplaintValidationError("Each evidence file must be 1 byte to 2 MB")
        total += len(raw)
        if total > MAX_TOTAL_EVIDENCE_BYTES:
            raise ComplaintValidationError("Combined evidence files exceed 5 MB")
        try:
            inspected = artifact_security.inspect_upload(filename, media_type, raw)
        except artifact_security.MalwareDetected:
            raise ComplaintValidationError(
                "Malware was detected. Evidence was rejected and was not stored."
            ) from None
        except artifact_security.ScannerUnavailable:
            raise ComplaintValidationError(
                "Evidence upload is unavailable until malware scanning is configured."
            ) from None
        except artifact_security.ArtifactSecurityError as exc:
            raise ComplaintValidationError(str(exc)) from None
        parsed.append((inspected["filename"], inspected["media_type"], raw, inspected["sha256"]))
    return parsed


def create_report(data):
    if not isinstance(data, dict):
        raise ComplaintValidationError("Invalid complaint report")
    name = _text(data, "reporter_name", 120, True)
    email = _text(data, "reporter_email", 180, True).lower()
    if not email_validation.is_valid_email(email):
        raise ComplaintValidationError("Enter a valid contact email")
    incident_type = data.get("incident_type")
    if not isinstance(incident_type, str) or incident_type not in ALLOWED_TYPES:
        raise ComplaintValidationError("Choose a valid incident type")
    description = _text(data, "description", 8000, True)
    incident_date = _text(data, "incident_date", 80)
    currency = _text(data, "currency", 12).upper()
    if currency and not re.fullmatch(r"[A-Z]{3}", currency):
        raise ComplaintValidationError("Currency must be a three-letter currency code")
    payment_rail = _text(data, "payment_rail", 80)
    tx_ref = _text(data, "transaction_reference", 220)
    suspect = _text(data, "suspect_reference", 2000)
    urls = _text(data, "relevant_urls", 2000)
    loss = data.get("claimed_loss_minor")
    if loss in (None, ""):
        loss = None
    elif isinstance(loss, bool) or not isinstance(loss, int) or loss < 0 or loss > 10**15:
        raise ComplaintValidationError("Claimed loss must be a non-negative integer in minor currency units")
    if loss is not None and not currency:
        raise ComplaintValidationError("Currency is required when reporting a financial loss")
    if not isinstance(data.get("authority_disclosure_consent", False), bool):
        raise ComplaintValidationError("Authority disclosure consent must be yes or no")
    if not isinstance(data.get("immediate_risk", False), bool):
        raise ComplaintValidationError("Immediate risk must be yes or no")
    fernet = _fernet()
    evidence = _evidence_items(data.get("evidence"))
    immediate = data.get("immediate_risk", False)
    severity = "critical" if immediate else ("high" if loss and loss > 0 else "elevated" if incident_type != "other" else "standard")
    import secrets
    public_ref = "GC-" + secrets.token_hex(6).upper()
    reporter_payload = {
        "reporter_name": name,
        "reporter_email": email,
        "incident_type": incident_type,
        "incident_date": incident_date,
        "description": description,
        "claimed_loss_minor": loss,
        "currency": currency,
        "payment_rail": payment_rail,
        "transaction_reference": tx_ref,
        "suspect_reference": suspect,
        "relevant_urls": urls,
        "immediate_risk": immediate,
    }
    encrypted_report = _encrypt_json(fernet, reporter_payload)
    with _db() as conn:
        row = conn.execute("""
            INSERT INTO complaint_reports (
                public_ref, reporter_name, reporter_email, reporter_data_ciphertext,
                incident_type, incident_date, description, claimed_loss_minor, currency,
                payment_rail, transaction_reference, suspect_reference, relevant_urls,
                immediate_risk, authority_disclosure_consent, severity
            ) VALUES (%s,'[encrypted]','[encrypted]',%s,'other',NULL,'[encrypted]',NULL,NULL,
                      '', '', '', '',FALSE,%s,%s)
            RETURNING id, public_ref, severity, created_at
        """, (public_ref, encrypted_report,
              data.get("authority_disclosure_consent", False), severity)).fetchone()
        for filename, media_type, raw, digest in evidence:
            encrypted_content = fernet.encrypt(raw)
            encrypted_metadata = _encrypt_json(fernet, {"filename": filename})
            conn.execute("""
                INSERT INTO complaint_evidence (
                    report_id, filename, media_type, byte_length, sha256, content, metadata_ciphertext
                ) VALUES (%s,'[encrypted]',%s,%s,%s,%s,%s)
            """, (row["id"], media_type, len(raw), digest, encrypted_content, encrypted_metadata))
        conn.execute("""
            INSERT INTO complaint_audit_events (
                report_id, actor_type, event_type, details, details_ciphertext
            ) VALUES (%s, 'reporter', 'report_submitted', '{}'::jsonb, %s)
        """, (row["id"], _encrypt_json(fernet, {
            "evidence_count": len(evidence),
            "authority_disclosure_consent": data.get("authority_disclosure_consent", False),
        })))
        return row


def list_reports(limit=200):
    with _db() as conn:
        rows = conn.execute("""
            SELECT r.id, r.public_ref, r.reporter_name, r.reporter_email,
                   r.reporter_data_ciphertext, r.incident_type, r.description,
                   r.claimed_loss_minor, r.currency, r.payment_rail,
                   r.transaction_reference, r.suspect_reference, r.relevant_urls,
                   r.immediate_risk, r.authority_disclosure_consent, r.status, r.severity,
                   r.created_at, r.updated_at,
                   (SELECT COUNT(*) FROM complaint_evidence e WHERE e.report_id=r.id) AS evidence_count
            FROM complaint_reports r
            ORDER BY CASE r.severity WHEN 'critical' THEN 0 WHEN 'high' THEN 1
                WHEN 'elevated' THEN 2 ELSE 3 END, r.created_at DESC
            LIMIT %s
        """, (max(1, min(int(limit), 200)),)).fetchall()
    return [_decrypt_report(row) for row in rows]


def get_report(report_id):
    with _db() as conn:
        row = conn.execute("SELECT * FROM complaint_reports WHERE id=%s", (report_id,)).fetchone()
    return _decrypt_report(row) if row else None


def list_evidence(report_id):
    with _db() as conn:
        rows = conn.execute("""
            SELECT id, filename, media_type, byte_length, sha256, metadata_ciphertext, uploaded_at
            FROM complaint_evidence WHERE report_id=%s ORDER BY uploaded_at, id
        """, (report_id,)).fetchall()
    return [_decrypt_evidence_metadata(row) for row in rows]


def get_evidence(report_id, evidence_id):
    with _db() as conn:
        row = conn.execute("""
            SELECT filename, media_type, byte_length, sha256, content, metadata_ciphertext
            FROM complaint_evidence WHERE report_id=%s AND id=%s
        """, (report_id, evidence_id)).fetchone()
    if not row:
        return None
    result = _decrypt_evidence_metadata(row)
    try:
        result["content"] = _fernet().decrypt(bytes(row["content"]))
    except (InvalidToken, ValueError):
        raise ComplaintEncryptionUnavailable(
            "Complaint evidence could not be decrypted; verify the configured encryption key."
        ) from None
    return result


def update_report(report_id, status, note, actor="administrator"):
    if not isinstance(status, str) or status not in ALLOWED_STATUSES:
        raise ComplaintValidationError("Invalid complaint status")
    if not isinstance(note, str) or not isinstance(actor, str):
        raise ComplaintValidationError("Complaint status note and actor must be text")
    note = note.strip()[:1000]
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in note + actor):
        raise ComplaintValidationError("Complaint status note contains unsupported control characters")
    with _db() as conn:
        row = conn.execute("""
            UPDATE complaint_reports SET status=%s, updated_at=NOW()
            WHERE id=%s RETURNING id, public_ref, status, updated_at
        """, (status, report_id)).fetchone()
        if row:
            conn.execute("""
                INSERT INTO complaint_audit_events (
                    report_id, actor_type, event_type, details, details_ciphertext
                ) VALUES (%s, %s, 'status_updated', '{}'::jsonb, %s)
            """, (report_id, actor, _encrypt_json(_fernet(), {"status": status, "note": note})))
        return row


def record_disclosure(report_id, authority, legal_basis, approved_by):
    """Record a human-reviewed disclosure event; never sends data externally."""
    fields = (authority, legal_basis, approved_by)
    limits = (180, 1000, 180)
    if any(not isinstance(value, str) for value in fields):
        raise ComplaintValidationError("Authority, legal basis and approving reviewer must be text")
    authority, legal_basis, approved_by = (value.strip() for value in fields)
    if not authority or not legal_basis or not approved_by:
        raise ComplaintValidationError("Authority, legal basis and approving reviewer are required")
    if any(len(value) > limit for value, limit in zip((authority, legal_basis, approved_by), limits)):
        raise ComplaintValidationError("Disclosure text exceeds the allowed length")
    if any(ord(ch) < 32 or ord(ch) == 127 for value in (authority, legal_basis, approved_by) for ch in value):
        raise ComplaintValidationError("Disclosure text contains unsupported control characters")
    with _db() as conn:
        report = conn.execute("""
            SELECT public_ref, authority_disclosure_consent FROM complaint_reports
            WHERE id=%s FOR UPDATE
        """, (report_id,)).fetchone()
        if not report:
            return None
        if not report["authority_disclosure_consent"]:
            raise ComplaintValidationError("Reporter did not consent to authority disclosure")
        conn.execute("""
            INSERT INTO complaint_audit_events (
                report_id, actor_type, event_type, details, details_ciphertext
            ) VALUES (%s, 'administrator', 'authority_disclosure_recorded', '{}'::jsonb, %s)
        """, (report_id, _encrypt_json(_fernet(), {
            "authority": authority, "legal_basis": legal_basis, "approved_by": approved_by,
        })))
        return report

def list_audit_events(report_id):
    with _db() as conn:
        rows = conn.execute("""
            SELECT id, report_id, actor_type, event_type, details,
                   details_ciphertext, created_at
            FROM complaint_audit_events
            WHERE report_id=%s ORDER BY created_at, id
        """, (report_id,)).fetchall()
    fernet = _fernet()
    result = []
    for row in rows:
        item = dict(row)
        item["details"] = _decrypt_json(fernet, item.get("details_ciphertext"))
        item.pop("details_ciphertext", None)
        result.append(item)
    return result


def record_evidence_access(report_id, evidence_id, actor):
    if not isinstance(actor, str) or not actor.strip() or len(actor) > 180 or any(ord(ch) < 32 or ord(ch) == 127 for ch in actor):
        raise ComplaintValidationError("Evidence access actor is invalid")
    with _db() as conn:
        exists = conn.execute(
            "SELECT id FROM complaint_evidence WHERE report_id=%s AND id=%s",
            (report_id, evidence_id),
        ).fetchone()
        if not exists:
            return False
        conn.execute("""
            INSERT INTO complaint_audit_events (
                report_id, actor_type, event_type, details, details_ciphertext
            ) VALUES (%s, 'administrator', 'evidence_accessed', '{}'::jsonb, %s)
        """, (report_id, _encrypt_json(_fernet(), {
            "evidence_id": evidence_id, "actor": str(actor)[:180],
        })))
        return True
