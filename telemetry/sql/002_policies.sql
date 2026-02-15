-- Row Level Security Policies for Telemetry Data
-- Ensures data isolation and appropriate access controls

-- Enable RLS on skill_events table
ALTER TABLE skill_events ENABLE ROW LEVEL SECURITY;

-- Enable RLS on repo_metrics table
ALTER TABLE repo_metrics ENABLE ROW LEVEL SECURITY;

-- Create roles if they don't exist
DO $$ 
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'telemetry_writer') THEN
        CREATE ROLE telemetry_writer;
    END IF;
    
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'telemetry_reader') THEN
        CREATE ROLE telemetry_reader;
    END IF;
    
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'telemetry_admin') THEN
        CREATE ROLE telemetry_admin;
    END IF;
END $$;

-- Grant table permissions to roles
GRANT SELECT, INSERT ON skill_events TO telemetry_writer;
GRANT SELECT ON skill_events TO telemetry_reader;
GRANT ALL ON skill_events TO telemetry_admin;

GRANT SELECT, INSERT, UPDATE ON repo_metrics TO telemetry_writer;
GRANT SELECT ON repo_metrics TO telemetry_reader;
GRANT ALL ON repo_metrics TO telemetry_admin;

GRANT SELECT ON dashboard_summary TO telemetry_reader;
GRANT ALL ON dashboard_summary TO telemetry_admin;

-- Allow usage of sequences
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO telemetry_writer;

-- Policy: Writers can insert their own events
CREATE POLICY writer_insert_policy ON skill_events
    FOR INSERT
    TO telemetry_writer
    WITH CHECK (true);

-- Policy: Readers can view all events
CREATE POLICY reader_select_policy ON skill_events
    FOR SELECT
    TO telemetry_reader
    USING (true);

-- Policy: Admins have full access
CREATE POLICY admin_all_policy ON skill_events
    FOR ALL
    TO telemetry_admin
    USING (true)
    WITH CHECK (true);

-- Policy: Writers can upsert repo metrics
CREATE POLICY writer_repo_metrics_policy ON repo_metrics
    FOR ALL
    TO telemetry_writer
    USING (true)
    WITH CHECK (true);

-- Policy: Readers can view all metrics
CREATE POLICY reader_repo_metrics_policy ON repo_metrics
    FOR SELECT
    TO telemetry_reader
    USING (true);

-- Policy: Admins have full access to metrics
CREATE POLICY admin_repo_metrics_policy ON repo_metrics
    FOR ALL
    TO telemetry_admin
    USING (true)
    WITH CHECK (true);

-- Create a policy to allow anonymous inserts if needed (opt-in for development)
-- Uncomment for development environments only:
-- CREATE POLICY anon_insert_policy ON skill_events
--     FOR INSERT
--     TO PUBLIC
--     WITH CHECK (true);

-- Retention policy function: Delete events older than specified days
CREATE OR REPLACE FUNCTION cleanup_old_events(retention_days INTEGER DEFAULT 90)
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM skill_events 
    WHERE timestamp < NOW() - (retention_days || ' days')::INTERVAL;
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Grant execute permission on cleanup function
GRANT EXECUTE ON FUNCTION cleanup_old_events(INTEGER) TO telemetry_admin;

-- Comment documentation
COMMENT ON POLICY writer_insert_policy ON skill_events IS 
    'Allows telemetry_writer role to insert new events';

COMMENT ON POLICY reader_select_policy ON skill_events IS 
    'Allows telemetry_reader role to query all events';

COMMENT ON FUNCTION cleanup_old_events IS 
    'Removes telemetry events older than specified retention period (default 90 days)';
