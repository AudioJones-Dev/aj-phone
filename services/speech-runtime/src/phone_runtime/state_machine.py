from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Literal

from phone_runtime.contracts import OverlayStateName, PlaybackStateName

EffectKind = Literal[
    "start_synthesis",
    "start_audio",
    "pause_audio",
    "resume_audio",
    "abort_audio",
    "advance_queue",
]


@dataclass(frozen=True)
class Effect:
    kind: EffectKind
    attempt_id: int = 0
    event_id: str | None = None


@dataclass(frozen=True)
class PlaybackMachineState:
    phase: PlaybackStateName = "idle"
    active_attempt_id: int = 0
    active_event_id: str | None = None
    active_event_type: str | None = None
    muted: bool = False
    error_message: str | None = None

    def overlay_state(self, queue_depth: int, engine_ready: bool) -> OverlayStateName:
        if not engine_ready:
            return "model_loading"
        if self.phase == "error":
            return "error"
        if self.phase == "paused_by_hex":
            return "hex_recording"
        if self.muted:
            return "muted"
        if self.active_event_type == "agent.approval_required" and self.phase in {
            "synthesizing",
            "speaking",
            "paused",
        }:
            return "approval_required"
        if self.phase == "synthesizing":
            return "processing"
        if self.phase == "speaking":
            return "speaking"
        if self.phase == "paused":
            return "paused"
        if queue_depth > 0:
            return "queued"
        return "idle"


@dataclass(frozen=True)
class MachineEvent:
    kind: Literal[
        "begin_event",
        "synthesis_ready",
        "playback_finished",
        "pause",
        "resume",
        "stop",
        "skip",
        "mute",
        "unmute",
        "hex_recording_started",
        "hex_recording_ended",
        "engine_failed",
    ]
    attempt_id: int | None = None
    event_id: str | None = None
    event_type: str | None = None
    error: str | None = None


def step(
    state: PlaybackMachineState,
    event: MachineEvent,
) -> tuple[PlaybackMachineState, tuple[Effect, ...]]:
    """Pure state transition function (Rune-inspired) with attempt_id fencing."""
    if event.kind == "begin_event":
        next_attempt = state.active_attempt_id + 1
        next_state = replace(
            state,
            phase="muted" if state.muted else "synthesizing",
            active_attempt_id=next_attempt,
            active_event_id=event.event_id,
            active_event_type=event.event_type,
            error_message=None,
        )
        if state.muted:
            return next_state, ()
        return next_state, (Effect("start_synthesis", next_attempt, event.event_id),)

    if event.kind == "synthesis_ready":
        if event.attempt_id != state.active_attempt_id or state.phase != "synthesizing":
            return state, ()  # Stale synthesis fenced out deterministically
        return (
            replace(state, phase="speaking"),
            (Effect("start_audio", state.active_attempt_id, state.active_event_id),),
        )

    if event.kind == "playback_finished":
        if event.attempt_id != state.active_attempt_id:
            return state, ()
        return (
            replace(
                state,
                phase="muted" if state.muted else "idle",
                active_event_id=None,
                active_event_type=None,
            ),
            (Effect("advance_queue", state.active_attempt_id),),
        )

    if event.kind == "pause":
        if state.phase == "speaking":
            return replace(state, phase="paused"), (Effect("pause_audio", state.active_attempt_id),)
        return state, ()

    if event.kind == "resume":
        if state.phase in {"paused", "paused_by_hex"} and not state.muted:
            return (
                replace(state, phase="speaking"),
                (Effect("resume_audio", state.active_attempt_id),),
            )
        return state, ()

    if event.kind == "stop":
        next_attempt = state.active_attempt_id + 1
        return (
            replace(
                state,
                phase="muted" if state.muted else "idle",
                active_attempt_id=next_attempt,
                active_event_id=None,
                active_event_type=None,
                error_message=None,
            ),
            (Effect("abort_audio", next_attempt),),
        )

    if event.kind == "skip":
        next_attempt = state.active_attempt_id + 1
        return (
            replace(
                state,
                phase="muted" if state.muted else "idle",
                active_attempt_id=next_attempt,
                active_event_id=None,
                active_event_type=None,
                error_message=None,
            ),
            (Effect("abort_audio", next_attempt), Effect("advance_queue", next_attempt)),
        )

    if event.kind == "mute":
        if state.muted:
            return state, ()
        next_attempt = state.active_attempt_id + 1
        return (
            replace(
                state,
                phase="muted",
                muted=True,
                active_attempt_id=next_attempt,
                active_event_id=None,
                active_event_type=None,
            ),
            (Effect("abort_audio", next_attempt),),
        )

    if event.kind == "unmute":
        if not state.muted:
            return state, ()
        return (
            replace(state, phase="idle", muted=False),
            (Effect("advance_queue", state.active_attempt_id),),
        )

    if event.kind == "hex_recording_started":
        if state.phase in {"speaking", "synthesizing"}:
            return (
                replace(state, phase="paused_by_hex"),
                (Effect("pause_audio", state.active_attempt_id),),
            )
        return state, ()

    if event.kind == "hex_recording_ended":
        if state.phase == "paused_by_hex" and not state.muted:
            return (
                replace(state, phase="speaking"),
                (Effect("resume_audio", state.active_attempt_id),),
            )
        return state, ()

    if event.kind == "engine_failed":
        if event.attempt_id is not None and event.attempt_id != state.active_attempt_id:
            return state, ()
        next_attempt = state.active_attempt_id + 1
        return (
            replace(
                state,
                phase="error",
                active_attempt_id=next_attempt,
                active_event_id=None,
                active_event_type=None,
                error_message=event.error or "Speech synthesis failed",
            ),
            (Effect("abort_audio", next_attempt),),
        )

    return state, ()


def replay(
    initial: PlaybackMachineState,
    events: list[MachineEvent],
) -> tuple[PlaybackMachineState, list[tuple[PlaybackMachineState, tuple[Effect, ...]]]]:
    """Deterministic trace replay helper for regression tests."""
    state = initial
    trace: list[tuple[PlaybackMachineState, tuple[Effect, ...]]] = []
    for ev in events:
        state, effects = step(state, ev)
        trace.append((state, effects))
    return state, trace
