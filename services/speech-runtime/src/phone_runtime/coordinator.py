from __future__ import annotations

import asyncio
import ctypes
import ctypes.wintypes as wt
import os
import threading
import uuid
from typing import Any

from phone_runtime import __version__
from phone_runtime.audio import AudioPlayer
from phone_runtime.config import RuntimeConfig
from phone_runtime.contracts import (
    AdapterCapabilities,
    AdapterRecord,
    DiagnosticsSnapshot,
    PlaybackSettingsPatch,
    QueueItemSummary,
    SpeakResponse,
    SpeechEvent,
    StatusSnapshot,
    VoiceProfile,
)
from phone_runtime.devices import CrossDeviceRouter, DeviceRegistry, build_minimal_push_payload
from phone_runtime.engine import SpeechEngine, SynthesisOutput
from phone_runtime.filter import filter_speech_text
from phone_runtime.hex_coordinator import HexCooperativeCoordinator
from phone_runtime.models import ModelManager
from phone_runtime.policy import PolicyEngine, TokenPolicy
from phone_runtime.queue import PrioritySpeechQueue, QueuedSpeechItem
from phone_runtime.state_machine import MachineEvent, PlaybackMachineState, step


def _current_rss_mb() -> float | None:
    if os.name != "nt":
        return None
    try:
        k32 = ctypes.windll.kernel32
        psapi = ctypes.windll.psapi
        k32.GetCurrentProcess.restype = wt.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.c_void_p, wt.DWORD]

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

        p = _PMC()
        p.cb = ctypes.sizeof(_PMC)
        psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(p), p.cb)
        return round(p.WorkingSetSize / (1024.0 * 1024.0), 2)
    except Exception:
        return None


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
        self.queue = PrioritySpeechQueue(
            max_size=config.max_queue_size,
            dedup_window_seconds=config.dedup_window_seconds,
        )
        self.voice_profiles: dict[str, VoiceProfile] = dict(DEFAULT_VOICE_PROFILES)
        self.active_voice_profile: str = "default"
        self.volume: float = 0.9
        self.speed: float = 1.0
        self.automatic_reading: bool = True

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

        if event.playback_mode == "automatic" and not self.automatic_reading:
            return SpeakResponse(
                request_id=request_id,
                event_id=event.event_id,
                status="filtered",
                reason="automatic_reading_disabled",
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

        decision = self.router.route(event, filtered.cleaned_text)
        if decision.suppressed_reason is not None:
            return SpeakResponse(
                request_id=request_id,
                event_id=event.event_id,
                status="filtered",
                reason=decision.suppressed_reason,
                routed_devices=list(decision.target_devices),
            )
        if not decision.play_locally:
            push = build_minimal_push_payload(event)
            self._broadcast(
                "device.route",
                {
                    "event_id": event.event_id,
                    "target_devices": list(decision.target_devices),
                    "push_envelope": push.model_dump(),
                },
            )
            return SpeakResponse(
                request_id=request_id,
                event_id=event.event_id,
                status="routed_remote",
                routed_devices=list(decision.target_devices),
            )

        profile = self._resolve_profile(event)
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
                cleaned_text=filtered.cleaned_text,
                chunks=filtered.chunks,
                voice_profile_id=profile.id,
            )

        if outcome == "queued":
            self._wake.set()
            self._broadcast("queue.updated", {"event_id": event.event_id, "action": "queued"})
        return SpeakResponse(
            request_id=request_id,
            event_id=event.event_id,
            status=outcome,  # type: ignore[arg-type]
            queue_position=pos,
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
                self.automatic_reading = patch.automatic_reading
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
        with self._state_lock:
            q_depth = len(self.queue)
            state = self._state
            active_summary = (
                self._active_item.to_summary(allow_preview=self.config.allow_queue_text_preview)
                if self._active_item is not None
                else None
            )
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
            automatic_reading=self.automatic_reading,
            queue_depth=q_depth,
            active_event=active_summary,
            diagnostics=DiagnosticsSnapshot(
                last_synth_ms=self._last_synth_ms,
                last_cancel_ms=self._last_cancel_ms,
                events_spoken=self._events_spoken,
                events_dropped=self.queue.dropped_count,
                events_deduplicated=self.queue.deduplicated_count,
                events_failed=self._events_failed,
                rss_mb=_current_rss_mb(),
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
                    with self._state_lock:
                        if self._state.active_attempt_id != attempt_id or self._state.muted:
                            completed_all = False
                            break
                        self._state, _ = step(
                            self._state,
                            MachineEvent("synthesis_ready", attempt_id=attempt_id),
                        )
                    self._broadcast("status.changed", {"event_id": item.event.event_id})
                    played = self.audio.play_blocking(
                        synth.samples, synth.sample_rate, volume=self.volume * profile.volume
                    )
                    if not played:
                        completed_all = False
                        break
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
