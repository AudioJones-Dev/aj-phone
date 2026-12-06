from __future__ import annotations

import asyncio
import ctypes
import ctypes.wintypes as wt
import gc
import os
import threading
import uuid
from pathlib import Path
from typing import Any

from phone_runtime import __version__
from phone_runtime.admission import SpeechAdmissionController
from phone_runtime.audio import AudioPlayer
from phone_runtime.config import RuntimeConfig
from phone_runtime.contracts import (
    AdapterCapabilities,
    AdapterRecord,
    DiagnosticsSnapshot,
    ListeningMode,
    PlaybackSettingsPatch,
    QueueItemSummary,
    SessionRecord,
    SpeakResponse,
    SpeechEvent,
    StatusSnapshot,
    VoiceProfile,
)
from phone_runtime.devices import (
    LOCAL_DESKTOP_DEVICE_ID,
    CrossDeviceRouter,
    DeviceRegistry,
    build_minimal_push_payload,
)
from phone_runtime.engine import SpeechEngine, SynthesisOutput
from phone_runtime.filter import filter_speech_text
from phone_runtime.hex_coordinator import HexCooperativeCoordinator
from phone_runtime.models import ModelManager
from phone_runtime.policy import PolicyEngine, TokenPolicy
from phone_runtime.queue import PrioritySpeechQueue, QueuedSpeechItem
from phone_runtime.state_machine import MachineEvent, PlaybackMachineState, step


