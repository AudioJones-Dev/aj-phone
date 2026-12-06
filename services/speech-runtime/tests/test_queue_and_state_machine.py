from __future__ import annotations

from datetime import UTC, datetime, timedelta

from phone_runtime.contracts import SpeechEvent
from phone_runtime.queue import PrioritySpeechQueue
from phone_runtime.state_machine import MachineEvent, PlaybackMachineState, replay


def _ev(
    event_id: str,
    text: str,
    priority: str = "normal",
    source_id: str = "codex",
    expires_at: datetime | None = None,
) -> SpeechEvent:
    return SpeechEvent(
        event_id=event_id,
        source_id=source_id,
        event_type="assistant.response",
        priority=priority,  # type: ignore[arg-type]
        text=text,
        expires_at=expires_at,
    )


def test_priority_ordering_and_fifo_within_equal_priority():
    q = PrioritySpeechQueue(max_size=10)
    q.enqueue(_ev("low1", "low one", "low"), "low one", ("low one",), "default")
    q.enqueue(_ev("norm1", "norm one", "normal"), "norm one", ("norm one",), "default")
    q.enqueue(_ev("norm2", "norm two", "normal"), "norm two", ("norm two",), "default")
    q.enqueue(_ev("crit1", "critical alert", "critical"), "critical alert", ("critical alert",), "alerts")
    q.enqueue(_ev("high1", "approval needed", "high"), "approval needed", ("approval needed",), "alerts")

    order = [q.pop_next().event.event_id for _ in range(5)]  # type: ignore[union-attr]
    assert order == ["crit1", "high1", "norm1", "norm2", "low1"]


def test_deduplication_and_expiration():
    q = PrioritySpeechQueue(max_size=10, dedup_window_seconds=30.0)
    status1, _ = q.enqueue(_ev("e1", "Task complete."), "Task complete.", ("Task complete.",), "default")
    status2, _ = q.enqueue(_ev("e2", "Task complete."), "Task complete.", ("Task complete.",), "default")
    assert status1 == "queued"
    assert status2 == "deduplicated"
    assert q.deduplicated_count == 1

    past = datetime.now(UTC) - timedelta(seconds=5)
    status3, _ = q.enqueue(
        _ev("e3", "Expired item", expires_at=past), "Expired item", ("Expired item",), "default"
    )
    assert status3 == "dropped"
    assert q.dropped_count == 1


def test_state_machine_deterministic_replay_and_fencing():
    events = [
        MachineEvent("begin_event", event_id="evt_1", event_type="assistant.response"),
        MachineEvent("stop"),  # attempt_id increments from 1 -> 2
        MachineEvent("synthesis_ready", attempt_id=1),  # stale completion MUST be ignored!
        MachineEvent("begin_event", event_id="evt_2", event_type="agent.approval_required"),
        MachineEvent("synthesis_ready", attempt_id=3),
        MachineEvent("hex_recording_started"),
        MachineEvent("hex_recording_ended"),
        MachineEvent("playback_finished", attempt_id=3),
    ]
    final_state, trace = replay(PlaybackMachineState(), events)

    # Stale synthesis_ready (index 2) produced no effects and remained idle.
    assert trace[2][0].phase == "idle"
    assert trace[2][1] == ()

    # Approval active while speaking shows approval_required overlay state.
    assert trace[4][0].phase == "speaking"
    assert trace[4][0].overlay_state(queue_depth=0, engine_ready=True) == "approval_required"

    # Hex recording pauses cleanly and reports hex_recording overlay state.
    assert trace[5][0].phase == "paused_by_hex"
    assert trace[5][0].overlay_state(queue_depth=0, engine_ready=True) == "hex_recording"

    # Ending Hex recording resumes speaking, then finishes cleanly to idle.
    assert trace[6][0].phase == "speaking"
    assert final_state.phase == "idle"
    assert final_state.active_event_id is None
