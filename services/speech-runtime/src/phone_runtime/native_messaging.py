from __future__ import annotations

import json
import struct
import sys
from typing import Any, BinaryIO

import httpx

from phone_runtime.config import RuntimeConfig

NATIVE_HOST_NAME = "com.ajdigital.phone"
MAX_NATIVE_MESSAGE_BYTES = 64 * 1024


def read_native_message(stream: BinaryIO) -> dict[str, Any] | None:
    """Reads one Chrome/Edge Native Messaging frame (4-byte LE length + UTF-8 JSON)."""
    raw_len = stream.read(4)
    if not raw_len:
        return None
    if len(raw_len) < 4:
        raise ValueError("Truncated Native Messaging length prefix.")
    length = struct.unpack("<I", raw_len)[0]
    if length == 0 or length > MAX_NATIVE_MESSAGE_BYTES:
        raise ValueError(f"Native Messaging frame length {length} outside allowed bounds.")
    payload = stream.read(length)
    if len(payload) != length:
        raise ValueError("Truncated Native Messaging payload.")
    decoded = json.loads(payload.decode("utf-8"))
    if not isinstance(decoded, dict):
        raise ValueError("Native Messaging payload must be a JSON object.")
    return decoded


def write_native_message(stream: BinaryIO, message: dict[str, Any]) -> None:
    encoded = json.dumps(message, separators=(",", ":")).encode("utf-8")
    stream.write(struct.pack("<I", len(encoded)))
    stream.write(encoded)
    stream.flush()


def dispatch_native_message(
    message: dict[str, Any],
    cfg: RuntimeConfig,
    http_client: httpx.Client | None = None,
) -> dict[str, Any]:
    """Routes a browser-extension Native Messaging frame to the authenticated loopback gateway."""
    base = f"http://{cfg.host}:{cfg.port}"
    headers = {"Authorization": f"Bearer {cfg.admin_token}"}
    msg_type = message.get("type")
    owns_client = http_client is None
    client = http_client or httpx.Client(timeout=10.0)
    try:
        if msg_type == "speak":
            event = message.get("event")
            if not isinstance(event, dict):
                return {"ok": False, "error": "missing_event"}
            r = client.post(f"{base}/v1/speak", headers=headers, json=event)
            return {"ok": r.status_code < 400, "status": r.status_code, "data": r.json()}

        if msg_type == "control":
            action = message.get("action")
            if action not in {"pause", "resume", "stop", "skip"}:
                return {"ok": False, "error": "unsupported_control_action"}
            r = client.post(f"{base}/v1/playback/{action}", headers=headers)
            return {"ok": r.status_code < 400, "status": r.status_code, "data": r.json()}

        if msg_type == "status":
            r = client.get(f"{base}/v1/status", headers=headers)
            return {"ok": r.status_code < 400, "status": r.status_code, "data": r.json()}

        return {"ok": False, "error": f"unknown_message_type:{msg_type}"}
    except httpx.ConnectError:
        return {"ok": False, "error": "desktop_service_unavailable"}
    finally:
        if owns_client:
            client.close()


def build_native_host_manifest(executable_path: str, allowed_extension_id: str) -> dict[str, Any]:
    return {
        "name": NATIVE_HOST_NAME,
        "description": "PHŌNĒ local speech gateway native messaging host",
        "path": executable_path,
        "type": "stdio",
        "allowed_origins": [f"chrome-extension://{allowed_extension_id}/"],
    }


def run_native_host_stdio(cfg: RuntimeConfig) -> int:
    stdin = sys.stdin.buffer
    stdout = sys.stdout.buffer
    with httpx.Client(timeout=10.0) as client:
        while True:
            try:
                msg = read_native_message(stdin)
            except ValueError as exc:
                write_native_message(stdout, {"ok": False, "error": str(exc)})
                return 1
            if msg is None:
                return 0
            reply = dispatch_native_message(msg, cfg, http_client=client)
            write_native_message(stdout, reply)
