-- Clone-only supervisor window and audit persistence.
-- Apply only after Clone-vs-Master database identity and backup/restore are independently verified.
CREATE TABLE IF NOT EXISTS clone_supervisor_windows (
    window_id VARCHAR(80) PRIMARY KEY,
    actor VARCHAR(180) NOT NULL,
    status VARCHAR(24) NOT NULL CHECK (
        status IN ('opening','active','closing','rollback_incomplete','restore_failed',
                   'failed_closed','closed_and_restored')
    ),
    started_at TIMESTAMPTZ NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    regular_mode_snapshot JSONB NOT NULL DEFAULT '{}'::jsonb,
    internal_open BOOLEAN NOT NULL DEFAULT FALSE,
    finished_at TIMESTAMPTZ,
    finish_reason VARCHAR(160),
    rollback_errors JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE UNIQUE INDEX IF NOT EXISTS clone_supervisor_one_active_window_idx
    ON clone_supervisor_windows ((1))
    WHERE status IN ('opening','active','closing','rollback_incomplete','restore_failed');
CREATE INDEX IF NOT EXISTS clone_supervisor_windows_expiry_idx
    ON clone_supervisor_windows(status, expires_at);
CREATE TABLE IF NOT EXISTS clone_supervisor_events (
    event_id BIGSERIAL PRIMARY KEY,
    window_id VARCHAR(80) NOT NULL,
    actor VARCHAR(180) NOT NULL,
    event_type VARCHAR(64) NOT NULL,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS clone_supervisor_events_window_idx
    ON clone_supervisor_events(window_id, created_at);