def _process_metrics() -> tuple[float | None, float | None, int | None, int]:
    thread_count = threading.active_count()
    if os.name != "nt":
        return None, None, None, thread_count
    try:
        k32 = ctypes.windll.kernel32
        psapi = ctypes.windll.psapi
        k32.GetCurrentProcess.restype = wt.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.c_void_p, wt.DWORD]
        k32.GetProcessHandleCount.argtypes = [wt.HANDLE, ctypes.POINTER(wt.DWORD)]

        class _PMC(ctypes.Structure):
            _fields_ = [
                ("cb", wt.DWORD),
                ("PageFaultCount", wt.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        proc = k32.GetCurrentProcess()
        p = _PMC()
        p.cb = ctypes.sizeof(_PMC)
        psapi.GetProcessMemoryInfo(proc, ctypes.byref(p), p.cb)
        hcount = wt.DWORD(0)
        k32.GetProcessHandleCount(proc, ctypes.byref(hcount))
        rss_mb = round(p.WorkingSetSize / (1024.0 * 1024.0), 2)
        priv_mb = round(p.PagefileUsage / (1024.0 * 1024.0), 2)
        return rss_mb, priv_mb, int(hcount.value), thread_count
    except Exception:
        return None, None, None, thread_count


def _default_agentops_db() -> Path | None:
    candidate = Path.home() / "AgentOps" / "data" / "registry.sqlite"
    return candidate if candidate.exists() else None


DEFAULT_VOICE_PROFILES: dict[str, VoiceProfile] = {
    "default": VoiceProfile(id="default", display_name="PHŌNĒ Default (Heart)", voice="af_heart", speed=1.0),
    "engineering": VoiceProfile(
        id="engineering", display_name="Codex / Engineering (Echo)", voice="am_echo", speed=1.05
    ),
    "claude": VoiceProfile(id="claude", display_name="Claude (Bella)", voice="af_bella", speed=1.0),
    "atlas": VoiceProfile(id="atlas", display_name="ATLAS (Lewis)", voice="bm_lewis", speed=1.0),
    "antigravity": VoiceProfile(
        id="antigravity", display_name="Antigravity (Nova)", voice="af_nova", speed=1.02
    ),
    "alerts": VoiceProfile(
        id="alerts",
        display_name="Approvals & Alerts (Kore)",
        voice="af_kore",
        speed=1.0,
        announce_source=True,
    ),
}


DEFAULT_ADAPTERS: list[AdapterRecord] = [
    AdapterRecord(
        id="local-api",
        name="Local REST & WebSocket Gateway",
        kind="api",
        status="connected",
        automatic_reading=True,
        capabilities=AdapterCapabilities(
            manual_capture=True,
            automatic_capture=True,
            streaming=True,
            completion_detection=True,
            approval_notifications=True,
        ),
    ),
    AdapterRecord(
        id="ajphone-cli",
        name="ajphone CLI",
        kind="cli",
        status="available",
        automatic_reading=False,
        capabilities=AdapterCapabilities(
            manual_capture=True,
            automatic_capture=False,
            streaming=False,
            completion_detection=True,
            approval_notifications=True,
        ),
    ),
    AdapterRecord(
        id="windows-selection",
        name="Windows Selected Text (Phase 3)",
        kind="desktop",
        status="planned",
        automatic_reading=False,
        capabilities=AdapterCapabilities(
            manual_capture=True,
            automatic_capture=False,
            streaming=False,
            completion_detection=False,
            approval_notifications=False,
        ),
    ),
    AdapterRecord(
        id="chatgpt-web",
        name="ChatGPT Web Extension (Phase 4)",
        kind="browser",
        status="planned",
        automatic_reading=False,
        capabilities=AdapterCapabilities(
            manual_capture=True,
            automatic_capture=True,
            streaming=False,
            completion_detection=True,
            approval_notifications=False,
        ),
    ),
    AdapterRecord(
        id="codex",
        name="Codex App Server (Phase 6)",
        kind="agent",
        status="planned",
        automatic_reading=False,
        capabilities=AdapterCapabilities(
            manual_capture=False,
            automatic_capture=True,
            streaming=True,
            completion_detection=True,
            approval_notifications=True,
        ),
    ),
    AdapterRecord(
        id="hex",
        name="Hex Dictation Coordinator (Phase 7)",
        kind="coordination",
        status="planned",
        automatic_reading=False,
        capabilities=AdapterCapabilities(
            manual_capture=False,
            automatic_capture=False,
            streaming=False,
            completion_detection=False,
            approval_notifications=False,
        ),
    ),
]


class SpeechCoordinator:
    """Authoritative orchestrator owning queue, pure state machine, engine, audio, and WS events."""

    def __init__(
        self,
        config: RuntimeConfig,
        engine: SpeechEngine,
        audio: AudioPlayer,
        model_manager: ModelManager,
        policy: PolicyEngine,
        hex_coordinator: HexCooperativeCoordinator | None = None,
    ) -> None:
        self.config = config
        self.engine = engine
        self.audio = audio
        self.model_manager = model_manager
        self.policy = policy
        self.hex_coordinator = hex_coordinator or HexCooperativeCoordinator(mode="cooperative")
        self.devices = DeviceRegistry(policy)
        self.router = CrossDeviceRouter(self.devices)
        self.admission = SpeechAdmissionController(
            per_session_rate_limit_per_minute=config.per_session_rate_limit_per_minute,
            agentops_db_path=_default_agentops_db(),
        )
        self.queue = PrioritySpeechQueue(
            max_size=config.max_queue_size,
            dedup_window_seconds=config.dedup_window_seconds,
            max_text_bytes=config.max_queued_text_bytes,
            max_estimated_duration_seconds=config.max_queued_duration_seconds,
        )
        self.voice_profiles: dict[str, VoiceProfile] = dict(DEFAULT_VOICE_PROFILES)
        self.active_voice_profile: str = "default"
        self.volume: float = 0.9
        self.speed: float = 1.0
        # Silence by default (INCIDENT-001 WP-003/WP-004)
        self.automatic_reading: bool = False

        self._state = PlaybackMachineState()
        self._active_item: QueuedSpeechItem | None = None
        self._state_lock = threading.Lock()
        self._wake = threading.Event()
        self._shutdown = threading.Event()
        self._worker: threading.Thread | None = None
        self._hex_thread: threading.Thread | None = None

        self._last_synth_ms: float | None = None
        self._last_cancel_ms: float | None = None
        self._events_spoken: int = 0
        self._events_failed: int = 0

        self._ws_subscribers: set[asyncio.Queue[dict[str, Any]]] = set()
        self._loop: asyncio.AbstractEventLoop | None = None

    def start(self, loop: asyncio.AbstractEventLoop | None = None) -> None:
        self._loop = loop
        self.engine.initialize()
        self._shutdown.clear()
        self._worker = threading.Thread(target=self._run_worker, name="phone-playback", daemon=True)
        self._worker.start()
        self._hex_thread = threading.Thread(
            target=self._run_hex_observer, name="phone-hex-observer", daemon=True
        )
        self._hex_thread.start()

    def stop_service(self) -> None:
        self._shutdown.set()
        self.audio.stop()
        self._wake.set()
        if self._worker is not None:
            self._worker.join(timeout=2.0)
            self._worker = None
        if self._hex_thread is not None:
            self._hex_thread.join(timeout=1.0)
            self._hex_thread = None
        self.engine.shutdown()

    def _run_hex_observer(self) -> None:
        """Observes Hex recording state ONLY while PHŌNĒ is speaking or paused by Hex."""
        while not self._shutdown.is_set():
            with self._state_lock:
                phase = self._state.phase
            if phase not in {"speaking", "synthesizing", "paused_by_hex"}:
                self._shutdown.wait(timeout=0.35)
                continue
            transition = self.hex_coordinator.poll_transition(phase)
            if transition is not None:
                with self._state_lock:
                    self._state, effects = step(self._state, MachineEvent(transition))
                for eff in effects:
                    if eff.kind == "pause_audio":
                        self.audio.pause()
                    elif eff.kind == "resume_audio":
                        self.audio.resume()
                self._broadcast("status.changed", {"hex_transition": transition})
            self._shutdown.wait(timeout=0.15)

    def subscribe_events(self) -> asyncio.Queue[dict[str, Any]]:
        q: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=64)
        self._ws_subscribers.add(q)
        return q

    def unsubscribe_events(self, q: asyncio.Queue[dict[str, Any]]) -> None:
        self._ws_subscribers.discard(q)

    def _broadcast(self, event_name: str, payload: dict[str, Any] | None = None) -> None:
        if not self._ws_subscribers or self._loop is None or self._loop.is_closed():
            return
        msg = {"type": event_name, "status": self.get_status().model_dump(), "data": payload or {}}

        def _push() -> None:
            for q in list(self._ws_subscribers):
                if q.full():
                    try:
                        q.get_nowait()
                    except asyncio.QueueEmpty:
                        pass
                try:
                    q.put_nowait(msg)
                except asyncio.QueueFull:
                    pass

        self._loop.call_soon_threadsafe(_push)

    def _resolve_profile(self, event: SpeechEvent) -> VoiceProfile:
        if event.voice_profile_id and event.voice_profile_id in self.voice_profiles:
            return self.voice_profiles[event.voice_profile_id]
        if event.event_type == "agent.approval_required":
            return self.voice_profiles["alerts"]
        if event.source_id in self.voice_profiles:
            return self.voice_profiles[event.source_id]
        return self.voice_profiles.get(self.active_voice_profile, self.voice_profiles["default"])

    def submit_event(self, token_policy: TokenPolicy, event: SpeechEvent) -> SpeakResponse:
        request_id = f"req_{uuid.uuid4().hex[:12]}"
        self.policy.authorize_event(token_policy, event)

        with self._state_lock:
            master_muted = self._state.muted
            decision_adm = self.admission.evaluate(event, master_muted=master_muted)
            self.automatic_reading = self.admission.automatic_reading

        if not decision_adm.admitted:
            self._broadcast(
                "admission.suppressed", {"event_id": event.event_id, "reason": decision_adm.reason}
            )
            return SpeakResponse(
                request_id=request_id,
                event_id=event.event_id,
                status="filtered",
                reason=decision_adm.reason,
            )

        mode = event.reading_mode or "conversational"
        filtered = filter_speech_text(
            event.text,
            event.event_type,
            mode=mode,
            enable_secret_redaction=self.config.redact_secrets,
        )
        if not filtered.eligible:
            return SpeakResponse(
                request_id=request_id,
                event_id=event.event_id,
                status="filtered",
                reason=filtered.reason,
            )

        # Bound ordinary automatic response length (~60 s) without ever silently truncating
        # consequential approval messages (INCIDENT-001 WP-008).
        cleaned_text = filtered.cleaned_text
        chunks = filtered.chunks
        if (
            event.playback_mode == "automatic"
            and event.event_type != "agent.approval_required"
            and len(cleaned_text) > self.config.max_auto_text_chars
        ):
            trimmed = cleaned_text[: self.config.max_auto_text_chars].rsplit(" ", 1)[0].rstrip(" ,;:")
            cleaned_text = f"{trimmed}. Response truncated for speech length limit."
            from phone_runtime.filter import chunk_sentences

            chunks = tuple(chunk_sentences(cleaned_text))

        decision = self.router.route(event, cleaned_text)
        if decision.suppressed_reason is not None:
            return SpeakResponse(
                request_id=request_id,
                event_id=event.event_id,
                status="filtered",
                reason=decision.suppressed_reason,
                routed_devices=list(decision.target_devices),
            )
        remote_targets = [d for d in decision.target_devices if d != LOCAL_DESKTOP_DEVICE_ID]
        if remote_targets:
            push = build_minimal_push_payload(event)
            self._broadcast(
                "device.route",
                {
                    "event_id": event.event_id,
                    "target_devices": remote_targets,
                    "push_envelope": push.model_dump(),
                },
            )
        if not decision.play_locally:
            return SpeakResponse(
                request_id=request_id,
                event_id=event.event_id,
                status="routed_remote",
                routed_devices=list(decision.target_devices),
            )

        profile = self._resolve_profile(event)
        effective_speed = round(max(0.5, min(2.0, profile.speed * self.speed)), 2)
        with self._state_lock:
            if event.interrupt_policy == "clear_queue":
                self.queue.clear()
            if event.interrupt_policy in {"stop_current", "clear_queue"}:
                self._state, _ = step(self._state, MachineEvent("stop"))
                self._active_item = None
                self._last_cancel_ms = self.audio.stop()
            elif event.interrupt_policy == "pause_current":
                self._state, _ = step(self._state, MachineEvent("pause"))
                self.audio.pause()

            outcome, pos = self.queue.enqueue(
                event=event,
                cleaned_text=cleaned_text,
                chunks=chunks,
                voice_profile_id=profile.id,
                admission_reason=decision_adm.reason,
                speed=effective_speed,
            )

        if outcome == "queued":
            self._wake.set()
            self._broadcast("queue.updated", {"event_id": event.event_id, "action": "queued"})
        return SpeakResponse(
            request_id=request_id,
            event_id=event.event_id,
            status=outcome,  # type: ignore[arg-type]
            queue_position=pos,
            reason=decision_adm.reason if outcome == "queued" else None,
            routed_devices=list(decision.target_devices),
        )

    def synthesize_only(
        self, text: str, voice: str = "af_heart", speed: float = 1.0, lang: str = "en-us"
    ) -> SynthesisOutput:
        filtered = filter_speech_text(
            text,
            "speech.test",
            mode="verbatim",
            enable_secret_redaction=self.config.redact_secrets,
        )
        effective_text = filtered.cleaned_text if filtered.eligible else text
        out = self.engine.synthesize(effective_text, voice=voice, speed=speed, lang=lang)
        self._last_synth_ms = out.synth_ms
        return out

    def pause(self) -> StatusSnapshot:
        with self._state_lock:
            self._state, effects = step(self._state, MachineEvent("pause"))
        for eff in effects:
            if eff.kind == "pause_audio":
                self.audio.pause()
        self._broadcast("status.changed", {"action": "pause"})
        return self.get_status()

    def resume(self) -> StatusSnapshot:
        with self._state_lock:
            self._state, effects = step(self._state, MachineEvent("resume"))
        for eff in effects:
            if eff.kind == "resume_audio":
                self.audio.resume()
        self._wake.set()
        self._broadcast("status.changed", {"action": "resume"})
        return self.get_status()

    def stop(self) -> StatusSnapshot:
        with self._state_lock:
            self._state, _ = step(self._state, MachineEvent("stop"))
            self._active_item = None
        self._last_cancel_ms = self.audio.stop()
        self._broadcast("playback.stopped", {"cancel_ms": self._last_cancel_ms})
        return self.get_status()

    def stop_and_clear(self) -> tuple[StatusSnapshot, int]:
        """Emergency Stop & Clear: interrupts active audio and removes all pending items."""
        with self._state_lock:
            cleared = self.queue.clear()
            self._state, _ = step(self._state, MachineEvent("stop"))
            self._active_item = None
        self._last_cancel_ms = self.audio.stop()
        self._broadcast(
            "playback.stopped_and_cleared",
            {"cancel_ms": self._last_cancel_ms, "cleared": cleared},
        )
        return self.get_status(), cleared

    def set_mode(
        self,
        mode: ListeningMode,
        *,
        automatic_reading: bool | None = None,
        focused_session_id: str | None = None,
    ) -> StatusSnapshot:
        with self._state_lock:
            self.admission.set_mode(
                mode,
                automatic_reading=automatic_reading,
                focused_session_id=focused_session_id,
            )
            self.automatic_reading = self.admission.automatic_reading
        self._broadcast("mode.changed", {"listening_mode": mode})
        return self.get_status()

    def list_sessions(self) -> dict[str, Any]:
        with self._state_lock:
            sessions: list[SessionRecord] = self.admission.list_sessions()
            ao = self.admission.discover_agentops_sessions()
        return {
            "listening_mode": self.admission.listening_mode,
            "focused_session_id": self.admission.focused_session_id,
            "sessions": [s.model_dump() for s in sessions],
            "agentops_active_sessions": ao,
        }

    def subscribe_session(self, session_id: str) -> StatusSnapshot:
        with self._state_lock:
            self.admission.subscribe_session(session_id)
        self._broadcast("session.updated", {"session_id": session_id, "action": "subscribed"})
        return self.get_status()

    def unsubscribe_session(self, session_id: str) -> StatusSnapshot:
        with self._state_lock:
            self.admission.unsubscribe_session(session_id)
        self._broadcast("session.updated", {"session_id": session_id, "action": "unsubscribed"})
        return self.get_status()

    def focus_session(self, session_id: str) -> StatusSnapshot:
        with self._state_lock:
            self.admission.focus_session(session_id)
            self.automatic_reading = self.admission.automatic_reading
        self._broadcast("session.updated", {"session_id": session_id, "action": "focused"})
        return self.get_status()

    def mute_session(self, session_id: str, muted: bool = True) -> StatusSnapshot:
        with self._state_lock:
            self.admission.mute_session(session_id, muted=muted)
            if muted and self._active_item and self._active_item.event.session_id == session_id:
                self._state, _ = step(self._state, MachineEvent("stop"))
                self._active_item = None
                self._last_cancel_ms = self.audio.stop()
        self._broadcast("session.updated", {"session_id": session_id, "muted": muted})
        return self.get_status()

    def mute_source(self, source_id: str, muted: bool = True) -> StatusSnapshot:
        with self._state_lock:
            self.admission.mute_source(source_id, muted=muted)
            if muted and self._active_item and self._active_item.event.source_id == source_id:
                self._state, _ = step(self._state, MachineEvent("stop"))
                self._active_item = None
                self._last_cancel_ms = self.audio.stop()
        self._broadcast("source.updated", {"source_id": source_id, "muted": muted})
        return self.get_status()

    def mute_agent(self, agent_id: str, muted: bool = True) -> StatusSnapshot:
        with self._state_lock:
            self.admission.mute_agent(agent_id, muted=muted)
            if muted and self._active_item and self._active_item.event.agent_id == agent_id:
                self._state, _ = step(self._state, MachineEvent("stop"))
                self._active_item = None
                self._last_cancel_ms = self.audio.stop()
        self._broadcast("agent.updated", {"agent_id": agent_id, "muted": muted})
        return self.get_status()

    def skip(self) -> StatusSnapshot:
        with self._state_lock:
            self._state, _ = step(self._state, MachineEvent("skip"))
            self._active_item = None
        self._last_cancel_ms = self.audio.stop()
        self._wake.set()
        self._broadcast("status.changed", {"action": "skip"})
        return self.get_status()

    def update_settings(self, patch: PlaybackSettingsPatch) -> StatusSnapshot:
        with self._state_lock:
            if patch.volume is not None:
                self.volume = patch.volume
                self.audio.set_volume(patch.volume)
            if patch.speed is not None:
                self.speed = patch.speed
            if patch.voice_profile_id is not None and patch.voice_profile_id in self.voice_profiles:
                self.active_voice_profile = patch.voice_profile_id
            if patch.output_device is not None:
                self.audio.set_output_device(patch.output_device)
            if patch.automatic_reading is not None:
                self.admission.set_automatic_reading(patch.automatic_reading)
                self.automatic_reading = self.admission.automatic_reading
            if patch.listening_mode is not None:
                self.admission.set_mode(
                    patch.listening_mode,
                    automatic_reading=patch.automatic_reading,
                    focused_session_id=patch.focused_session_id,
                )
                self.automatic_reading = self.admission.automatic_reading
            elif patch.focused_session_id is not None:
                self.admission.focus_session(patch.focused_session_id)
                self.automatic_reading = self.admission.automatic_reading
            if patch.muted is True:
                self._state, _ = step(self._state, MachineEvent("mute"))
                self._active_item = None
                self._last_cancel_ms = self.audio.stop()
            elif patch.muted is False:
                self._state, _ = step(self._state, MachineEvent("unmute"))
                self._wake.set()
        self._broadcast("status.changed", {"action": "settings"})
        return self.get_status()

    def remove_queued(self, event_id: str) -> bool:
        with self._state_lock:
            removed = self.queue.remove(event_id)
        if removed:
            self._broadcast("queue.updated", {"event_id": event_id, "action": "removed"})
        return removed

    def clear_queue(self) -> int:
        with self._state_lock:
            cleared = self.queue.clear()
        self._broadcast("queue.updated", {"action": "cleared", "count": cleared})
        return cleared

    def get_queue(self) -> dict[str, Any]:
        with self._state_lock:
            active = (
                self._active_item.to_summary(allow_preview=self.config.allow_queue_text_preview)
                if self._active_item is not None
                else None
            )
            pending: list[QueueItemSummary] = self.queue.snapshot(
                allow_preview=self.config.allow_queue_text_preview
            )
        return {
            "active": active.model_dump() if active else None,
            "pending": [item.model_dump() for item in pending],
            "count": len(pending),
        }

    def get_status(self) -> StatusSnapshot:
        health = self.engine.health_check()
        rss_mb, private_mb, handle_count, thread_count = _process_metrics()
        with self._state_lock:
            q_depth = len(self.queue)
            q_bytes = self.queue.total_text_bytes
            q_dur = self.queue.total_estimated_duration_seconds
            state = self._state
            active_summary = (
                self._active_item.to_summary(allow_preview=self.config.allow_queue_text_preview)
                if self._active_item is not None
                else None
            )
            mode = self.admission.listening_mode
            focused = self.admission.focused_session_id
            subscribed = sorted(self.admission.subscribed_sessions)
            muted_sessions = sorted(self.admission.muted_sessions)
            muted_sources = sorted(self.admission.muted_sources)
            muted_agents = sorted(self.admission.muted_agents)
            suppressed = self.admission.events_suppressed
            auto_read = self.admission.automatic_reading
        return StatusSnapshot(
            version=__version__,
            playback_state=state.phase,
            overlay_state=state.overlay_state(queue_depth=q_depth, engine_ready=health.ready),
            engine_ready=health.ready,
            engine_name=health.engine_name,
            model_id=health.model_id,
            model_verified=health.model_verified,
            active_voice_profile=self.active_voice_profile,
            output_device=self.audio.current_device_name(),
            muted=state.muted,
            volume=self.volume,
            speed=self.speed,
            automatic_reading=auto_read,
            listening_mode=mode,
            focused_session_id=focused,
            subscribed_sessions=subscribed,
            muted_sessions=muted_sessions,
            muted_sources=muted_sources,
            muted_agents=muted_agents,
            queue_depth=q_depth,
            active_event=active_summary,
            diagnostics=DiagnosticsSnapshot(
                last_synth_ms=self._last_synth_ms,
                last_cancel_ms=self._last_cancel_ms,
                events_spoken=self._events_spoken,
                events_dropped=self.queue.dropped_count,
                events_deduplicated=self.queue.deduplicated_count,
                events_suppressed=suppressed,
                events_failed=self._events_failed,
                rss_mb=rss_mb,
                private_mb=private_mb,
                handle_count=handle_count,
                thread_count=thread_count,
                queued_text_bytes=q_bytes,
                queued_estimated_duration_s=q_dur,
            ),
        )

    def _run_worker(self) -> None:
        while not self._shutdown.is_set():
            item: QueuedSpeechItem | None = None
            attempt_id = 0
            with self._state_lock:
                if not self._state.muted and self._state.phase in {"idle", "error"}:
                    item = self.queue.pop_next()
                    if item is not None:
                        self._active_item = item
                        self._state, _ = step(
                            self._state,
                            MachineEvent(
                                "begin_event",
                                event_id=item.event.event_id,
                                event_type=item.event.event_type,
                            ),
                        )
                        attempt_id = self._state.active_attempt_id

            if item is None:
                self._wake.wait(timeout=0.1)
                self._wake.clear()
                continue

            self._broadcast("playback.started", {"event_id": item.event.event_id})
            profile = self.voice_profiles.get(item.voice_profile_id, self.voice_profiles["default"])
            effective_speed = round(max(0.5, min(2.0, profile.speed * self.speed)), 2)

            chunks = list(item.chunks)
            if profile.announce_source and item.event.source_id:
                chunks.insert(0, f"{item.event.source_id.replace('-', ' ')} says:")

            try:
                completed_all = True
                for chunk in chunks:
                    if self._shutdown.is_set():
                        completed_all = False
                        break
                    with self._state_lock:
                        if self._state.active_attempt_id != attempt_id or self._state.muted:
                            completed_all = False
                            break
                    synth = self.engine.synthesize(
                        chunk,
                        voice=profile.voice,
                        speed=effective_speed,
                        lang=profile.language,
                    )
                    self._last_synth_ms = synth.synth_ms
                    should_play = False
                    while not self._shutdown.is_set():
                        with self._state_lock:
                            if self._state.active_attempt_id != attempt_id or self._state.muted:
                                completed_all = False
                                break
                            if self._state.phase in {"paused_by_hex", "paused"}:
                                pass
                            else:
                                self._state, effects = step(
                                    self._state,
                                    MachineEvent("synthesis_ready", attempt_id=attempt_id),
                                )
                                should_play = (
                                    any(e.kind == "start_audio" for e in effects)
                                    or self._state.phase == "speaking"
                                )
                                break
                        self._wake.wait(timeout=0.05)
                        self._wake.clear()
                    if not should_play:
                        del synth
                        completed_all = False
                        break
                    self._broadcast("status.changed", {"event_id": item.event.event_id})
                    played = self.audio.play_blocking(
                        synth.samples, synth.sample_rate, volume=self.volume * profile.volume
                    )
                    # Explicitly release PCM buffer right after chunk completes or aborts (WP-008).
                    del synth
                    if not played:
                        completed_all = False
                        break
                gc.collect()
                if completed_all:
                    self._events_spoken += 1
                    with self._state_lock:
                        self._state, _ = step(
                            self._state,
                            MachineEvent("playback_finished", attempt_id=attempt_id),
                        )
                        self._active_item = None
                    self._broadcast("playback.finished", {"event_id": item.event.event_id})
            except Exception as exc:
                self._events_failed += 1
                with self._state_lock:
                    self._state, _ = step(
                        self._state,
                        MachineEvent("engine_failed", attempt_id=attempt_id, error=str(exc)),
                    )
                    self._active_item = None
                self._broadcast("engine.error", {"error": str(exc)})
