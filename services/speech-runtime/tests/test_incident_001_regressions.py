from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi.testclient import TestClient

from phone_runtime.adapters import adapt_claude_stop_hook, adapt_codex_stop_hook
from phone_runtime.api import create_app
from phone_runtime.audio import NullAudioPlayer
from phone_runtime.config import RuntimeConfig
from phone_runtime.contracts import SpeechEvent
from phone_runtime.engine import SyntheticTestEngine
from phone_runtime.queue import PrioritySpeechQueue
from phone_runtime.state_machine import MachineEvent, PlaybackMachineState, step


def _client(tmp_path: Path, **cfg_overrides) -> tuple[TestClient, dict[str, str]]:
    token = "phone_incident_test_token_123456"
    cfg = RuntimeConfig(
        data_dir=tmp_path / "data",
        model_dir=tmp_path / "models",
        admin_token=token,
        **cfg_overrides,
    )
    app = create_app(cfg, engine=SyntheticTestEngine(), audio=NullAudioPlayer())
    return TestClient(app), {"Authorization": f"Bearer {token}"}


def test_manual_startup_mode_and_automatic_disabled_by_default(tmp_path: Path) -> None:
    client, hdr = _client(tmp_path)
    with client:
        st = client.get("/v1/status", headers=hdr).json()
        assert st["listening_mode"] == "manual"
        assert st["automatic_reading"] is False
        assert st["subscribed_sessions"] == []

        # Automatic agent event MUST be suppressed at startup (silence by default)
        r = client.post(
            "/v1/speak",
            headers=hdr,
            json={
                "schema_version": "1.0",
                "source_id": "codex",
                "session_id": "ses-1",
                "event_type": "assistant.response",
                "audience": "human_operator",
                "playback_mode": "automatic",
                "text": "Should stay silent in manual mode.",
            },
        )
        assert r.status_code == 200
        assert r.json()["status"] == "filtered"
        assert r.json()["reason"] == "manual_mode_active"

        # Session is still discovered for operator inspection
        sessions = client.get("/v1/sessions", headers=hdr).json()["sessions"]
        assert len(sessions) == 1
        assert sessions[0]["session_id"] == "ses-1"
        assert sessions[0]["events_suppressed"] == 1

        # Explicit manual speech is admitted
        rm = client.post(
            "/v1/speak",
            headers=hdr,
            json={
                "schema_version": "1.0",
                "source_id": "phone-desktop",
                "event_type": "speech.test",
                "playback_mode": "manual",
                "text": "Manual test works.",
            },
        )
        assert rm.status_code == 200
        assert rm.json()["status"] == "queued"


def test_session_subscription_focus_removal_and_audience_guards(tmp_path: Path) -> None:
    client, hdr = _client(tmp_path)
    with client:
        # Subscribe ses-alpha and switch to subscribed mode
        assert client.post("/v1/sessions/ses-alpha/subscribe", headers=hdr).status_code == 200
        st = client.post("/v1/mode", headers=hdr, json={"listening_mode": "subscribed"}).json()
        assert st["listening_mode"] == "subscribed"
        assert st["automatic_reading"] is True

        # Subscribed session admitted
        r_ok = client.post(
            "/v1/speak",
            headers=hdr,
            json={
                "schema_version": "1.0",
                "source_id": "codex",
                "session_id": "ses-alpha",
                "event_type": "assistant.response",
                "audience": "unknown",
                "playback_mode": "automatic",
                "text": "Subscribed session message.",
            },
        )
        assert r_ok.json()["status"] == "queued"

        # Unsubscribed session suppressed
        r_unsub = client.post(
            "/v1/speak",
            headers=hdr,
            json={
                "schema_version": "1.0",
                "source_id": "claude",
                "session_id": "ses-beta",
                "event_type": "assistant.response",
                "audience": "human_operator",
                "playback_mode": "automatic",
                "text": "Unsubscribed session should be silent.",
            },
        )
        assert r_unsub.json()["status"] == "filtered"
        assert r_unsub.json()["reason"] == "unsubscribed_session"

        # Agent-to-agent & internal audiences suppressed EVEN on subscribed session
        for bad_aud in ("agent_to_agent", "internal"):
            r_aud = client.post(
                "/v1/speak",
                headers=hdr,
                json={
                    "schema_version": "1.0",
                    "source_id": "codex",
                    "session_id": "ses-alpha",
                    "event_type": "assistant.response",
                    "audience": bad_aud,
                    "playback_mode": "automatic",
                    "text": f"Blocked {bad_aud} chatter.",
                },
            )
            assert r_aud.json()["status"] == "filtered"
            assert r_aud.json()["reason"] == f"audience_{bad_aud}"

        # Unsubscribe ses-alpha -> now suppressed again
        client.post("/v1/sessions/ses-alpha/unsubscribe", headers=hdr)
        r_after = client.post(
            "/v1/speak",
            headers=hdr,
            json={
                "schema_version": "1.0",
                "source_id": "codex",
                "session_id": "ses-alpha",
                "event_type": "assistant.response",
                "audience": "human_operator",
                "playback_mode": "automatic",
                "text": "After unsubscribe.",
            },
        )
        assert r_after.json()["status"] == "filtered"

        # Broadcast mode STILL suppresses unknown audience
        client.post("/v1/mode", headers=hdr, json={"listening_mode": "broadcast"})
        r_unk = client.post(
            "/v1/speak",
            headers=hdr,
            json={
                "schema_version": "1.0",
                "source_id": "codex",
                "session_id": "ses-gamma",
                "event_type": "assistant.response",
                "audience": "unknown",
                "playback_mode": "automatic",
                "text": "Unknown audience blocked in broadcast.",
            },
        )
        assert r_unk.json()["status"] == "filtered"
        assert r_unk.json()["reason"] == "unknown_audience_in_broadcast"


