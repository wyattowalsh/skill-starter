-- Telemetry Database Initialization Schema
-- Core events table and aggregated metrics for dashboard queries

-- Extension for UUID generation
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Core events table: granular skill execution tracking
CREATE TABLE IF NOT EXISTS skill_events (
    event_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id TEXT NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    event_type TEXT NOT NULL, -- 'skill_start', 'skill_complete', 'skill_error', 'tool_call', 'agent_spawn'
    skill_name TEXT,
    agent_type TEXT,
    tool_name TEXT,
    duration_ms INTEGER,
    success BOOLEAN,
    error_message TEXT,
    metadata JSONB DEFAULT '{}',
    
    -- Repository context
    repo_path TEXT,
    repo_name TEXT,
    git_branch TEXT,
    git_commit_sha TEXT,
    
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes for efficient querying
CREATE INDEX IF NOT EXISTS idx_skill_events_session ON skill_events(session_id);
CREATE INDEX IF NOT EXISTS idx_skill_events_timestamp ON skill_events(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_skill_events_type ON skill_events(event_type);
CREATE INDEX IF NOT EXISTS idx_skill_events_skill ON skill_events(skill_name) WHERE skill_name IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_skill_events_repo ON skill_events(repo_name) WHERE repo_name IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_skill_events_created ON skill_events(created_at DESC);

-- Aggregated repository metrics: dashboard-ready summary view
CREATE TABLE IF NOT EXISTS repo_metrics (
    repo_name TEXT NOT NULL,
    date DATE NOT NULL,
    
    -- Aggregated counts
    total_sessions INTEGER DEFAULT 0,
    total_events INTEGER DEFAULT 0,
    total_tool_calls INTEGER DEFAULT 0,
    total_skill_executions INTEGER DEFAULT 0,
    total_errors INTEGER DEFAULT 0,
    
    -- Success metrics
    success_rate NUMERIC(5,2), -- percentage
    avg_duration_ms INTEGER,
    
    -- Top skills used (stored as JSONB for flexibility)
    top_skills JSONB DEFAULT '[]',
    
    -- Timestamps
    last_updated TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    PRIMARY KEY (repo_name, date)
);

-- Index for time-series queries
CREATE INDEX IF NOT EXISTS idx_repo_metrics_date ON repo_metrics(date DESC);
CREATE INDEX IF NOT EXISTS idx_repo_metrics_updated ON repo_metrics(last_updated DESC);

-- Materialized view for real-time dashboard queries
CREATE MATERIALIZED VIEW IF NOT EXISTS dashboard_summary AS
SELECT 
    DATE(timestamp) as date,
    COUNT(DISTINCT session_id) as active_sessions,
    COUNT(*) as total_events,
    COUNT(*) FILTER (WHERE event_type = 'tool_call') as tool_calls,
    COUNT(*) FILTER (WHERE event_type = 'skill_complete') as completed_skills,
    COUNT(*) FILTER (WHERE event_type = 'skill_error') as failed_skills,
    ROUND(AVG(duration_ms) FILTER (WHERE duration_ms IS NOT NULL))::INTEGER as avg_duration_ms,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE success = true) / 
        NULLIF(COUNT(*) FILTER (WHERE success IS NOT NULL), 0), 
        2
    ) as success_rate,
    jsonb_agg(DISTINCT skill_name) FILTER (WHERE skill_name IS NOT NULL) as skills_used
FROM skill_events
GROUP BY DATE(timestamp)
ORDER BY date DESC;

-- Index on materialized view
CREATE UNIQUE INDEX IF NOT EXISTS idx_dashboard_summary_date ON dashboard_summary(date);

-- Function to refresh aggregated metrics
CREATE OR REPLACE FUNCTION refresh_repo_metrics(target_date DATE DEFAULT CURRENT_DATE)
RETURNS void AS $$
BEGIN
    INSERT INTO repo_metrics (
        repo_name, 
        date, 
        total_sessions, 
        total_events, 
        total_tool_calls,
        total_skill_executions,
        total_errors,
        success_rate,
        avg_duration_ms,
        top_skills,
        last_updated
    )
    SELECT 
        COALESCE(repo_name, 'unknown') as repo_name,
        DATE(timestamp) as date,
        COUNT(DISTINCT session_id) as total_sessions,
        COUNT(*) as total_events,
        COUNT(*) FILTER (WHERE event_type = 'tool_call') as total_tool_calls,
        COUNT(*) FILTER (WHERE event_type IN ('skill_start', 'skill_complete')) as total_skill_executions,
        COUNT(*) FILTER (WHERE event_type = 'skill_error' OR success = false) as total_errors,
        ROUND(
            100.0 * COUNT(*) FILTER (WHERE success = true) / 
            NULLIF(COUNT(*) FILTER (WHERE success IS NOT NULL), 0),
            2
        ) as success_rate,
        ROUND(AVG(duration_ms) FILTER (WHERE duration_ms IS NOT NULL))::INTEGER as avg_duration_ms,
        (
            SELECT jsonb_agg(jsonb_build_object('name', skill_name, 'count', cnt))
            FROM (
                SELECT skill_name, COUNT(*) as cnt
                FROM skill_events se2
                WHERE se2.repo_name = COALESCE(se.repo_name, 'unknown')
                  AND DATE(se2.timestamp) = target_date
                  AND skill_name IS NOT NULL
                GROUP BY skill_name
                ORDER BY cnt DESC
                LIMIT 10
            ) top
        ) as top_skills,
        NOW() as last_updated
    FROM skill_events se
    WHERE DATE(timestamp) = target_date
    GROUP BY COALESCE(repo_name, 'unknown'), DATE(timestamp)
    ON CONFLICT (repo_name, date) 
    DO UPDATE SET
        total_sessions = EXCLUDED.total_sessions,
        total_events = EXCLUDED.total_events,
        total_tool_calls = EXCLUDED.total_tool_calls,
        total_skill_executions = EXCLUDED.total_skill_executions,
        total_errors = EXCLUDED.total_errors,
        success_rate = EXCLUDED.success_rate,
        avg_duration_ms = EXCLUDED.avg_duration_ms,
        top_skills = EXCLUDED.top_skills,
        last_updated = NOW();
END;
$$ LANGUAGE plpgsql;
