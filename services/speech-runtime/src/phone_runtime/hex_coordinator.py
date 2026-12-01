from __future__ import annotations

import json
import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import httpx

HexCoordinationMode = Literal["standalone", "cooperative"]


@dataclass(frozen=True)
class HexDiscoveryInfo:
    port: int
    token: str
    pid: int


@dataclass(frozen=True)
class HexObservedState:
    installed: bool
    running: bool
    recording_active: bool
    capture_state: str
    meeting_state: str


def default_hex_discovery_path() -> Path:
    if override := os.environ.get("HEX_LOCAL_API_PATH"):
        return Path(override)
    if os.name == "nt":
        appdata = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(appdata) / "hex" / "local-api.json"
    return Path.home() / ".config" / "hex" / "local-api.json"


def read_hex_discovery(path: Path | None = None) -> HexDiscoveryInfo | None:
    """Reads Hex's official documented local-api.json in memory only; never logs or persists token."""
    target = path or default_hex_discovery_path()
    if not target.exists():
        return None
    try:
        doc = json.loads(target.read_text(encoding="utf-8"))
        port = int(doc["port"])
        token = str(doc["token"])
        pid = int(doc.get("pid", 0))
        if port <= 0 or not token:
            return None
        return HexDiscoveryInfo(port=port, token=token, pid=pid)
    except (OSError, KeyError, ValueError, json.JSONDecodeError):
        return None


def query_hex_status(
    discovery: HexDiscoveryInfo,
    http_client: httpx.Client | None = None,
) -> HexObservedState:
    """Queries Hex's official read-only `POST /control` `status` (wire version 6)."""
    owns_client = http_client is None
    client = http_client or httpx.Client(timeout=0.5)
    try:
        resp = client.post(
            f"http://127.0.0.1:{discovery.port}/control",
            headers={"Authorization": f"Bearer {discovery.token}"},
            json={"version": 6, "command": "status"},
        )
        if resp.status_code != 200:
            return HexObservedState(True, False, False, "unknown", "unknown")
        data: dict[str, Any] = resp.json()
        capture_state = str((data.get("capture") or {}).get("state", "idle"))
        meeting_state = str((data.get("meeting") or {}).get("state", "idle"))
        recording_active = capture_state == "recording" or meeting_state in {
            "starting",
            "recording",
        }
        return HexObservedState(
            installed=True,
            running=True,
            recording_active=recording_active,
            capture_state=capture_state,
            meeting_state=meeting_state,
        )
    except Exception:
        return HexObservedState(True, False, False, "unknown", "unknown")
    finally:
        if owns_client:
            client.close()


class HexCooperativeCoordinator:
    """Coordinates PHŌNĒ playback with Hex recording state to prevent acoustic feedback.
    In Cooperative mode, polls Hex ONLY when PHŌNĒ is actively speaking or paused by Hex
    (zero polling overhead while PHŌNĒ is idle)."""

    def __init__(
        self,
        mode: HexCoordinationMode = "cooperative",
        discovery_path: Path | None = None,
        status_probe: Callable[[HexDiscoveryInfo], HexObservedState] = query_hex_status,
    ) -> None:
        self.mode = mode
        self._discovery_path = discovery_path
        self._probe = status_probe
        self._last_recording_active = False

    def poll_transition(
        self, phone_phase: str
    ) -> Literal["hex_recording_started", "hex_recording_ended"] | None:
        if self.mode == "standalone":
            return None
        # Zero overhead while idle: only observe Hex while speaking, synthesizing, or paused_by_hex.
        if phone_phase not in {"speaking", "synthesizing", "paused_by_hex"}:
            self._last_recording_active = False
            return None

        discovery = read_hex_discovery(self._discovery_path)
        if discovery is None:
            if self._last_recording_active:
                self._last_recording_active = False
                return "hex_recording_ended"
            return None

        observed = self._probe(discovery)
        if observed.recording_active and not self._last_recording_active:
            self._last_recording_active = True
            return "hex_recording_started"
        if not observed.recording_active and self._last_recording_active:
            self._last_recording_active = False
            return "hex_recording_ended"
        return None
