from __future__ import annotations

import asyncio
import io
import json
import threading
from pathlib import Path

from fastapi.testclient import TestClient

from phone_runtime import cli
from phone_runtime.api import create_app
from phone_runtime.audio import NullAudioPlayer
from phone_runtime.config import RuntimeConfig
from phone_runtime.contracts import (
    DeviceRegistrationRequest,
    RoutingDirective,
    SpeechEvent,
)
from phone_runtime.coordinator import SpeechCoordinator
from phone_runtime.engine import SpeechEngine, SynthesisOutput, SyntheticTestEngine
from phone_runtime.mcp_server import GatewayMcpServer
from phone_runtime.models import ModelManager
from phone_runtime.policy import PolicyEngine
from phone_runtime.state_machine import MachineEvent, step


def test_gateway_mcp_server_forwards_through_single_gateway(tmp_path: Path):
    cfg = RuntimeConfig(
        data_dir=tmp_path / "data",
        model_dir=tmp_path / "models",
        admin_token="mcp_gateway_token_123456",
    )
    app = create_app(cfg, engine=SyntheticTestEngine(), audio=NullAudioPlayer())
    with TestClient(app) as client:
        mcp = GatewayMcpServer(cfg, http_client=client)

        speak_resp = mcp.handle_jsonrpc(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "phone_speak",
                    "arguments": {"text": "Hello through single gateway."},
                },
            }
        )
        assert speak_resp is not None and speak_resp["result"]["isError"] is False
        speak_data = json.loads(speak_resp["result"]["content"][0]["text"])
        assert speak_data["status"] == "queued"

        status_resp = mcp.handle_jsonrpc(
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {"name": "phone_get_status", "arguments": {}},
            }
        )
        assert status_resp is not None and status_resp["result"]["isError"] is False
        status_data = json.loads(status_resp["result"]["content"][0]["text"])
        assert status_data["engine_name"] == "synthetic-test"

        synth_resp = mcp.handle_jsonrpc(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "phone_synthesize",
                    "arguments": {"text": "Offline gateway WAV"},
                },
            }
        )
        assert synth_resp is not None and synth_resp["result"]["isError"] is False
        synth_data = json.loads(synth_resp["result"]["content"][0]["text"])
        assert synth_data["wav_bytes_length"] > 44

        stop_resp = mcp.handle_jsonrpc(
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {"name": "phone_stop", "arguments": {}},
            }
        )
        assert stop_resp is not None and stop_resp["result"]["isError"] is False


