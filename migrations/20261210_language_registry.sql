-- GreenCo Clone language package registry migration.
-- OWNER-APPROVED MIGRATION ONLY. Never execute from application startup.
-- Apply only after the Clone database identity and dedicated role grants are verified.
BEGIN;

CREATE TABLE IF NOT EXISTS public.knowledge_language_registry (
    record_type TEXT NOT NULL CHECK (record_type IN ('package', 'agent', 'rollout')),
    record_key TEXT NOT NULL,
    payload JSONB NOT NULL,
    content_hash CHAR(64) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (record_type, record_key),
    CHECK (length(record_key) BETWEEN 2 AND 200)
);

CREATE INDEX IF NOT EXISTS knowledge_language_registry_type_updated_idx
    ON public.knowledge_language_registry (record_type, updated_at DESC);

CREATE TABLE IF NOT EXISTS public.knowledge_language_audit (
    audit_id UUID PRIMARY KEY,
    actor TEXT NOT NULL CHECK (length(actor) BETWEEN 1 AND 160),
    action TEXT NOT NULL CHECK (length(action) BETWEEN 1 AND 120),
    record_ref TEXT NOT NULL CHECK (length(record_ref) BETWEEN 1 AND 240),
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS knowledge_language_audit_ref_time_idx
    ON public.knowledge_language_audit (record_ref, occurred_at DESC);

CREATE INDEX IF NOT EXISTS knowledge_language_audit_action_time_idx
    ON public.knowledge_language_audit (action, occurred_at DESC);

COMMENT ON TABLE public.knowledge_language_registry IS
    'Versioned Clone-only language packages, agent profiles, and rollout state.';

COMMENT ON TABLE public.knowledge_language_audit IS
    'Append-only audit trail for Clone language package and agent rollout changes.';

-- Grant plan (apply only after role creation and review):
-- GRANT SELECT ON public.knowledge_language_registry, public.knowledge_language_audit
--   TO greenco_matrix_reader;
-- GRANT SELECT, INSERT, UPDATE ON public.knowledge_language_registry
--   TO greenco_matrix_writer;
-- GRANT SELECT, INSERT ON public.knowledge_language_audit
--   TO greenco_matrix_writer;
-- Do not grant UPDATE/DELETE/TRUNCATE on the audit table.
-- Do not grant schema CREATE, table ownership, role membership, or access to non-Matrix tables.

COMMIT;