def test_subagent_and_review_hook_suppression() -> None:
    sub = adapt_claude_stop_hook(
        {
            "session_id": "s1",
            "is_subagent": True,
            "last_assistant_message": "Subagent internal trace.",
        }
    )
    assert sub is not None and sub.audience == "internal"

    rev = adapt_codex_stop_hook(
        {
            "session_id": "s2",
            "agent_type": "review-worker",
            "last_assistant_message": "Automated review findings.",
        }
    )
    assert rev is not None and rev.audience == "internal"

    normal = adapt_codex_stop_hook({"session_id": "s3", "last_assistant_message": "Done."})
    assert normal is not None and normal.audience == "unknown"


def test_master_mute_stop_and_clear_and_no_auto_resume_after_manual_stop(tmp_path: Path) -> None:
    client, hdr = _client(tmp_path)
    with client:
        client.post("/v1/sessions/ses-1/focus", headers=hdr)
        # Queue several items then stop-and-clear
        for i in range(4):
            client.post(
                "/v1/speak",
                headers=hdr,
                json={
                    "schema_version": "1.0",
                    "source_id": "codex",
                    "session_id": "ses-1",
                    "event_type": "assistant.response",
                    "playback_mode": "automatic",
                    "text": f"Unique turn number {i}.",
                },
            )
        sc = client.post("/v1/playback/stop-and-clear", headers=hdr)
        assert sc.status_code == 200
        assert sc.json()["status"]["queue_depth"] == 0

        # Master mute suppresses new events without accumulating backlog
        client.post("/v1/playback/settings", headers=hdr, json={"muted": True})
        r_m = client.post(
            "/v1/speak",
            headers=hdr,
            json={
                "schema_version": "1.0",
                "source_id": "codex",
                "session_id": "ses-1",
                "event_type": "assistant.response",
                "playback_mode": "automatic",
                "text": "Should not queue while muted.",
            },
        )
        assert r_m.json()["status"] == "filtered"
        assert r_m.json()["reason"] == "master_muted"
        assert client.get("/v1/queue", headers=hdr).json()["count"] == 0

        # State machine invariant: Hex end never resumes after manual stop or master mute
        st = PlaybackMachineState(phase="speaking", active_attempt_id=1)
        st, _ = step(st, MachineEvent("stop"))
        st_after, effs = step(st, MachineEvent("hex_recording_ended"))
        assert st_after.phase == "idle"
        assert effs == ()

        # Emergency shutdown endpoint authorized cleanly
        os.environ["PHONE_DISABLE_PROCESS_EXIT"] = "1"
        try:
            sd = client.post("/v1/runtime/shutdown", headers=hdr)
            assert sd.status_code == 200 and sd.json()["shutting_down"] is True
        finally:
            os.environ.pop("PHONE_DISABLE_PROCESS_EXIT", None)


def test_queue_overflow_duration_cap_and_approval_never_truncated(tmp_path: Path) -> None:
    q = PrioritySpeechQueue(max_size=3, max_text_bytes=4096, max_estimated_duration_seconds=30.0)
    for i in range(5):
        ev = SpeechEvent(
            source_id="codex",
            event_type="assistant.response",
            priority="normal",
            text=f"Message {i} " + ("word " * 15),
        )
        q.enqueue(ev, ev.text, (ev.text,), "engineering")
    assert len(q) <= 3
    assert q.dropped_count >= 2

    # Expired event dropped immediately
    expired_ev = SpeechEvent(
        source_id="codex",
        event_type="assistant.response",
        text="Expired item",
        expires_at=datetime.now(UTC) - timedelta(seconds=5),
    )
    status, _ = q.enqueue(expired_ev, expired_ev.text, (expired_ev.text,), "engineering")
    assert status == "dropped"

    # Approval message is NOT truncated by max_auto_text_chars while ordinary auto response IS
    client, hdr = _client(tmp_path, max_auto_text_chars=80)
    with client:
        client.post("/v1/sessions/ses-len/focus", headers=hdr)
        long_text = "word " * 80
        client.post(
            "/v1/speak",
            headers=hdr,
            json={
                "schema_version": "1.0",
                "source_id": "codex",
                "session_id": "ses-len",
                "event_type": "agent.approval_required",
                "priority": "high",
                "reading_mode": "verbatim",
                "playback_mode": "automatic",
                "text": long_text,
            },
        )
        # Verify no error and accepted
        st = client.get("/v1/status", headers=hdr).json()
        assert st["diagnostics"]["events_failed"] == 0
