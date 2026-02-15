# Telemetry Dashboard

## Overview
This document provides guidance on querying, visualizing, and governing telemetry data collected from skill-starter. Telemetry tracks skill invocation metadata for operational visibility without collecting sensitive user data.

## Data Model

### Tables
Primary table: `skill_events` (schema in `telemetry/sql/`, read-only reference)

**Key Fields**:
- `id`: Unique event identifier (UUID)
- `timestamp`: Event time (ISO 8601, UTC)
- `source`: Skill identifier (e.g., "skill-starter")
- `event_type`: Event category (e.g., "invocation", "error", "completion")
- `status`: Outcome (e.g., "success", "failure", "error")
- `metadata`: JSONB field for structured event details (agent version, execution time, etc.)

### Data Classification
**Collected**: Operational metadata, execution statistics, anonymous usage patterns  
**Never Collected**: User prompts, agent responses, file contents, PII, credentials

## Governance Policies

### Data Retention
- **Default**: 90 days from event timestamp
- **Rationale**: Balances operational visibility with storage costs and privacy
- **Purge Schedule**: Automated nightly job deletes events older than retention period

### Access Control
**Supabase Row-Level Security (RLS)**:
- **Read**: Authenticated users with `telemetry_reader` role
- **Write**: Service role only (CI/CD pipelines, instrumented scripts)
- **Admin**: Supabase project owners

**Access Request Process**:
1. Submit request via GitHub issue with role justification
2. Maintainer approval required within 7 days
3. Access granted via Supabase dashboard (Users → Add user to role)
4. Access logged in security audit trail

### Privacy Safeguards
- **No PII Collection**: Telemetry scripts explicitly filter out user-identifiable data
- **Aggregation by Default**: Dashboards show counts, rates, percentiles (not individual events)
- **Data Minimization**: Only essential fields collected; verbose logging disabled
- **Right to Deletion**: Users can request event deletion via GitHub issue (honored within 30 days)

### Compliance
- **GDPR**: No personal data processed; telemetry is operational metadata
- **CCPA**: Non-personal data exempt from consumer rights
- **SOC 2**: Access controls and audit logging align with Type I/II requirements

## Dashboard Queries

### Invocation Rate (Last 7 Days)
```sql
SELECT
  date_trunc('day', timestamp) AS day,
  COUNT(*) AS invocations
FROM skill_events
WHERE
  source = 'skill-starter'
  AND event_type = 'invocation'
  AND timestamp >= NOW() - INTERVAL '7 days'
GROUP BY day
ORDER BY day DESC;
```

**Visualization**: Time series line chart  
**Alert Threshold**: <10 invocations/day (possible collection failure)

### Success Rate (Last 30 Days)
```sql
SELECT
  COUNT(CASE WHEN status = 'success' THEN 1 END) AS successes,
  COUNT(CASE WHEN status IN ('failure', 'error') THEN 1 END) AS failures,
  ROUND(
    100.0 * COUNT(CASE WHEN status = 'success' THEN 1 END) / COUNT(*),
    2
  ) AS success_rate_pct
FROM skill_events
WHERE
  source = 'skill-starter'
  AND timestamp >= NOW() - INTERVAL '30 days';
```

**Visualization**: Single-stat card with trend sparkline  
**Alert Threshold**: <90% success rate

### Error Distribution (Last 24 Hours)
```sql
SELECT
  metadata->>'error_type' AS error_type,
  COUNT(*) AS occurrences
FROM skill_events
WHERE
  source = 'skill-starter'
  AND status = 'error'
  AND timestamp >= NOW() - INTERVAL '1 day'
GROUP BY error_type
ORDER BY occurrences DESC
LIMIT 10;
```

**Visualization**: Horizontal bar chart  
**Use Case**: Identify top error patterns for debugging

### Execution Time Percentiles (Last 7 Days)
```sql
SELECT
  PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY (metadata->>'execution_ms')::int) AS p50_ms,
  PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY (metadata->>'execution_ms')::int) AS p95_ms,
  PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY (metadata->>'execution_ms')::int) AS p99_ms
FROM skill_events
WHERE
  source = 'skill-starter'
  AND metadata ? 'execution_ms'
  AND timestamp >= NOW() - INTERVAL '7 days';
```

**Visualization**: Multi-stat card (P50/P95/P99)  
**Alert Threshold**: P95 >5000ms (5 seconds)

### Daily Active Users (Proxy: Unique Sessions)
```sql
SELECT
  date_trunc('day', timestamp) AS day,
  COUNT(DISTINCT metadata->>'session_id') AS unique_sessions
FROM skill_events
WHERE
  source = 'skill-starter'
  AND metadata ? 'session_id'
  AND timestamp >= NOW() - INTERVAL '30 days'
GROUP BY day
ORDER BY day DESC;
```

