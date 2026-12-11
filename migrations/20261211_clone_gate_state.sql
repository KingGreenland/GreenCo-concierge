-- Clone-only gate state and audit persistence.
-- Apply only after Clone-vs-Master database identity and backup/restore are independently verified.
-- Runtime code never creates these tables.
CREATE TABLE IF NOT EXISTS clone_gate_states (
    gate_id VARCHAR(80) PRIMARY KEY,
    state JSONB NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS clone_gate_events (
    event_id UUID PRIMARY KEY,
    gate_id VARCHAR(80),
    actor VARCHAR(120) NOT NULL,
    event_type VARCHAR(80) NOT NULL,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    occurred_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS clone_gate_events_gate_idx
    ON clone_gate_events(gate_id, occurred_at DESC);
CREATE INDEX IF NOT EXISTS clone_gate_events_created_idx
    ON clone_gate_events(created_at DESC);
