-- Clone-only state namespace for the in-memory gate-control simulation protocol.
-- Kept separate from clone_gate_states, which belongs to registered subsystem actuators.
-- Apply only after Clone-vs-Master database identity and backup/restore are verified.
CREATE TABLE IF NOT EXISTS clone_gate_protocol_states (
    gate_id VARCHAR(80) PRIMARY KEY,
    state JSONB NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
