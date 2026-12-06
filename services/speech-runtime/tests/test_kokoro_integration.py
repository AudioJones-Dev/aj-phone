from __future__ import annotations

import io
import time
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
from fastapi.testclient import TestClient

from phone_runtime.api import create_app
from phone_runtime.audio import NullAudioPlayer
from phone_runtime.config import RuntimeConfig, default_model_dir
from phone_runtime.engine import KokoroOnnxEngine
from phone_runtime.models import KOKORO_V1_INT8, ModelManager


def _model_available() -> bool:
    ok, _ = ModelManager(default_model_dir()).verify(KOKORO_V1_INT8)
    return ok


@pytest.mark.real_model
@pytest.mark.skipif(not _model_available(), reason="Kokoro-82M v1.0 INT8 weights not installed locally")
def test_real_kokoro_synthesis_and_vertical_slice(tmp_path: Path):
    token = "phone_real_kokoro_integration_token"
    cfg = RuntimeConfig(
        data_dir=tmp_path / "data",
        model_dir=default_model_dir(),
        admin_token=token,
    )
    sink = NullAudioPlayer(chunk_delay_s=0.05)
    app = create_app(cfg, engine=KokoroOnnxEngine(ModelManager(cfg.model_dir)), audio=sink)

    with TestClient(app) as client:
        headers = {"Authorization": f"Bearer {token}"}

        # 1. Verify engine loaded real SHA-256 verified Kokoro weights & 54 voices
        st = client.get("/v1/status", headers=headers)
        assert st.status_code == 200
        status_body = st.json()
        assert status_body["engine_ready"] is True
        assert status_body["model_verified"] is True
        assert status_body["engine_name"] == "kokoro-onnx"

        voices = client.get("/v1/voices", headers=headers).json()["voices"]
        assert len(voices) == 54
        assert "af_heart" in voices and "am_echo" in voices

        # 2. Real offline WAV synthesis through /v1/synthesize
        synth = client.post(
            "/v1/synthesize",
            headers=headers,
            json={"text": "PHŌNĒ local Kokoro inference verified.", "voice": "am_echo"},
        )
        assert synth.status_code == 200
        assert synth.headers["content-type"] == "audio/wav"
        data, sr = sf.read(io.BytesIO(synth.content), dtype="float32")
        assert sr == 24000
        assert len(data) > sr * 0.8
        rms = float(np.sqrt(np.mean(data**2)))
        assert rms > 0.01  # Real speech energy, not silence!

        # 3. Full end-to-end event -> filter -> queue -> Kokoro -> audio sink playback
        speak = client.post(
            "/v1/speak",
            headers=headers,
            json={
                "schema_version": "1.0",
                "source_id": "codex",
                "agent_id": "codex-engineer",
                "event_type": "assistant.response",
                "text": "Deployment succeeded cleanly.",
                "voice_profile_id": "engineering",
            },
        )
        assert speak.status_code == 200
        assert speak.json()["status"] == "queued"

        deadline = time.perf_counter() + 10.0
        while not sink.played_chunks and time.perf_counter() < deadline:
            time.sleep(0.05)
        assert len(sink.played_chunks) >= 1
        assert sink.played_chunks[0][1] == 24000

        # 4. Immediate stop latency check (<200 ms)
        t0 = time.perf_counter()
        stop_resp = client.post("/v1/playback/stop", headers=headers)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        assert stop_resp.status_code == 200
        assert elapsed_ms < 200.0
