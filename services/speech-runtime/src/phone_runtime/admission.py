from __future__ import annotations

import json
import sqlite3
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path

from phone_runtime.contracts import ListeningMode, SessionRecord, SpeechEvent, utc_now_iso

"""
WP-003 & WP-004: Explicit Speech Admission Policy & Session Subscription Manager.

Core operational invariant (INCIDENT-001 remediation):
  Silence by default. Explicit subscription. Bounded playback. Immediate human control.
"""

NOTIFICATION_EVENT_TYPES = frozenset(
    {
        "agent.approval_required",
        "system.alert",
        "agent.task_failed",
    }
)

MANUAL_EVENT_TYPES = frozenset(
    {
        "speech.test",
        "user.selected_text",
        "document.read",
    }
)


@dataclass(frozen=True)
class AdmissionDecision:
    admitted: bool
    reason: str
    truncated_for_auto_limit: bool = False


class SpeechAdmissionController:
    """Deterministic admission gate and session registry (silence-by-default)."""

    def __init__(
        self,
        *,
        per_session_rate_limit_per_minute: int = 12,
        agentops_db_path: Path | None = None,
    ) -> None:
        # Non-negotiable safe startup defaults (INCIDENT-001 WP-003/WP-004)
        self.listening_mode: ListeningMode = "manual"
        self.automatic_reading: bool = False
        self.focused_session_id: str | None = None
        self.subscribed_sessions: set[str] = set()
        self.muted_sessions: set[str] = set()
        self.muted_sources: set[str] = set()
        self.muted_agents: set[str] = set()
        self.events_suppressed: int = 0

        self._per_session_limit = max(1, per_session_rate_limit_per_minute)
        self._session_timestamps: dict[str, deque[float]] = {}
        self._sessions: dict[str, SessionRecord] = {}
        self._agentops_db_path = agentops_db_path

    def _lookup_agentops_session(self, session_id: str) -> bool:
        """Read-only advisory check against local AgentOps SQLite registry if configured."""
        db_path = self._agentops_db_path
        if db_path is None or not db_path.exists():
            return False
        try:
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=0.25)
            try:
                row = conn.execute(
                    "SELECT id FROM records WHERE kind='session' AND (id=? OR data LIKE ?) LIMIT 1",
                    (session_id, f"%{session_id}%"),
                ).fetchone()
                return row is not None
            finally:
                conn.close()
        except (sqlite3.Error, OSError):
            return False

    def _record_session(self, event: SpeechEvent) -> SessionRecord | None:
        sid = (event.session_id or "").strip()
        if not sid:
            return None
        existing = self._sessions.get(sid)
        if existing is None:
            linked = self._lookup_agentops_session(sid)
            rec = SessionRecord(
                session_id=sid,
                source_id=event.source_id,
                agent_id=event.agent_id,
                runtime_id=event.runtime_id,
                repository_id=event.repository_id,
                subscribed=sid in self.subscribed_sessions,
                focused=sid == self.focused_session_id,
                muted=sid in self.muted_sessions,
                last_seen_at=utc_now_iso(),
                events_seen=1,
                agentops_linked=linked,
            )
            self._sessions[sid] = rec
            return rec
        existing.last_seen_at = utc_now_iso()
        existing.events_seen += 1
        if event.agent_id and not existing.agent_id:
            existing.agent_id = event.agent_id
        if event.repository_id and not existing.repository_id:
            existing.repository_id = event.repository_id
        existing.subscribed = sid in self.subscribed_sessions
        existing.focused = sid == self.focused_session_id
        existing.muted = sid in self.muted_sessions
        return existing

    def _check_session_rate(self, session_id: str) -> bool:
        now = time.monotonic()
        dq = self._session_timestamps.setdefault(session_id, deque())
        while dq and (now - dq[0]) > 60.0:
            dq.popleft()
        if len(dq) >= self._per_session_limit:
            return False
        dq.append(now)
        return True

    def _suppress(self, rec: SessionRecord | None, reason: str) -> AdmissionDecision:
        self.events_suppressed += 1
        if rec is not None:
            rec.events_suppressed += 1
            rec.last_suppression_reason = reason
        return AdmissionDecision(admitted=False, reason=reason)

    def _admit(self, rec: SessionRecord | None, reason: str) -> AdmissionDecision:
        if rec is not None:
            rec.events_admitted += 1
        return AdmissionDecision(admitted=True, reason=reason)

    def evaluate(self, event: SpeechEvent, *, master_muted: bool) -> AdmissionDecision:
        """Evaluates every incoming SpeechEvent before queueing or synthesis."""
        rec = self._record_session(event)

        # 1. Classification guard: restricted content is always suppressed.
        if (event.classification or "").lower() == "restricted":
            return self._suppress(rec, "restricted_content")

        # 2. Master mute immediately suppresses automatic events (zero backlog accumulation).
        if master_muted:
            return self._suppress(rec, "master_muted")

        # 3. Non-human audiences are always suppressed from speech.
        if event.audience in {"agent_to_agent", "internal"}:
            return self._suppress(rec, f"audience_{event.audience}")

        # 4. Explicit manual requests bypass automatic-session filters (unless master muted/restricted).
        if event.playback_mode == "manual" or event.event_type in MANUAL_EVENT_TYPES:
            return self._admit(rec, "manual_request")

        # 5. Source / agent / session mute checks for automatic playback.
        if event.source_id in self.muted_sources:
            return self._suppress(rec, "source_muted")
        if event.agent_id and event.agent_id in self.muted_agents:
            return self._suppress(rec, "agent_muted")
        if event.session_id and event.session_id in self.muted_sessions:
            return self._suppress(rec, "session_muted")

        # 6. Global automatic playback gate & Manual mode gate (Silence by Default).
        if not self.automatic_reading or self.listening_mode == "manual":
            return self._suppress(rec, "manual_mode_active")

        # 7. Per-session rate limit guard against runaway loops.
        rate_key = event.session_id or f"source:{event.source_id}"
        if not self._check_session_rate(rate_key):
            return self._suppress(rec, "session_rate_limited")

        # 8. Mode-specific admission rules.
        if self.listening_mode == "focused":
            if event.session_id and event.session_id == self.focused_session_id:
                return self._admit(rec, f"focused_session:{event.session_id}")
            return self._suppress(rec, "unfocused_session")

        if self.listening_mode == "subscribed":
            if event.session_id and event.session_id in self.subscribed_sessions:
                return self._admit(rec, f"subscribed_session:{event.session_id}")
            return self._suppress(rec, "unsubscribed_session")

        if self.listening_mode == "notifications":
            if event.event_type in NOTIFICATION_EVENT_TYPES:
                if event.audience == "unknown" and event.event_type != "agent.approval_required":
                    return self._suppress(rec, "unknown_audience")
                return self._admit(rec, f"notification:{event.event_type}")
            return self._suppress(rec, "notifications_only_mode")

        if self.listening_mode == "broadcast":
            if event.audience != "human_operator":
                return self._suppress(rec, "unknown_audience_in_broadcast")
            return self._admit(rec, "broadcast_human_operator")

        return self._suppress(rec, "unhandled_mode")

    # ---- Operator session & mode controls ----

    def set_mode(
        self,
        mode: ListeningMode,
        *,
        automatic_reading: bool | None = None,
        focused_session_id: str | None = None,
    ) -> None:
        self.listening_mode = mode
        if mode == "manual":
            self.automatic_reading = False
        elif automatic_reading is not None:
            self.automatic_reading = automatic_reading
        else:
            self.automatic_reading = True
        if focused_session_id is not None:
            self.focused_session_id = focused_session_id or None
            if self.focused_session_id:
                self.subscribed_sessions.add(self.focused_session_id)
        self._sync_session_flags()

    def set_automatic_reading(self, enabled: bool) -> None:
        self.automatic_reading = enabled
        if not enabled:
            self.listening_mode = "manual"
        elif self.listening_mode == "manual":
            self.listening_mode = "subscribed"
        self._sync_session_flags()

    def subscribe_session(self, session_id: str) -> SessionRecord:
        self.subscribed_sessions.add(session_id)
        self.muted_sessions.discard(session_id)
        rec = self._ensure_session_record(session_id)
        self._sync_session_flags()
        return rec

    def unsubscribe_session(self, session_id: str) -> None:
        self.subscribed_sessions.discard(session_id)
        if self.focused_session_id == session_id:
            self.focused_session_id = None
        self._sync_session_flags()

    def focus_session(self, session_id: str) -> SessionRecord:
        self.focused_session_id = session_id
        self.subscribed_sessions.add(session_id)
        self.muted_sessions.discard(session_id)
        self.listening_mode = "focused"
        self.automatic_reading = True
        rec = self._ensure_session_record(session_id)
        self._sync_session_flags()
        return rec

    def mute_session(self, session_id: str, muted: bool = True) -> None:
        if muted:
            self.muted_sessions.add(session_id)
        else:
            self.muted_sessions.discard(session_id)
        self._sync_session_flags()

    def mute_source(self, source_id: str, muted: bool = True) -> None:
        if muted:
            self.muted_sources.add(source_id)
        else:
            self.muted_sources.discard(source_id)

    def mute_agent(self, agent_id: str, muted: bool = True) -> None:
        if muted:
            self.muted_agents.add(agent_id)
        else:
            self.muted_agents.discard(agent_id)

    def list_sessions(self) -> list[SessionRecord]:
        self._sync_session_flags()
        return sorted(self._sessions.values(), key=lambda r: r.last_seen_at, reverse=True)

    def discover_agentops_sessions(self) -> list[dict[str, str]]:
        """Reads active AgentOps sessions (strictly read-only) for operator discovery."""
        db_path = self._agentops_db_path
        if db_path is None or not db_path.exists():
            return []
        try:
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=0.25)
            try:
                rows = conn.execute(
                    "SELECT id, state, data FROM records WHERE kind='session' AND state='active' LIMIT 50"
                ).fetchall()
                out: list[dict[str, str]] = []
                for rid, st, raw in rows:
                    try:
                        parsed = json.loads(raw)
                    except json.JSONDecodeError:
                        parsed = {}
                    out.append(
                        {
                            "session_id": str(rid),
                            "state": str(st),
                            "title": str(parsed.get("title", "")),
                            "harness": str(parsed.get("harness", "")),
                        }
                    )
                return out
            finally:
                conn.close()
        except (sqlite3.Error, OSError):
            return []

    def _ensure_session_record(self, session_id: str) -> SessionRecord:
        existing = self._sessions.get(session_id)
        if existing is not None:
            return existing
        rec = SessionRecord(
            session_id=session_id,
            source_id="operator-subscribed",
            subscribed=session_id in self.subscribed_sessions,
            focused=session_id == self.focused_session_id,
            muted=session_id in self.muted_sessions,
            last_seen_at=utc_now_iso(),
            agentops_linked=self._lookup_agentops_session(session_id),
        )
        self._sessions[session_id] = rec
        return rec

    def _sync_session_flags(self) -> None:
        for sid, rec in self._sessions.items():
            rec.subscribed = sid in self.subscribed_sessions
            rec.focused = sid == self.focused_session_id
            rec.muted = sid in self.muted_sessions
