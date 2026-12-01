from __future__ import annotations

import threading
import time
from typing import Any, Protocol

import numpy as np


class AudioPlayer(Protocol):
    def list_output_devices(self) -> list[dict[str, Any]]: ...
    def current_device_name(self) -> str: ...
    def set_output_device(self, device_name_or_id: str | None) -> str: ...
    def set_volume(self, volume: float) -> None: ...
    def play_blocking(self, samples: np.ndarray, sample_rate: int, volume: float = 0.9) -> bool: ...
    def pause(self) -> None: ...
    def resume(self) -> None: ...
    def stop(self) -> float: ...


class SoundDeviceAudioPlayer:
    """Callback-driven PortAudio/WASAPI OutputStream playback with <50 ms immediate abort."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._device: int | str | None = None
        self._volume: float = 0.9
        self._paused = threading.Event()
        self._aborted = threading.Event()
        self._stream = None

    def list_output_devices(self) -> list[dict[str, Any]]:
        import sounddevice as sd

        devices = []
        default_out = sd.default.device[1] if isinstance(sd.default.device, (list, tuple)) else None
        for idx, dev in enumerate(sd.query_devices()):
            if dev.get("max_output_channels", 0) > 0:
                devices.append(
                    {
                        "id": str(idx),
                        "name": str(dev["name"]),
                        "channels": int(dev["max_output_channels"]),
                        "default_samplerate": float(dev["default_samplerate"]),
                        "is_default": idx == default_out,
                    }
                )
        return devices

    def current_device_name(self) -> str:
        if self._device is None:
            try:
                import sounddevice as sd

                default_idx = sd.default.device[1]
                if default_idx is not None and default_idx >= 0:
                    return str(sd.query_devices(default_idx)["name"])
            except Exception:
                pass
            return "System Default"
        return str(self._device)

    def set_output_device(self, device_name_or_id: str | None) -> str:
        if not device_name_or_id or device_name_or_id.lower() in {"default", "system default"}:
            self._device = None
            return self.current_device_name()
        try:
            self._device = int(device_name_or_id)
        except ValueError:
            self._device = device_name_or_id
        return self.current_device_name()

    def set_volume(self, volume: float) -> None:
        self._volume = max(0.0, min(1.0, float(volume)))

    def play_blocking(self, samples: np.ndarray, sample_rate: int, volume: float = 0.9) -> bool:
        import sounddevice as sd

        self._volume = max(0.0, min(1.0, float(volume)))
        self._aborted.clear()
        self._paused.clear()
        data = np.asarray(samples, dtype=np.float32)
        if data.ndim > 1:
            data = data[:, 0]
        total = len(data)
        pos = 0
        done = threading.Event()

        def callback(outdata, frames, _time_info, _status):
            nonlocal pos
            if self._aborted.is_set():
                outdata.fill(0)
                done.set()
                raise sd.CallbackAbort()
            if self._paused.is_set():
                outdata.fill(0)
                return
            remaining = total - pos
            if remaining <= 0:
                outdata.fill(0)
                done.set()
                raise sd.CallbackStop()
            take = min(frames, remaining)
            outdata[:take, 0] = data[pos : pos + take] * self._volume
            if take < frames:
                outdata[take:, 0] = 0
            pos += take

        stream = sd.OutputStream(
            samplerate=sample_rate,
            channels=1,
            dtype="float32",
            device=self._device,
            blocksize=512,
            callback=callback,
            finished_callback=done.set,
        )
        with self._lock:
            self._stream = stream
        try:
            stream.start()
            while not done.is_set():
                if self._aborted.is_set():
                    break
                done.wait(timeout=0.05)
        finally:
            with self._lock:
                self._stream = None
            try:
                if self._aborted.is_set():
                    stream.abort()
                stream.close()
            except Exception:
                pass
        return not self._aborted.is_set()

    def pause(self) -> None:
        self._paused.set()

    def resume(self) -> None:
        self._paused.clear()

    def stop(self) -> float:
        t0 = time.perf_counter()
        self._aborted.set()
        self._paused.clear()
        with self._lock:
            stream = self._stream
        if stream is not None:
            try:
                stream.abort()
            except Exception:
                pass
        return round((time.perf_counter() - t0) * 1000.0, 2)


class NullAudioPlayer:
    """In-memory silent audio sink for fast deterministic automated tests."""

    def __init__(self, chunk_delay_s: float = 0.0) -> None:
        self._chunk_delay_s = chunk_delay_s
        self._device = "Null Audio Sink (Test)"
        self._aborted = threading.Event()
        self._paused = threading.Event()
        self.played_chunks: list[tuple[int, int]] = []

    def list_output_devices(self) -> list[dict[str, Any]]:
        return [
            {
                "id": "null",
                "name": self._device,
                "channels": 1,
                "default_samplerate": 24000.0,
                "is_default": True,
            }
        ]

    def current_device_name(self) -> str:
        return self._device

    def set_output_device(self, device_name_or_id: str | None) -> str:
        self._device = device_name_or_id or "Null Audio Sink (Test)"
        return self._device

    def set_volume(self, volume: float) -> None:
        _ = volume

    def play_blocking(self, samples: np.ndarray, sample_rate: int, volume: float = 0.9) -> bool:
        _ = volume
        self._aborted.clear()
        if self._chunk_delay_s > 0:
            deadline = time.perf_counter() + self._chunk_delay_s
            while time.perf_counter() < deadline:
                if self._aborted.is_set():
                    return False
                time.sleep(0.005)
        if self._aborted.is_set():
            return False
        self.played_chunks.append((len(samples), sample_rate))
        return True

    def pause(self) -> None:
        self._paused.set()

    def resume(self) -> None:
        self._paused.clear()

    def stop(self) -> float:
        t0 = time.perf_counter()
        self._aborted.set()
        return round((time.perf_counter() - t0) * 1000.0, 2)
