from __future__ import annotations

import base64
import json
import sys
from typing import Any, TextIO

import httpx

from phone_runtime import __version__
from phone_runtime.config import RuntimeConfig
from phone_runtime.contracts import SpeechEvent
from phone_runtime.coordinator import SpeechCoordinator
from phone_runtime.policy import PolicyError, TokenPolicy

MCP_PROTOCOL_VERSION = "2024-11-05"

MCP_TOOLS: list[dict[str, Any]] = [
    {
        "name": "phone_speak",
        "description": (
            "Enqueue text for local offline speech synthesis through PHŌNĒ (never executes commands)."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["text"],
            "properties": {
                "text": {"type": "string", "minLength": 1, "maxLength": 8000},
                "source_id": {"type": "string", "default": "mcp-agent"},
                "agent_id": {"type": "string"},
                "event_type": {"type": "string", "default": "assistant.response"},
                "priority": {
                    "type": "string",
                    "enum": ["critical", "high", "normal", "low", "deferred"],
                    "default": "normal",
                },
                "voice_profile_id": {"type": "string"},
                "reading_mode": {
                    "type": "string",
                    "enum": ["verbatim", "conversational", "notifications"],
                    "default": "conversational",
                },
            },
        },
    },
    {
        "name": "phone_synthesize",
        "description": "Synthesize speech to base64 WAV without playing on local speakers.",
        "inputSchema": {
            "type": "object",
            "required": ["text"],
            "properties": {
                "text": {"type": "string", "minLength": 1, "maxLength": 8000},
                "voice": {"type": "string", "default": "af_heart"},
                "speed": {"type": "number", "default": 1.0},
            },
        },
    },
    {
        "name": "phone_pause",
        "description": "Pause active PHŌNĒ speech playback.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "phone_resume",
        "description": "Resume paused PHŌNĒ speech playback.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "phone_stop",
        "description": "Immediately stop active PHŌNĒ speech playback.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "phone_skip",
        "description": "Skip current utterance and move to the next queued item.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "phone_get_voices",
        "description": "List installed local voices and configured voice profiles.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "phone_get_status",
        "description": "Return PHŌNĒ operational status and non-sensitive diagnostics.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "phone_get_queue",
        "description": "Inspect current speech queue metadata (private text previews disabled by default).",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


class PhoneMcpServer:
    """Local MCP server routing all 9 mandated tools strictly through PolicyEngine + SpeechCoordinator.
    Agents never receive microphone, shell, OS command, or filesystem access."""

    def __init__(self, coordinator: SpeechCoordinator, token_policy: TokenPolicy) -> None:
        self._coordinator = coordinator
        self._policy = token_policy

    def handle_jsonrpc(self, req: dict[str, Any]) -> dict[str, Any] | None:
        req_id = req.get("id")
        method = req.get("method")
        params = req.get("params") or {}

        if method == "notifications/initialized":
            return None

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": MCP_PROTOCOL_VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "aj-phone-mcp", "version": __version__},
                },
            }

        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS}}

        if method == "tools/call":
            tool_name = str(params.get("name", ""))
            args = params.get("arguments") or {}
            try:
                result_payload = self._call_tool(tool_name, args)
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": json.dumps(result_payload)}],
                        "isError": False,
                    },
                }
            except PolicyError as exc:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [
                            {"type": "text", "text": json.dumps({"code": exc.code, "message": exc.message})}
                        ],
                        "isError": True,
                    },
                }
            except Exception as exc:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": json.dumps({"error": str(exc)})}],
                        "isError": True,
                    },
                }

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }

    def _call_tool(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name == "phone_speak":
            ev = SpeechEvent(
                schema_version="1.0",
                source_id=str(args.get("source_id", "mcp-agent")),
                agent_id=args.get("agent_id"),
                event_type=args.get("event_type", "assistant.response"),
                priority=args.get("priority", "normal"),
                text=str(args.get("text", "")),
                voice_profile_id=args.get("voice_profile_id"),
                reading_mode=args.get("reading_mode", "conversational"),
                playback_mode="manual",
            )
            return self._coordinator.submit_event(self._policy, ev).model_dump()

        if name == "phone_synthesize":
            out = self._coordinator.synthesize_only(
                text=str(args.get("text", "")),
                voice=str(args.get("voice", "af_heart")),
                speed=float(args.get("speed", 1.0)),
            )
            wav_bytes = out.to_wav_bytes()
            return {
                "sample_rate": out.sample_rate,
                "duration_seconds": out.duration_seconds,
                "synth_ms": out.synth_ms,
                "wav_bytes_length": len(wav_bytes),
                "audio_wav_base64": base64.b64encode(wav_bytes).decode("ascii"),
            }

        if name == "phone_pause":
            return self._coordinator.pause().model_dump()
        if name == "phone_resume":
            return self._coordinator.resume().model_dump()
        if name == "phone_stop":
            return self._coordinator.stop().model_dump()
        if name == "phone_skip":
            return self._coordinator.skip().model_dump()
        if name == "phone_get_voices":
            return {
                "engine": self._coordinator.engine.name,
                "voices": self._coordinator.engine.list_voices(),
                "profiles": [p.model_dump() for p in self._coordinator.voice_profiles.values()],
            }
        if name == "phone_get_status":
            return self._coordinator.get_status().model_dump()
        if name == "phone_get_queue":
            return self._coordinator.get_queue()

        raise ValueError(f"Unknown MCP tool: {name}")

    def serve_stdio(self, stdin: TextIO | None = None, stdout: TextIO | None = None) -> int:
        inp = stdin or sys.stdin
        out = stdout or sys.stdout
        for line in inp:
            stripped = line.strip()
            if not stripped:
                continue
            try:
                req = json.loads(stripped)
            except json.JSONDecodeError:
                continue
            resp = self.handle_jsonrpc(req)
            if resp is not None:
                out.write(json.dumps(resp) + "\n")
                out.flush()
        return 0


class GatewayMcpServer(PhoneMcpServer):
    """Thin-client MCP server forwarding all 9 tools to the running local PHŌNĒ gateway.
    Satisfies AGENTS.md #1 (never instantiates a duplicate speech engine or audio player)."""

    def __init__(
        self,
        config: RuntimeConfig,
        *,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._config = config
        self._base_url = f"http://{config.host}:{config.port}"
        self._headers = {"Authorization": f"Bearer {config.admin_token}"}
        self._http_client = http_client

    def _gateway_request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        timeout: float = 30.0,
    ) -> httpx.Response:
        url = f"{self._base_url}{path}"
        if self._http_client is not None:
            resp = self._http_client.request(method, url, headers=self._headers, json=json_body)
        else:
            with httpx.Client(timeout=timeout) as client:
                resp = client.request(method, url, headers=self._headers, json=json_body)
        if resp.status_code >= 400:
            code = f"HTTP_{resp.status_code}"
            msg = resp.text
            try:
                detail = resp.json().get("detail")
                if isinstance(detail, dict):
                    code = str(detail.get("code", code))
                    msg = str(detail.get("message", msg))
                elif isinstance(detail, str):
                    msg = detail
            except ValueError:
                pass
            raise PolicyError(resp.status_code, code, msg)
        return resp

    def _call_tool(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name == "phone_speak":
            ev = SpeechEvent(
                schema_version="1.0",
                source_id=str(args.get("source_id", "mcp-agent")),
                agent_id=args.get("agent_id"),
                event_type=args.get("event_type", "assistant.response"),
                priority=args.get("priority", "normal"),
                text=str(args.get("text", "")),
                voice_profile_id=args.get("voice_profile_id"),
                reading_mode=args.get("reading_mode", "conversational"),
                playback_mode="manual",
            )
            return self._gateway_request("POST", "/v1/speak", json_body=ev.model_dump(mode="json")).json()

        if name == "phone_synthesize":
            resp = self._gateway_request(
                "POST",
                "/v1/synthesize",
                json_body={
                    "text": str(args.get("text", "")),
                    "voice": str(args.get("voice", "af_heart")),
                    "speed": float(args.get("speed", 1.0)),
                },
                timeout=60.0,
            )
            wav_bytes = resp.content
            return {
                "sample_rate": int(resp.headers.get("X-Phone-Sample-Rate", "24000")),
                "duration_seconds": float(resp.headers.get("X-Phone-Duration-S", "0.0")),
                "synth_ms": float(resp.headers.get("X-Phone-Synth-Ms", "0.0")),
                "wav_bytes_length": len(wav_bytes),
                "audio_wav_base64": base64.b64encode(wav_bytes).decode("ascii"),
            }

        if name == "phone_pause":
            return self._gateway_request("POST", "/v1/playback/pause").json()
        if name == "phone_resume":
            return self._gateway_request("POST", "/v1/playback/resume").json()
        if name == "phone_stop":
            return self._gateway_request("POST", "/v1/playback/stop").json()
        if name == "phone_skip":
            return self._gateway_request("POST", "/v1/playback/skip").json()
        if name == "phone_get_voices":
            return self._gateway_request("GET", "/v1/voices").json()
        if name == "phone_get_status":
            return self._gateway_request("GET", "/v1/status").json()
        if name == "phone_get_queue":
            return self._gateway_request("GET", "/v1/queue").json()

        raise ValueError(f"Unknown MCP tool: {name}")