**Visualization**: Time series area chart  
**Note**: Session IDs are ephemeral UUIDs, not linked to user identity

### Top Invocation Sources (Last 7 Days)
```sql
SELECT
  metadata->>'agent_version' AS agent_version,
  COUNT(*) AS invocations
FROM skill_events
WHERE
  source = 'skill-starter'
  AND metadata ? 'agent_version'
  AND timestamp >= NOW() - INTERVAL '7 days'
GROUP BY agent_version
ORDER BY invocations DESC
LIMIT 5;
```

**Visualization**: Pie chart  
**Use Case**: Understand agent version distribution for compatibility planning

## Alerting Rules

### Critical Alerts (PagerDuty/Slack)
| Condition | Threshold | Response Time |
|-----------|-----------|---------------|
| Error rate >20% | 15-minute window | Immediate |
| Zero events >4 hours | During business hours | 1 hour |
| P95 latency >10 seconds | 1-hour window | 1 hour |

### Warning Alerts (Email)
| Condition | Threshold | Response Time |
|-----------|-----------|---------------|
| Success rate <95% | 24-hour window | Next business day |
| Event volume drop >50% | Week-over-week | 24 hours |
| Unusual error type | New error pattern | 24 hours |

## Dashboard Setup

### Supabase Dashboard
1. Navigate to Supabase project → Reports → Custom Reports
2. Create new report, select `skill_events` table
3. Paste SQL query from sections above
4. Configure visualization type (chart, table, single-stat)
5. Set refresh interval (recommended: 5 minutes for real-time, 1 hour for historical)

### Third-Party Tools (Grafana, Metabase, etc.)
1. Connect via Supabase PostgreSQL connection string:
   ```
   postgresql://postgres:[PASSWORD]@db.[PROJECT_REF].supabase.co:5432/postgres
   ```
2. Use queries above as panel data sources
3. Apply RLS by connecting with `telemetry_reader` role credentials

### Export for Analysis
```bash
# Export last 7 days to CSV (requires psql and connection permissions)
psql "$TELEMETRY_SUPABASE_URL" -c "\COPY (
  SELECT * FROM skill_events
  WHERE timestamp >= NOW() - INTERVAL '7 days'
) TO 'events_export.csv' CSV HEADER"
```

## Monitoring Best Practices

### Regular Reviews
- **Daily**: Check error rate and recent error types
- **Weekly**: Review invocation trends and performance percentiles
- **Monthly**: Analyze month-over-month growth and agent version distribution

### Capacity Planning
Use historical data to forecast:
- Storage growth rate (bytes/day)
- Supabase read/write QPS requirements
- Alert fatigue thresholds

### Anomaly Detection
Watch for:
- Sudden traffic spikes (possible bot activity)
- Error rate increases after skill updates
- Latency regressions in new versions

## Privacy Requests

### Data Access Request
User requests their telemetry data:
1. Provide session ID or timestamp range
2. Query `skill_events` with filters (requires admin access)
3. Redact any unintentionally logged sensitive fields (if found)
4. Provide CSV export within 30 days

### Data Deletion Request
User requests telemetry deletion:
1. Identify events by session ID or timestamp range
2. Execute deletion (requires service role):
   ```sql
   DELETE FROM skill_events
   WHERE metadata->>'session_id' = '<user_session_id>';
   ```
3. Confirm deletion and log in security audit trail
4. Complete within 30 days of request

## Troubleshooting

### No Data Appearing
1. Verify `TELEMETRY_ENABLED=true` in environment
2. Check Supabase connection credentials
3. Confirm RLS policies allow writes from service role
4. Review Python telemetry script logs for errors

### Query Performance Issues
1. Ensure indexes exist on `timestamp`, `source`, `status`
2. Use partitioning for large datasets (>10M rows)
3. Limit queries to specific time ranges (avoid full table scans)
4. Use materialized views for frequently accessed aggregations

### Inconsistent Counts
1. Check for clock skew in event timestamps
2. Verify no duplicate event IDs (idempotency issue)
3. Confirm RLS policies aren't filtering data unexpectedly
4. Review for timezone mismatches (should be UTC everywhere)

## Future Enhancements

Potential improvements (not currently implemented):
- **Real-time streaming**: WebSocket API for live dashboard updates
- **Machine learning**: Anomaly detection models for unusual patterns
- **Federated telemetry**: Aggregate metrics across multiple skill repositories
- **Compliance automation**: Automated GDPR/CCPA request processing

## References

- **Schema Definition**: `telemetry/sql/` (read-only reference)
- **Collection Scripts**: `telemetry/python/` (read-only reference)
- **Security Policies**: [SECURITY.md](SECURITY.md) for key rotation and incident response
- **Operations Guide**: [OPERATIONS.md](OPERATIONS.md) for configuration and deployment
