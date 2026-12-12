-- Clone-only durable administrative gate overrides.
-- Do not apply until Clone-vs-Master database identity and backup/restore are independently verified.
CREATE TABLE IF NOT EXISTS clone_gate_overrides (
    gate_id VARCHAR(120) PRIMARY KEY,
    state VARCHAR(24) NOT NULL CHECK (state IN ('NORMAL_OPERATIONAL','OPEN','CLOSED')),
    actor VARCHAR(180) NOT NULL,
    purpose VARCHAR(500) NOT NULL DEFAULT '',
    approval_ref VARCHAR(180) NOT NULL,
    expires_at TIMESTAMPTZ,
    revision BIGINT NOT NULL DEFAULT 1,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK ((state = 'OPEN' AND expires_at IS NOT NULL) OR
           (state <> 'OPEN' AND expires_at IS NULL)),
    CHECK (state <> 'OPEN' OR expires_at <= updated_at + INTERVAL '30 minutes')
);
CREATE TABLE IF NOT EXISTS clone_gate_override_events (
    event_id BIGSERIAL PRIMARY KEY,
    gate_id VARCHAR(120) NOT NULL,
    actor VARCHAR(180) NOT NULL,
    event_type VARCHAR(64) NOT NULL,
    previous_state VARCHAR(24),
    requested_state VARCHAR(24) NOT NULL,
    approval_ref VARCHAR(180) NOT NULL,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS clone_gate_override_events_gate_idx
    ON clone_gate_override_events(gate_id, created_at);
