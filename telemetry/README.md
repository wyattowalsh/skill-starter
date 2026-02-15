# Telemetry foundations (Supabase)

This directory provides an **opt-in** telemetry foundation for dashboard analytics.

## Opt-in behavior

Telemetry is disabled by default. The collector performs no network writes unless:

- `TELEMETRY_ENABLED=true`
- Supabase URL and key are configured

Environment template (`.env.example`) uses placeholders only:

```env
TELEMETRY_ENABLED=<true|false>
TELEMETRY_SUPABASE_URL=<https://YOUR_PROJECT_REF.supabase.co>
TELEMETRY_SUPABASE_SERVICE_ROLE_KEY=<YOUR_SUPABASE_SERVICE_ROLE_KEY>
TELEMETRY_SOURCE=<skill-starter>
```

## Minimal event taxonomy

`telemetry_events.event_name` accepts this starter taxonomy:

- `telemetry_opt_in_changed`
- `session_started`
- `skill_invoked`
- `tool_called`
- `skill_succeeded`
- `skill_failed`

Each event stores:

- `event_id` (idempotency key)
- `source`
- `session_id`
- `repo_hash`
- `event_name`
- `payload` (allowlisted keys)
- `occurred_at`

## SQL bootstrap

Run SQL in order inside Supabase SQL editor:

1. `telemetry/sql/001_init.sql`
2. `telemetry/sql/002_policies.sql`

`001_init.sql` defines:

- `public.telemetry_events` (raw event store)
- `public.telemetry_repo_metrics_daily` (dashboard-ready aggregate shape)

## Collector contract

`telemetry/python/collector.py` exposes idempotent writes:

- `TelemetryCollector.upsert_event(...)`
- `TelemetryCollector.upsert_events(...)`

Both methods upsert on `event_id` (`on_conflict="event_id"`) so retries do not duplicate events.

## Dashboard-ready query shape

Use the aggregate view directly for dashboards:

```sql
SELECT
  metric_date,
  source,
  repo_hash,
  total_events,
  unique_sessions,
  skill_invocations,
  tool_calls,
  successful_runs,
  failed_runs
FROM public.telemetry_repo_metrics_daily
WHERE source = 'skill-starter'
  AND metric_date >= CURRENT_DATE - INTERVAL '14 days'
ORDER BY metric_date DESC;
```