def test_ingest_hook_safe_exits_zero_silently_when_gateway_offline(tmp_path: Path, monkeypatch, capsys):
    monkeypatch.setenv("PHONE_PORT", "1")
    monkeypatch.setenv("PHONE_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("PHONE_MODEL_DIR", str(tmp_path / "models"))
    monkeypatch.setattr(
        "sys.stdin",
        io.StringIO(
            json.dumps(
                {
                    "session_id": "codex-offline-test",
                    "cwd": str(tmp_path),
                    "last_assistant_message": "Build finished cleanly.",
                }
            )
        ),
    )

    rc = cli.main(["ingest", "--adapter", "codex-hook", "--hook-safe"])
    captured = capsys.readouterr()
    assert rc == 0
    assert captured.out == ""
    assert captured.err == ""


class _PausedDuringSynthEngine(SpeechEngine):
    name = "controlled-synth"

    def __init__(self, in_synth: threading.Event, release_synth: threading.Event) -> None:
        self._in_synth = in_synth
        self._release_synth = release_synth
        self._inner = SyntheticTestEngine()

    def is_ready(self) -> bool:
        return True

    def list_voices(self) -> list[str]:
        return self._inner.list_voices()

    def synthesize(
        self,
        text: str,
        *,
        voice: str = "af_heart",
        speed: float = 1.0,
        lang: str = "en-us",
    ) -> SynthesisOutput:
        self._in_synth.set()
        self._release_synth.wait(timeout=3.0)
        return self._inner.synthesize(text, voice=voice, speed=speed, lang=lang)


class _RecordingAudioPlayer(NullAudioPlayer):
    def __init__(self) -> None:
        super().__init__()
        self.play_called = threading.Event()

    def play_blocking(self, samples, sample_rate: int, *, volume: float = 1.0) -> bool:
        self.play_called.set()
        return super().play_blocking(samples, sample_rate, volume=volume)


def test_coordinator_honors_hex_pause_during_synthesis_before_playing(tmp_path: Path):
    cfg = RuntimeConfig(
        data_dir=tmp_path / "data",
        model_dir=tmp_path / "models",
        admin_token="hex_race_token_123456",
    )
    in_synth = threading.Event()
    release_synth = threading.Event()
    audio = _RecordingAudioPlayer()
    pol = PolicyEngine(cfg.admin_token)
    coord = SpeechCoordinator(
        cfg,
        _PausedDuringSynthEngine(in_synth, release_synth),
        audio,
        ModelManager(cfg.model_dir),
        pol,
    )
    coord.start()
    try:
        tok = pol.authenticate(cfg.admin_token, "speak")
        ev = SpeechEvent(
            source_id="ajphone-cli",
            event_type="speech.test",
            text="Wait for Hex before speaking.",
            playback_mode="manual",
        )
        resp = coord.submit_event(tok, ev)
        assert resp.status == "queued"

        assert in_synth.wait(timeout=2.0), "worker did not enter synthesis"
        with coord._state_lock:
            coord._state, _ = step(coord._state, MachineEvent("hex_recording_started"))
            assert coord._state.phase == "paused_by_hex"
        release_synth.set()

        # Audio MUST NOT start while Hex recording pause is active
        assert not audio.play_called.wait(timeout=0.25)

        # Once Hex recording finishes, playback proceeds cleanly
        with coord._state_lock:
            coord._state, _ = step(coord._state, MachineEvent("hex_recording_ended"))
        coord._wake.set()
        assert audio.play_called.wait(timeout=2.0)
    finally:
        release_synth.set()
        coord.stop_service()


def test_all_authorized_notifies_remote_devices_even_when_playing_locally(tmp_path: Path):
    cfg = RuntimeConfig(
        data_dir=tmp_path / "data",
        model_dir=tmp_path / "models",
        admin_token="fanout_token_123456",
    )
    pol = PolicyEngine(cfg.admin_token)
    coord = SpeechCoordinator(
        cfg,
        SyntheticTestEngine(),
        NullAudioPlayer(),
        ModelManager(cfg.model_dir),
        pol,
    )
    coord.devices.register(
        DeviceRegistrationRequest(
            device_id="pixel-9",
            display_name="AJ Pixel 9",
            platform="android",
            form_factor="mobile",
            operating_mode="desktop_companion",
            online=True,
        )
    )

    async def _run() -> list[dict]:
        coord.start(asyncio.get_running_loop())
        q = coord.subscribe_events()
        try:
            tok = pol.authenticate(cfg.admin_token, "speak")
            ev = SpeechEvent(
                source_id="ajphone-cli",
                event_type="speech.test",
                text="Broadcast to desktop and phone.",
                playback_mode="manual",
                routing=RoutingDirective(delivery_policy="all_authorized"),
            )
            resp = coord.submit_event(tok, ev)
            assert resp.status == "queued"
            assert "local-desktop" in resp.routed_devices
            assert "pixel-9" in resp.routed_devices
            await asyncio.sleep(0)
            seen: list[dict] = []
            while not q.empty():
                seen.append(q.get_nowait())
            return seen
        finally:
            coord.unsubscribe_events(q)

    try:
        events_seen = asyncio.run(_run())
        route_events = [e for e in events_seen if e.get("type") == "device.route"]
        assert len(route_events) == 1
        assert route_events[0]["data"]["target_devices"] == ["pixel-9"]
    finally:
        coord.stop_service()
