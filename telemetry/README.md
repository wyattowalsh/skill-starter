# Telemetry System

Privacy-first, opt-in telemetry for skill execution tracking and repository metrics.

## Overview

This telemetry system provides:
- **Opt-in behavior**: Disabled by default, requires explicit `TELEMETRY_ENABLED=true`
- **Idempotent operations**: Safe retries with event_id-based deduplication
- **Dashboard-ready queries**: Pre-aggregated metrics and materialized views
- **Privacy controls**: Row-level security policies and retention management

## Quick Start

### 1. Configuration

Copy `.env.example` to `.env` and configure:

```bash
cp .env.example .env
```

Edit `.env` with your database credentials:

```bash
TELEMETRY_ENABLED=true
TELEMETRY_DB_HOST=localhost
TELEMETRY_DB_PORT=5432
TELEMETRY_DB_NAME=skill_telemetry
TELEMETRY_DB_USER=telemetry_user
TELEMETRY_DB_PASSWORD=your_secure_password_here
```

**Important**: Never commit `.env` with real secrets. Only `.env.example` should be in version control.

### 2. Database Setup

Initialize the database schema:

```bash
# Create database
createdb skill_telemetry

# Run initialization scripts
psql -d skill_telemetry -f telemetry/sql/001_init.sql
psql -d skill_telemetry -f telemetry/sql/002_policies.sql
```

### 3. Usage

```python
from telemetry.python.collector import get_collector

collector = get_collector()

# Opt-in check
if collector.enabled:
    # Log skill start
    collector.log_event('skill_start', skill_name='code-reviewer')
    
    # Log tool call
    collector.log_event('tool_call', tool_name='grep', duration_ms=150, success=True)
    
    # Log skill completion
    collector.log_event('skill_complete', 
                       skill_name='code-reviewer', 
                       duration_ms=5420, 
                       success=True)
    
    # Refresh aggregated metrics
    collector.refresh_metrics()
```

## Opt-in Behavior

Telemetry is **disabled by default**. Users must explicitly enable it:

1. Set `TELEMETRY_ENABLED=true` in `.env`
2. Provide valid database credentials
3. Telemetry collector checks `enabled` flag before any operation

```python
collector = get_collector()

# Always check before logging
if collector.enabled:
    collector.log_event('skill_start', skill_name='planner')
```

If telemetry is disabled or database connection fails, operations silently return `False` without disrupting skill execution.

## Database Schema

### Core Tables

#### `skill_events`
Granular event tracking for skill execution:

- `event_id` (UUID, PK): Unique identifier for idempotent inserts
- `session_id` (TEXT): Session tracking identifier
- `timestamp` (TIMESTAMPTZ): Event timestamp
- `event_type` (TEXT): Event category: `skill_start`, `skill_complete`, `skill_error`, `tool_call`, `agent_spawn`
- `skill_name`, `agent_type`, `tool_name`: Context identifiers
- `duration_ms` (INTEGER): Operation duration
- `success` (BOOLEAN): Success/failure flag
- `error_message` (TEXT): Error details if failed
- `metadata` (JSONB): Flexible additional data
- `repo_path`, `repo_name`, `git_branch`, `git_commit_sha`: Repository context

**Indexes**: Optimized for queries by session, timestamp, event type, skill name, and repo name.

#### `repo_metrics`
Daily aggregated metrics per repository:

- `repo_name`, `date` (PK): Composite key
- `total_sessions`, `total_events`, `total_tool_calls`, `total_skill_executions`, `total_errors`: Counters
- `success_rate` (NUMERIC): Percentage of successful operations
- `avg_duration_ms` (INTEGER): Average operation duration
- `top_skills` (JSONB): Top 10 most-used skills with counts
- `last_updated` (TIMESTAMPTZ): Refresh timestamp

#### `dashboard_summary` (Materialized View)
Pre-aggregated view for fast dashboard queries:

- Daily rollups of all events
- Active session counts
- Tool call and skill execution counts
- Success rates and average durations
- Skills used per day

**Refresh**: `REFRESH MATERIALIZED VIEW CONCURRENTLY dashboard_summary;`

### Functions

#### `refresh_repo_metrics(target_date DATE)`
Aggregates events into `repo_metrics` table for specified date:

```sql
SELECT refresh_repo_metrics(CURRENT_DATE);
```

Performs upsert (ON CONFLICT DO UPDATE) for idempotent execution.

#### `cleanup_old_events(retention_days INTEGER)`
Deletes events older than retention period (default 90 days):

```sql
SELECT cleanup_old_events(90);
```

## Dashboard-Ready Query Shapes

### Recent Activity Summary

