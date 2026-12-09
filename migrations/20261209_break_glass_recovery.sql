-- Break-glass replay-protection audit schema.
-- Apply only after Clone/Master database identity and isolation are independently verified.
-- Never execute this migration from application startup or an HTTP request.
CREATE TABLE IF NOT EXISTS break_glass_recovery_events (
    id BIGSERIAL PRIMARY KEY,
    token_jti VARCHAR(80) NOT NULL UNIQUE,
    action VARCHAR(40) NOT NULL CHECK (action IN ('diagnostics', 'recovery_manifest')),
    outcome VARCHAR(20) NOT NULL CHECK (outcome = 'authorized'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE OR REPLACE FUNCTION reject_break_glass_recovery_event_mutation()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'break-glass recovery audit is append-only';
END;
$$;

DROP TRIGGER IF EXISTS break_glass_recovery_events_no_mutation
    ON break_glass_recovery_events;
CREATE TRIGGER break_glass_recovery_events_no_mutation
BEFORE UPDATE OR DELETE ON break_glass_recovery_events
FOR EACH ROW EXECUTE FUNCTION reject_break_glass_recovery_event_mutation();
