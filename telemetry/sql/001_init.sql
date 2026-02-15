-- Opt-in telemetry foundation schema for Supabase analytics.
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS public.telemetry_events (
    event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source TEXT NOT NULL CHECK (char_length(source) BETWEEN 1 AND 64),
    session_id TEXT NOT NULL CHECK (char_length(session_id) BETWEEN 1 AND 128),
    repo_hash TEXT NOT NULL CHECK (char_length(repo_hash) BETWEEN 1 AND 128),
    event_name TEXT NOT NULL CHECK (
        event_name IN (
            'telemetry_opt_in_changed',
            'session_started',
            'skill_invoked',
            'tool_called',
            'skill_succeeded',
            'skill_failed'
        )
    ),
    payload JSONB NOT NULL DEFAULT '{}'::JSONB,
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS idx_telemetry_events_source_time
    ON public.telemetry_events (source, occurred_at DESC);
CREATE INDEX IF NOT EXISTS idx_telemetry_events_repo_time
    ON public.telemetry_events (repo_hash, occurred_at DESC);
CREATE INDEX IF NOT EXISTS idx_telemetry_events_name_time
    ON public.telemetry_events (event_name, occurred_at DESC);

CREATE OR REPLACE VIEW public.telemetry_repo_metrics_daily AS
SELECT
    source,
    repo_hash,
    date_trunc('day', occurred_at)::DATE AS metric_date,
    COUNT(*) AS total_events,
    COUNT(DISTINCT session_id) AS unique_sessions,
    COUNT(*) FILTER (WHERE event_name = 'skill_invoked') AS skill_invocations,
    COUNT(*) FILTER (WHERE event_name = 'tool_called') AS tool_calls,
    COUNT(*) FILTER (WHERE event_name = 'skill_succeeded') AS successful_runs,
    COUNT(*) FILTER (WHERE event_name = 'skill_failed') AS failed_runs
FROM public.telemetry_events
GROUP BY source, repo_hash, date_trunc('day', occurred_at)::DATE;

COMMENT ON VIEW public.telemetry_repo_metrics_daily IS
'Dashboard-ready daily repo telemetry metrics derived from telemetry_events.';
