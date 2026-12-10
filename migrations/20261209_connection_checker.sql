-- Connection Checker schema migration
-- Apply only after Clone/Master database identity and isolation are independently verified.
-- Never execute this file from an HTTP request handler or application startup.
CREATE TABLE IF NOT EXISTS connection_checker_sessions (
 session_id UUID PRIMARY KEY,
 opened_by VARCHAR(180) NOT NULL,
 purpose VARCHAR(500) NOT NULL,
 status VARCHAR(16) NOT NULL DEFAULT 'active' CHECK(status IN ('active','closed')),
 sealed BOOLEAN NOT NULL DEFAULT FALSE,
 close_reason VARCHAR(64),
 opened_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 closed_at TIMESTAMPTZ
);
CREATE TABLE IF NOT EXISTS connection_checker_transfers (
 transfer_id UUID PRIMARY KEY,
 session_id UUID NOT NULL REFERENCES connection_checker_sessions(session_id) ON DELETE RESTRICT,
 url TEXT NOT NULL,
 requester VARCHAR(180) NOT NULL,
 status VARCHAR(20) NOT NULL DEFAULT 'requested' CHECK(status IN ('requested','transferring','quarantined','registered','failed')),
 content_sha256 CHAR(64),
 bytes_received BIGINT NOT NULL DEFAULT 0,
 quarantine_ref VARCHAR(180),
 registration_ref VARCHAR(180),
 error_code VARCHAR(80),
 requested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 registered_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS connection_checker_transfers_session_idx ON connection_checker_transfers(session_id, status);
CREATE TABLE IF NOT EXISTS connection_checker_quarantine (
 quarantine_id UUID PRIMARY KEY,
 session_id UUID NOT NULL REFERENCES connection_checker_sessions(session_id),
 transfer_id UUID NOT NULL REFERENCES connection_checker_transfers(transfer_id),
 requested_url TEXT NOT NULL,
 final_url TEXT NOT NULL,
 content_type VARCHAR(120) NOT NULL,
 byte_count BIGINT NOT NULL,
 sha256 CHAR(64) NOT NULL,
 content BYTEA NOT NULL,
 review_status VARCHAR(16) NOT NULL DEFAULT 'pending' CHECK(review_status IN ('pending','approved','rejected')),
 reviewed_by VARCHAR(180),
 reviewed_at TIMESTAMPTZ,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS connection_checker_events (
 event_id BIGSERIAL PRIMARY KEY,
 session_id UUID NOT NULL,
 transfer_id UUID,
 event_type VARCHAR(48) NOT NULL,
 actor VARCHAR(180) NOT NULL,
 details JSONB NOT NULL DEFAULT '{}'::jsonb,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS connection_checker_events_session_idx ON connection_checker_events(session_id, created_at);
