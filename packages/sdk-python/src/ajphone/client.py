from __future__ import annotations

import ipaddress
import json
import os
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx


class PhoneApiError(Exception):
    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        request_id: str | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.request_id = request_id


def assert_safe_endpoint(endpoint: str, *, allow_insecure_lan: bool = False) -> str:
    parsed = urlparse(endpoint)
    host = (parsed.hostname or "").lower()
    if parsed.scheme == "https":
        return endpoint.rstrip("/")
    if parsed.scheme == "http":
        if host in {"127.0.0.1", "localhost", "::1"}:
            return endpoint.rstrip("/")
        if allow_insecure_lan and host:
            try:
                ip = ipaddress.ip_address(host)
                tailscale = ipaddress.ip_network("100.64.0.0/10")
                if ip.is_private or (isinstance(ip, ipaddress.IPv4Address) and ip in tailscale):
                    return endpoint.rstrip("/")
            except ValueError:
                pass
    raise ValueError(f"Refusing insecure non-loopback PHŌNĒ endpoint '{endpoint}'. Use HTTPS or loopback.")


def _discover_local_token() -> str:
    if env_tok := os.environ.get("PHONE_TOKEN", "").strip():
        return env_tok
    if data_override := os.environ.get("PHONE_DATA_DIR"):
        path = Path(data_override) / "local-pairing.json"
    elif os.name == "nt":
        appdata = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        path = Path(appdata) / "aj-phone" / "local-pairing.json"
    else:
        path = Path.home() / ".config" / "aj-phone" / "local-pairing.json"
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return str(data.get("token", "")).strip()
        except (OSError, json.JSONDecodeError):
            pass
    return ""


class PhoneClient:
    """Typed Python client for the PHŌNĒ local/cross-device speech gateway."""

    def __init__(
        self,
        endpoint: str | None = None,
        token: str | None = None,
        *,
        timeout: float = 15.0,
        allow_insecure_lan: bool = False,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        raw_endpoint = endpoint or f"http://127.0.0.1:{os.environ.get('PHONE_PORT', '7865')}"
        self.endpoint = assert_safe_endpoint(raw_endpoint, allow_insecure_lan=allow_insecure_lan)
        self.token = token if token is not None else _discover_local_token()
        self._client = httpx.Client(timeout=timeout, transport=transport)

    def __enter__(self) -> PhoneClient:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"}

    def _request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        auth: bool = True,
    ) -> dict[str, Any]:
        headers = self._headers() if auth else {}
        resp = self._client.request(method, f"{self.endpoint}{path}", headers=headers, json=json_body)
        if resp.status_code >= 400:
            code = f"HTTP_{resp.status_code}"
            msg = resp.text
            req_id = None
            try:
                err = resp.json().get("error") or {}
                code = err.get("code", code)
                msg = err.get("message", msg)
                req_id = err.get("request_id")
            except Exception:
                pass
            raise PhoneApiError(resp.status_code, code, msg, req_id)
        return resp.json()

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/health", auth=False)

    def speak(
        self,
        text: str,
        *,
        source_id: str = "ajphone-python-sdk",
        agent_id: str | None = None,
        session_id: str | None = None,
        event_type: str = "assistant.response",
        priority: str = "normal",
        voice_profile_id: str | None = None,
        reading_mode: str | None = None,
        playback_mode: str = "manual",
        interrupt_policy: str = "none",
        routing: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "schema_version": "1.0",
            "source_id": source_id,
            "agent_id": agent_id,
            "session_id": session_id,
            "event_type": event_type,
            "priority": priority,
            "text": text,
            "voice_profile_id": voice_profile_id,
            "reading_mode": reading_mode,
            "playback_mode": playback_mode,
            "interrupt_policy": interrupt_policy,
            "routing": routing,
            "metadata": metadata or {},
        }
        return self._request("POST", "/v1/speak", json_body=payload)

    def synthesize(self, text: str, *, voice: str = "af_heart", speed: float = 1.0) -> bytes:
        resp = self._client.post(
            f"{self.endpoint}/v1/synthesize",
            headers=self._headers(),
            json={"text": text, "voice": voice, "speed": speed},
        )
        if resp.status_code >= 400:
            raise PhoneApiError(resp.status_code, f"HTTP_{resp.status_code}", resp.text)
        return resp.content

    def pause(self) -> dict[str, Any]:
        return self._request("POST", "/v1/playback/pause")

    def resume(self) -> dict[str, Any]:
        return self._request("POST", "/v1/playback/resume")

    def stop(self) -> dict[str, Any]:
        return self._request("POST", "/v1/playback/stop")

    def skip(self) -> dict[str, Any]:
        return self._request("POST", "/v1/playback/skip")

    def status(self) -> dict[str, Any]:
        return self._request("GET", "/v1/status")

    def voices(self) -> dict[str, Any]:
        return self._request("GET", "/v1/voices")

    def queue(self) -> dict[str, Any]:
        return self._request("GET", "/v1/queue")

    def list_devices(self) -> dict[str, Any]:
        return self._request("GET", "/v1/devices")

    def register_device(self, registration: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/v1/devices/register", json_body=registration)

    def claim_event(self, device_id: str, dedup_key: str) -> dict[str, Any]:
        return self._request("POST", f"/v1/devices/{device_id}/claim", json_body={"dedup_key": dedup_key})

    def revoke_device(self, device_id: str) -> dict[str, Any]:
        return self._request("DELETE", f"/v1/devices/{device_id}")
