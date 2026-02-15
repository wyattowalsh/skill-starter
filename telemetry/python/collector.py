"""Supabase telemetry collector with opt-in and idempotent upsert semantics."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Mapping, Sequence
from uuid import uuid4

try:
    from supabase import Client, create_client
except ModuleNotFoundError:  # pragma: no cover - optional dependency
    Client = Any  # type: ignore[assignment]
    create_client = None


CORE_EVENT_NAMES = {
    "telemetry_opt_in_changed",
    "session_started",
    "skill_invoked",
    "tool_called",
    "skill_succeeded",
    "skill_failed",
}

ALLOWED_PAYLOAD_KEYS = {
    "agent_type",
    "tool_name",
    "duration_ms",
    "success",
    "error_code",
    "invocation_mode",
}


@dataclass(frozen=True)
class CollectorConfig:
    enabled: bool
    supabase_url: str
    service_role_key: str
    source: str
    events_table: str = "telemetry_events"

    @classmethod
    def from_env(cls) -> "CollectorConfig":
        return cls(
            enabled=os.getenv("TELEMETRY_ENABLED", "false").strip().lower() == "true",
            supabase_url=os.getenv("TELEMETRY_SUPABASE_URL", "").strip(),
            service_role_key=os.getenv("TELEMETRY_SUPABASE_SERVICE_ROLE_KEY", "").strip(),
            source=os.getenv("TELEMETRY_SOURCE", "skill-starter").strip() or "skill-starter",
        )


class TelemetryCollector:
    def __init__(self, config: CollectorConfig | None = None):
        self.config = config or CollectorConfig.from_env()
        self._client: Client | None = None

        if not self.config.enabled:
            return

        if create_client is None:
            raise RuntimeError("supabase package is required when telemetry is enabled")
        if not self.config.supabase_url or not self.config.service_role_key:
            raise RuntimeError(
                "TELEMETRY_SUPABASE_URL and TELEMETRY_SUPABASE_SERVICE_ROLE_KEY are required"
            )

        self._client = create_client(self.config.supabase_url, self.config.service_role_key)

    @property
    def enabled(self) -> bool:
        return self.config.enabled

    def upsert_event(
        self,
        *,
        event_name: str,
        session_id: str,
        repo_hash: str,
        payload: Mapping[str, Any] | None = None,
        event_id: str | None = None,
        occurred_at: datetime | None = None,
    ) -> str | None:
        if not self.config.enabled:
            return None
        if event_name not in CORE_EVENT_NAMES:
            raise ValueError(f"Unsupported event_name: {event_name}")
        if not session_id.strip():
            raise ValueError("session_id is required")
        if not repo_hash.strip():
            raise ValueError("repo_hash is required")

        record_id = event_id or str(uuid4())
        record_timestamp = (occurred_at or datetime.now(timezone.utc)).isoformat()
        record_payload = self._sanitize_payload(payload or {})

        self._require_client().table(self.config.events_table).upsert(
            {
                "event_id": record_id,
                "source": self.config.source,
                "session_id": session_id,
                "repo_hash": repo_hash,
                "event_name": event_name,
                "payload": record_payload,
                "occurred_at": record_timestamp,
            },
            on_conflict="event_id",
        ).execute()

        return record_id

    def upsert_events(self, events: Sequence[Mapping[str, Any]]) -> int:
        if not self.config.enabled:
            return 0

        rows: list[dict[str, Any]] = []
        for raw_event in events:
            event_name = str(raw_event["event_name"])
            session_id = str(raw_event["session_id"])
            repo_hash = str(raw_event["repo_hash"])
            payload = self._sanitize_payload(raw_event.get("payload", {}))
            event_id = str(raw_event.get("event_id") or uuid4())
            occurred_at = raw_event.get("occurred_at") or datetime.now(timezone.utc)

            if event_name not in CORE_EVENT_NAMES:
                raise ValueError(f"Unsupported event_name: {event_name}")

            rows.append(
                {
                    "event_id": event_id,
                    "source": self.config.source,
                    "session_id": session_id,
                    "repo_hash": repo_hash,
                    "event_name": event_name,
                    "payload": payload,
                    "occurred_at": occurred_at.isoformat(),
                }
            )

        if not rows:
            return 0

        self._require_client().table(self.config.events_table).upsert(
            rows,
            on_conflict="event_id",
        ).execute()
        return len(rows)

    def _require_client(self) -> Client:
        if self._client is None:
            raise RuntimeError("Telemetry client is unavailable because telemetry is disabled")
        return self._client

    @staticmethod
    def _sanitize_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
        return {key: payload[key] for key in payload if key in ALLOWED_PAYLOAD_KEYS}
