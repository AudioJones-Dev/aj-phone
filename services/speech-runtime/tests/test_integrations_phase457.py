from __future__ import annotations

import io
import json
from pathlib import Path

from phone_runtime.audio import NullAudioPlayer
from phone_runtime.config import RuntimeConfig
from phone_runtime.coordinator import SpeechCoordinator
from phone_runtime.engine import SyntheticTestEngine
from phone_runtime.hex_coordinator import (
    HexCooperativeCoordinator,
    HexDiscoveryInfo,
    HexObservedState,
)
from phone_runtime.mcp_server import MCP_TOOLS, PhoneMcpServer
from phone_runtime.models import ModelManager
from phone_runtime.native_messaging import (
    build_native_host_manifest,
    read_native_message,
    write_native_message,
)
from phone_runtime.policy import PolicyEngine, TokenPolicy
from phone_runtime.state_machine import MachineEvent, PlaybackMachineState, step


def test_native_messaging_length_prefixed_framing_and_manifest():
    buf = io.BytesIO()
    payload = {"type": "control", "action": "stop"}
    write_native_message(buf, payload)
    buf.seek(0)
    assert read_native_message(buf) == payload
    assert read_native_message(buf) is None

    manifest = build_native_host_manifest(r"C:\ajphone\native-host.exe", "abcdefghijklmnop")
    assert manifest["name"] == "com.ajdigital.phone"
    assert manifest["allowed_origins"] == ["chrome-extension://abcdefghijklmnop/"]


def test_mcp_server_tools_and_policy_bounds(tmp_path: Path):
    cfg = RuntimeConfig(
        data_dir=tmp_path / "data",
        model_dir=tmp_path / "models",
        admin_token="mcp_admin_token_123456",
    )
    pol = PolicyEngine(cfg.admin_token)
    mcp_tok = TokenPolicy(
        token="mcp_agent_token",
        client_id="codex-mcp",
        scopes=frozenset({"read", "speak", "control"}),
        max_priority="normal",
        allow_interrupt=False,
    )
    coord = SpeechCoordinator(cfg, SyntheticTestEngine(), NullAudioPlayer(), ModelManager(cfg.model_dir), pol)
    coord.start()
    try:
        server = PhoneMcpServer(coord, mcp_tok)

        init = server.handle_jsonrpc({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        assert init is not None and init["result"]["serverInfo"]["name"] == "aj-phone-mcp"

        listed = server.handle_jsonrpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        assert listed is not None
        tool_names = [t["name"] for t in listed["result"]["tools"]]
        assert len(tool_names) == len(MCP_TOOLS) == 9
        assert "phone_speak" in tool_names and "phone_stop" in tool_names

        # Normal priority speak succeeds
        ok = server.handle_jsonrpc(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "phone_speak", "arguments": {"text": "MCP test ready."}},
            }
        )
        assert ok is not None and ok["result"]["isError"] is False

        # Priority escalation via MCP is rejected by PolicyEngine
        denied = server.handle_jsonrpc(
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "phone_speak",
                    "arguments": {"text": "Escalate!", "priority": "critical"},
                },
            }
        )
        assert denied is not None and denied["result"]["isError"] is True
        err_body = json.loads(denied["result"]["content"][0]["text"])
        assert err_body["code"] == "PRIORITY_ESCALATION_DENIED"

        # Synthesize returns valid base64 WAV metadata
        synth = server.handle_jsonrpc(
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {"name": "phone_synthesize", "arguments": {"text": "Offline WAV"}},
            }
        )
        assert synth is not None and synth["result"]["isError"] is False
        synth_data = json.loads(synth["result"]["content"][0]["text"])
        assert synth_data["sample_rate"] == 24000
        assert synth_data["wav_bytes_length"] > 44
    finally:
        coord.stop_service()


def test_hex_cooperative_coordinator_pauses_and_resumes_with_zero_idle_polling(tmp_path: Path):
    disc_file = tmp_path / "local-api.json"
    disc_file.write_text(
        json.dumps({"port": 54321, "token": "hex_secret_tok", "apiVersion": "2", "pid": 999}),
        encoding="utf-8",
    )

    probes = 0
    hex_recording = False

    def fake_probe(info: HexDiscoveryInfo) -> HexObservedState:
        nonlocal probes
        probes += 1
        assert info.port == 54321
        return HexObservedState(
            installed=True,
            running=True,
            recording_active=hex_recording,
            capture_state="recording" if hex_recording else "idle",
            meeting_state="idle",
        )

    hex_coord = HexCooperativeCoordinator(
        mode="cooperative",
        discovery_path=disc_file,
        status_probe=fake_probe,
    )

    # Zero polling while PHŌNĒ is idle
    assert hex_coord.poll_transition("idle") is None
    assert probes == 0

    # While speaking, Hex starts recording -> emits hex_recording_started -> state becomes paused_by_hex
    state = PlaybackMachineState(phase="speaking", active_attempt_id=1, active_event_id="evt_1")
    hex_recording = True
    ev_kind = hex_coord.poll_transition(state.phase)
    assert ev_kind == "hex_recording_started"
    state, effects = step(state, MachineEvent(ev_kind))
    assert state.phase == "paused_by_hex"
    assert effects[0].kind == "pause_audio"

    # Hex finishes recording -> emits hex_recording_ended -> state resumes speaking
    hex_recording = False
    ev_kind2 = hex_coord.poll_transition(state.phase)
    assert ev_kind2 == "hex_recording_ended"
    state, effects2 = step(state, MachineEvent(ev_kind2))
    assert state.phase == "speaking"
    assert effects2[0].kind == "resume_audio"

    # WP-002 invariant: manual pause is NEVER reversed by Hex ending recording
    manual_paused = PlaybackMachineState(phase="paused", active_attempt_id=2, active_event_id="evt_2")
    s_after_start, _ = step(manual_paused, MachineEvent("hex_recording_started"))
    assert s_after_start.phase == "paused"
    s_after_end, eff_end = step(s_after_start, MachineEvent("hex_recording_ended"))
    assert s_after_end.phase == "paused"
    assert eff_end == ()

    # WP-002 invariant: Hex disconnect mid-recording recovers cleanly and releases pause
    hex_recording = True
    assert hex_coord.poll_transition("speaking") == "hex_recording_started"
    disc_file.unlink()
    assert hex_coord.poll_transition("paused_by_hex") == "hex_recording_ended"