```sql
SELECT 
    date,
    active_sessions,
    total_events,
    tool_calls,
    completed_skills,
    success_rate,
    avg_duration_ms
FROM dashboard_summary
WHERE date >= CURRENT_DATE - 7
ORDER BY date DESC;
```

### Top Skills by Repository

```sql
SELECT 
    repo_name,
    date,
    top_skills,
    total_skill_executions,
    success_rate
FROM repo_metrics
WHERE date >= CURRENT_DATE - 30
ORDER BY date DESC, total_skill_executions DESC;
```

### Error Analysis

```sql
SELECT 
    date_trunc('day', timestamp) as day,
    event_type,
    skill_name,
    COUNT(*) as error_count,
    array_agg(DISTINCT error_message) as error_messages
FROM skill_events
WHERE success = false 
  AND timestamp >= NOW() - INTERVAL '7 days'
GROUP BY day, event_type, skill_name
ORDER BY error_count DESC;
```

### Session Duration Analysis

```sql
SELECT 
    session_id,
    MIN(timestamp) as session_start,
    MAX(timestamp) as session_end,
    MAX(timestamp) - MIN(timestamp) as session_duration,
    COUNT(*) as total_events,
    COUNT(*) FILTER (WHERE event_type = 'tool_call') as tool_calls
FROM skill_events
WHERE timestamp >= CURRENT_DATE
GROUP BY session_id
ORDER BY session_duration DESC;
```

## Idempotent Operations

All insert operations support idempotency:

### Event Logging with Custom ID

```python
# Generate event_id for idempotent retry
event_id = str(uuid.uuid4())

# First attempt
collector.log_event('skill_start', skill_name='test', event_id=event_id)

# Retry with same event_id (no duplicate created)
collector.log_event('skill_start', skill_name='test', event_id=event_id)
```

Uses `ON CONFLICT (event_id) DO NOTHING` for deduplication.

### Metric Upserts

```python
# Upsert metrics (idempotent)
collector.upsert_repo_metrics(
    repo_name='skill-starter',
    metrics={
        'total_sessions': 42,
        'total_events': 1337,
        'success_rate': 98.5
    }
)
```

Uses `ON CONFLICT (repo_name, date) DO UPDATE` for upserts.

## Security & Privacy

### Row Level Security (RLS)

Policies defined in `002_policies.sql`:

- `telemetry_writer`: INSERT on events, INSERT/UPDATE on metrics
- `telemetry_reader`: SELECT on all tables
- `telemetry_admin`: Full access

### Retention Policy

Configure automatic cleanup:

```sql
-- Delete events older than 90 days (run as admin)
SELECT cleanup_old_events(90);
```

Schedule with cron or pg_cron:

```sql
-- Example: Daily cleanup at midnight
SELECT cron.schedule('cleanup-telemetry', '0 0 * * *', 
                     'SELECT cleanup_old_events(90)');
```

### Data Minimization

- No PII collected by default
- Metadata field for optional context (sanitize before inserting)
- Repository paths stored as-is (consider hashing sensitive paths)

## Development & Testing

### Local Testing

```bash
# Start PostgreSQL with Docker
docker run --name telemetry-db -e POSTGRES_PASSWORD=testpass \
  -p 5432:5432 -d postgres:15

# Initialize schema
psql -h localhost -U postgres -d postgres -c "CREATE DATABASE skill_telemetry;"
psql -h localhost -U postgres -d skill_telemetry -f telemetry/sql/001_init.sql
psql -h localhost -U postgres -d skill_telemetry -f telemetry/sql/002_policies.sql

# Set environment
export TELEMETRY_ENABLED=true
export TELEMETRY_DB_HOST=localhost
export TELEMETRY_DB_PASSWORD=testpass
```

### Testing Collector

```python
from telemetry.python.collector import TelemetryCollector

collector = TelemetryCollector()
print(f"Enabled: {collector.enabled}")

if collector.enabled:
    # Test event logging
    result = collector.log_event('skill_start', skill_name='test-skill')
    print(f"Log result: {result}")
    
    # Test dashboard query
    data = collector.get_dashboard_data(days=7)
    print(f"Dashboard data: {data}")
```

## Dependencies

Python requirements:

```bash
pip install psycopg2-binary  # or psycopg2 for production
```

If `psycopg2` is not installed, collector automatically disables itself with a warning.

## Best Practices

1. **Always check `collector.enabled`** before logging
2. **Use event_id** for critical events requiring retry safety
3. **Refresh metrics periodically** (daily or after bulk operations)
4. **Monitor database size** and configure retention appropriately
5. **Sanitize metadata** before logging to avoid leaking sensitive data
6. **Use connection pooling** in high-throughput environments

## License

See repository LICENSE file.
