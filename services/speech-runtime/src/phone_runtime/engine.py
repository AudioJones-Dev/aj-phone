from __future__ import annotations

import io
import time
from dataclasses import dataclass
from typing import Protocol

import numpy as np
import soundfile as sf

from phone_runtime.models import KOKORO_V1_INT8, ModelManager


@dataclass(frozen=True)
class EngineHealth:
    ready: bool
    engine_name: str
    model_id: str
    model_verified: bool
    detail: str


@dataclass(frozen=True)
class SynthesisOutput:
    samples: np.ndarray
    sample_rate: int
    duration_seconds: float
    synth_ms: float

    def to_wav_bytes(self) -> bytes:
        buf = io.BytesIO()
        sf.write(buf, self.samples, self.sample_rate, format="WAV", subtype="PCM_16")
        return buf.getvalue()


class SpeechEngine(Protocol):
    name: str
    model_id: str

    def initialize(self) -> None: ...
    def health_check(self) -> EngineHealth: ...
    def list_voices(self) -> list[str]: ...
    def synthesize(
        self,
        text: str,
        voice: str = "af_heart",
        speed: float = 1.0,
        lang: str = "en-us",
    ) -> SynthesisOutput: ...
    def cancel(self, request_id: str) -> None: ...
    def shutdown(self) -> None: ...


class KokoroOnnxEngine:
    """Local offline Kokoro-82M v1.0 ONNX Runtime CPU speech synthesis engine."""

    name = "kokoro-onnx"
    model_id = KOKORO_V1_INT8.id

    def __init__(
        self,
        model_manager: ModelManager,
        *,
        intra_threads: int = 4,
        inter_threads: int = 1,
    ) -> None:
        self._models = model_manager
        self._intra_threads = max(1, intra_threads)
        self._inter_threads = max(1, inter_threads)
        self._kokoro = None
        self._voices: list[str] = []
        self._verified = False
        self._last_error: str | None = None

    def initialize(self) -> None:
        ok, status = self._models.verify(KOKORO_V1_INT8)
        self._verified = ok
        if not ok:
            self._last_error = f"Model not ready: {status}"
            return
        import onnxruntime as ort
        from kokoro_onnx import Kokoro

        model_path, voices_path = self._models.paths_for(KOKORO_V1_INT8)
        sess_opts = ort.SessionOptions()
        sess_opts.intra_op_num_threads = self._intra_threads
        sess_opts.inter_op_num_threads = self._inter_threads
        # Disable unbounded CPU memory arena & pattern retention across variable-length chunks
        # (remediates INCIDENT-001 OBS-005 1.84 GiB private commit growth).
        sess_opts.enable_cpu_mem_arena = False
        sess_opts.enable_mem_pattern = False
        session = ort.InferenceSession(
            str(model_path),
            sess_options=sess_opts,
            providers=["CPUExecutionProvider"],
        )
        self._kokoro = Kokoro.from_session(session, str(voices_path))
        self._voices = sorted(self._kokoro.get_voices())
        self._last_error = None

    def health_check(self) -> EngineHealth:
        ready = self._kokoro is not None and self._verified
        return EngineHealth(
            ready=ready,
            engine_name=self.name,
            model_id=self.model_id,
            model_verified=self._verified,
            detail="ready" if ready else (self._last_error or "uninitialized"),
        )

    def list_voices(self) -> list[str]:
        return list(self._voices)

    def synthesize(
        self,
        text: str,
        voice: str = "af_heart",
        speed: float = 1.0,
        lang: str = "en-us",
    ) -> SynthesisOutput:
        if self._kokoro is None:
            raise RuntimeError(self._last_error or "Kokoro engine is not initialized.")
        selected_voice = voice if voice in self._voices else "af_heart"
        t0 = time.perf_counter()
        samples, sr = self._kokoro.create(text, voice=selected_voice, speed=speed, lang=lang)
        synth_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        arr = np.asarray(samples, dtype=np.float32)
        dur = round(len(arr) / float(sr), 3) if sr else 0.0
        return SynthesisOutput(samples=arr, sample_rate=int(sr), duration_seconds=dur, synth_ms=synth_ms)

    def cancel(self, request_id: str) -> None:
        # ONNX single-chunk inference is atomic (~300 ms); cancellation is enforced between chunks
        # and at audio OutputStream abort (<50 ms) via PlaybackStateMachine attempt_id fencing.
        _ = request_id

    def shutdown(self) -> None:
        self._kokoro = None
        self._voices = []


class SyntheticTestEngine:
    """Deterministic sine-wave test engine strictly for unit/security tests (never for production)."""

    name = "synthetic-test"
    model_id = "test-sine-v0"

    def __init__(self, fail_on_text: str | None = None) -> None:
        self._ready = False
        self._fail_on_text = fail_on_text

    def initialize(self) -> None:
        self._ready = True

    def health_check(self) -> EngineHealth:
        return EngineHealth(
            ready=self._ready,
            engine_name=self.name,
            model_id=self.model_id,
            model_verified=True,
            detail="ready" if self._ready else "uninitialized",
        )

    def list_voices(self) -> list[str]:
        return ["af_heart", "am_echo", "af_bella", "bm_lewis"]

    def synthesize(
        self,
        text: str,
        voice: str = "af_heart",
        speed: float = 1.0,
        lang: str = "en-us",
    ) -> SynthesisOutput:
        if self._fail_on_text and self._fail_on_text in text:
            raise RuntimeError("Simulated engine failure")
        sr = 24000
        dur = min(0.25, max(0.05, len(text) * 0.002 / max(0.5, speed)))
        t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        samples = (0.1 * np.sin(2.0 * np.pi * 440.0 * t)).astype(np.float32)
        return SynthesisOutput(samples=samples, sample_rate=sr, duration_seconds=round(dur, 3), synth_ms=1.0)

    def cancel(self, request_id: str) -> None:
        _ = request_id

    def shutdown(self) -> None:
        self._ready = False
