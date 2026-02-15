#!/usr/bin/env python3
"""
Telemetry Collector - Idempotent event tracking for skill execution

This module provides idempotent insert/upsert operations for telemetry data.
Respects opt-in behavior via TELEMETRY_ENABLED environment variable.
"""

import os
import json
import uuid
from datetime import datetime
from typing import Optional, Dict, Any
from contextlib import contextmanager

try:
    import psycopg2
    from psycopg2.extras import Json, DictCursor
    from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
except ImportError:
    psycopg2 = None
    print("Warning: psycopg2 not installed. Telemetry will be disabled.")


class TelemetryCollector:
    """
    Idempotent telemetry collector with opt-in behavior.
    
    Usage:
        collector = TelemetryCollector()
        if collector.enabled:
            collector.log_event('skill_start', skill_name='code-reviewer')
            collector.log_event('skill_complete', skill_name='code-reviewer', 
                               duration_ms=1234, success=True)
    """
    
    def __init__(self):
        """Initialize collector with environment configuration."""
        self.enabled = os.getenv('TELEMETRY_ENABLED', 'false').lower() == 'true'
        self.session_id = os.getenv('TELEMETRY_SESSION_ID', str(uuid.uuid4()))
        self.repo_path = os.getenv('TELEMETRY_REPO_PATH', '')
        
        self._db_config = {
            'host': os.getenv('TELEMETRY_DB_HOST', 'localhost'),
            'port': int(os.getenv('TELEMETRY_DB_PORT', '5432')),
            'database': os.getenv('TELEMETRY_DB_NAME', 'skill_telemetry'),
            'user': os.getenv('TELEMETRY_DB_USER', 'telemetry_user'),
            'password': os.getenv('TELEMETRY_DB_PASSWORD', ''),
        }
        
        # Extract repo context
        self.repo_name = self._extract_repo_name()
        self.git_branch = self._get_git_branch()
        self.git_commit = self._get_git_commit()
    
    def _extract_repo_name(self) -> Optional[str]:
        """Extract repository name from path."""
        if not self.repo_path:
            return None
        return os.path.basename(os.path.normpath(self.repo_path))
    
    def _get_git_branch(self) -> Optional[str]:
        """Get current git branch if in a repo."""
        if not self.repo_path or not os.path.exists(self.repo_path):
            return None
        try:
            import subprocess
            result = subprocess.run(
                ['git', 'rev-parse', '--abbrev-ref', 'HEAD'],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=2
            )
            return result.stdout.strip() if result.returncode == 0 else None
        except Exception:
            return None
    
    def _get_git_commit(self) -> Optional[str]:
        """Get current git commit SHA if in a repo."""
        if not self.repo_path or not os.path.exists(self.repo_path):
            return None
        try:
            import subprocess
            result = subprocess.run(
                ['git', 'rev-parse', 'HEAD'],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=2
            )
            return result.stdout.strip() if result.returncode == 0 else None
        except Exception:
            return None
    
    @contextmanager
    def _get_connection(self):
        """Context manager for database connections."""
        if not self.enabled or psycopg2 is None:
            yield None
            return
        
        conn = None
        try:
            conn = psycopg2.connect(**self._db_config)
            yield conn
            conn.commit()
        except Exception as e:
            if conn:
                conn.rollback()
            print(f"Telemetry database error: {e}")
            yield None
        finally:
            if conn:
                conn.close()
    
    def log_event(
        self,
        event_type: str,
        skill_name: Optional[str] = None,
        agent_type: Optional[str] = None,
        tool_name: Optional[str] = None,
        duration_ms: Optional[int] = None,
        success: Optional[bool] = None,
        error_message: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        event_id: Optional[str] = None
    ) -> bool:
        """
        Log an event with idempotent insert.
        
        Args:
            event_type: Type of event ('skill_start', 'skill_complete', 'skill_error', 
                       'tool_call', 'agent_spawn')
            skill_name: Name of the skill being executed
            agent_type: Type of agent spawned
            tool_name: Name of tool called
            duration_ms: Duration in milliseconds
            success: Whether operation succeeded
            error_message: Error message if failed
            metadata: Additional metadata as dict
            event_id: Optional UUID for idempotent inserts (auto-generated if None)
        
        Returns:
            True if logged successfully, False otherwise
        """
        if not self.enabled:
            return False
        
        # Generate event_id if not provided (for idempotency)
        if event_id is None:
            event_id = str(uuid.uuid4())
        
        with self._get_connection() as conn:
            if conn is None:
                return False
            
            try:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO skill_events (
                            event_id, session_id, timestamp, event_type,
                            skill_name, agent_type, tool_name,
                            duration_ms, success, error_message, metadata,
                            repo_path, repo_name, git_branch, git_commit_sha
                        ) VALUES (
                            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                        )
                        ON CONFLICT (event_id) DO NOTHING
                    """, (
                        event_id,
                        self.session_id,
                        datetime.utcnow(),
                        event_type,
                        skill_name,
                        agent_type,
                        tool_name,
                        duration_ms,
                        success,
                        error_message,
                        Json(metadata or {}),
                        self.repo_path,
                        self.repo_name,
                        self.git_branch,
                        self.git_commit
                    ))
                return True
            except Exception as e:
                print(f"Failed to log event: {e}")
                return False
    
    def upsert_repo_metrics(
        self,
        repo_name: str,
        date: Optional[datetime] = None,
        metrics: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Upsert aggregated repository metrics (idempotent).
        
        Args:
            repo_name: Repository name
            date: Date for metrics (defaults to today)
            metrics: Dictionary of metric values
        
        Returns:
            True if upserted successfully, False otherwise
        """
        if not self.enabled:
            return False
        
        if date is None:
            date = datetime.utcnow().date()
        
        if metrics is None:
            metrics = {}
        
        with self._get_connection() as conn:
            if conn is None:
                return False
            
            try:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO repo_metrics (
                            repo_name, date,
                            total_sessions, total_events, total_tool_calls,
                            total_skill_executions, total_errors,
                            success_rate, avg_duration_ms, top_skills
                        ) VALUES (
                            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                        )
                        ON CONFLICT (repo_name, date) DO UPDATE SET
                            total_sessions = EXCLUDED.total_sessions,
                            total_events = EXCLUDED.total_events,
                            total_tool_calls = EXCLUDED.total_tool_calls,
                            total_skill_executions = EXCLUDED.total_skill_executions,
                            total_errors = EXCLUDED.total_errors,
                            success_rate = EXCLUDED.success_rate,
                            avg_duration_ms = EXCLUDED.avg_duration_ms,
                            top_skills = EXCLUDED.top_skills,
                            last_updated = NOW()
                    """, (
                        repo_name,
                        date,
                        metrics.get('total_sessions', 0),
                        metrics.get('total_events', 0),
                        metrics.get('total_tool_calls', 0),
                        metrics.get('total_skill_executions', 0),
                        metrics.get('total_errors', 0),
                        metrics.get('success_rate'),
                        metrics.get('avg_duration_ms'),
                        Json(metrics.get('top_skills', []))
                    ))
                return True
            except Exception as e:
                print(f"Failed to upsert metrics: {e}")
                return False
    
    def refresh_metrics(self, date: Optional[datetime] = None) -> bool:
        """
        Trigger refresh of aggregated metrics using database function.
        
        Args:
            date: Date to refresh metrics for (defaults to today)
        
        Returns:
            True if refresh succeeded, False otherwise
        """
        if not self.enabled:
            return False
        
        if date is None:
            date = datetime.utcnow().date()
        
        with self._get_connection() as conn:
            if conn is None:
                return False
            
            try:
                with conn.cursor() as cur:
                    cur.execute("SELECT refresh_repo_metrics(%s)", (date,))
                return True
            except Exception as e:
                print(f"Failed to refresh metrics: {e}")
                return False
    
    def get_dashboard_data(self, days: int = 7) -> Optional[list]:
        """
        Fetch dashboard summary data for the last N days.
        
        Args:
            days: Number of days to fetch
        
        Returns:
            List of dashboard records or None if failed
        """
        if not self.enabled:
            return None
        
        with self._get_connection() as conn:
            if conn is None:
                return None
            
            try:
                with conn.cursor(cursor_factory=DictCursor) as cur:
                    cur.execute("""
                        SELECT * FROM dashboard_summary
                        WHERE date >= CURRENT_DATE - %s::INTEGER
                        ORDER BY date DESC
                    """, (days,))
                    return [dict(row) for row in cur.fetchall()]
            except Exception as e:
                print(f"Failed to fetch dashboard data: {e}")
                return None


# Singleton instance for convenience
_collector = None


def get_collector() -> TelemetryCollector:
    """Get or create the global telemetry collector instance."""
    global _collector
    if _collector is None:
        _collector = TelemetryCollector()
    return _collector
