-- RLS and access controls for telemetry foundation tables.
ALTER TABLE public.telemetry_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.telemetry_events FORCE ROW LEVEL SECURITY;

REVOKE ALL ON public.telemetry_events FROM anon, authenticated;
REVOKE ALL ON public.telemetry_repo_metrics_daily FROM anon;

DROP POLICY IF EXISTS telemetry_events_insert_by_source ON public.telemetry_events;
CREATE POLICY telemetry_events_insert_by_source
ON public.telemetry_events
FOR INSERT
TO authenticated
WITH CHECK (
    COALESCE(auth.jwt() ->> 'telemetry_source', '') = source
);

DROP POLICY IF EXISTS telemetry_events_select_by_source ON public.telemetry_events;
CREATE POLICY telemetry_events_select_by_source
ON public.telemetry_events
FOR SELECT
TO authenticated
USING (
    COALESCE(auth.jwt() ->> 'telemetry_source', '') = source
);

GRANT SELECT ON public.telemetry_repo_metrics_daily TO authenticated;

CREATE OR REPLACE FUNCTION public.cleanup_telemetry_events(retention_days INTEGER DEFAULT 90)
RETURNS BIGINT
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    removed_count BIGINT;
BEGIN
    DELETE FROM public.telemetry_events
    WHERE occurred_at < timezone('utc', now()) - make_interval(days => retention_days);

    GET DIAGNOSTICS removed_count = ROW_COUNT;
    RETURN removed_count;
END;
$$;

REVOKE ALL ON FUNCTION public.cleanup_telemetry_events(INTEGER) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.cleanup_telemetry_events(INTEGER) TO service_role;
