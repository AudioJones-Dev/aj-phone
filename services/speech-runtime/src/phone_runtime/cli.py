from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import httpx
import uvicorn

from phone_runtime.api import create_app
from phone_runtime.config import RuntimeConfig
from phone_runtime.models import KOKORO_V1_INT8, ModelManager


def _base_url(cfg: RuntimeConfig) -> str:
    return f"http://{cfg.host}:{cfg.port}"


def _headers(cfg: RuntimeConfig) -> dict[str, str]:
    return {"Authorization": f"Bearer {cfg.admin_token}"}


def _print_result(data: Any, as_json: bool) -> None:
    if as_json:
        print(json.dumps(data, indent=2))
    elif isinstance(data, dict):
        for k, v in data.items():
            print(f"{k}: {v}")
    else:
        print(data)


def _request(
    cfg: RuntimeConfig,
    method: str,
    path: str,
    *,
    json_body: dict[str, Any] | None = None,
) -> dict[str, Any]:
    url = f"{_base_url(cfg)}{path}"
    try:
        with httpx.Client(timeout=30.0) as client:
            resp = client.request(method, url, headers=_headers(cfg), json=json_body)
    except httpx.ConnectError:
        print(
            f"Error: PHŌNĒ speech runtime is not reachable at {_base_url(cfg)}. "
            "Start it with 'ajphone serve'.",
            file=sys.stderr,
        )
        raise SystemExit(1) from None
    if resp.status_code >= 400:
        print(f"Error ({resp.status_code}): {resp.text}", file=sys.stderr)
        raise SystemExit(1)
    return resp.json()


def cmd_doctor(cfg: RuntimeConfig, as_json: bool) -> int:
    models = ModelManager(cfg.model_dir)
    ok_model, model_status = models.verify(KOKORO_V1_INT8)
    gateway_ok = False
    try:
        r = httpx.get(f"{_base_url(cfg)}/health", timeout=1.5)
        gateway_ok = r.status_code == 200
    except Exception:
        gateway_ok = False

    report = {
        "gateway_url": _base_url(cfg),
        "gateway_reachable": gateway_ok,
        "data_dir": str(cfg.data_dir),
        "model_dir": str(cfg.model_dir),
        "kokoro_model_verified": ok_model,
        "kokoro_model_status": model_status,
        "pairing_token_configured": bool(cfg.admin_token),
        "retain_transcripts": cfg.retain_transcripts,
    }
    _print_result(report, as_json)
    return 0 if ok_model else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ajphone",
        description="PHŌNĒ — Local-first speech infrastructure CLI",
    )
    parser.add_argument("--json", action="store_true", dest="as_json", help="Print JSON output")
    sub = parser.add_subparsers(dest="command", required=True)

    p_serve = sub.add_parser("serve", help="Run the local PHŌNĒ speech runtime gateway")
    p_serve.add_argument("--port", type=int, default=None)

    p_speak = sub.add_parser("speak", help="Speak text through PHŌNĒ")
    p_speak.add_argument("text", nargs="?", default=None)
    p_speak.add_argument("--stdin", action="store_true", help="Read text from stdin")
    p_speak.add_argument("--voice", default=None, help="Voice profile ID")
    p_speak.add_argument("--source", default="ajphone-cli")
    p_speak.add_argument("--agent", default=None)
    p_speak.add_argument(
        "--priority",
        choices=["critical", "high", "normal", "low", "deferred"],
        default="normal",
    )
    p_speak.add_argument(
        "--mode",
        choices=["verbatim", "conversational", "notifications"],
        default="conversational",
    )
    p_speak.add_argument(
        "--out-wav",
        default=None,
        help="Synthesize directly to a local WAV file without playing on speakers",
    )

    sub.add_parser("pause", help="Pause current speech")
    sub.add_parser("resume", help="Resume paused speech")
    sub.add_parser("stop", help="Stop speech immediately")
    sub.add_parser("skip", help="Skip current utterance")

    p_mute = sub.add_parser("mute", help="Mute or unmute playback")
    p_mute.add_argument("--off", action="store_true", help="Unmute instead of muting")

    sub.add_parser("voices", help="List available voices and profiles")

    p_models = sub.add_parser("models", help="Inspect or download local models")
    p_models.add_argument(
        "--download",
        action="store_true",
        help="Explicitly download and verify Kokoro-82M v1.0 INT8 model",
    )

    sub.add_parser("queue", help="Inspect current speech queue")
    sub.add_parser("status", help="Show live PHŌNĒ status")
    sub.add_parser("doctor", help="Run local diagnostics")
    sub.add_parser("token", help="Print local pairing token for configuring desktop UI or SDK")
    sub.add_parser("mcp", help="Run local PHŌNĒ MCP server over stdio")
    sub.add_parser("native-host", help="Run Chromium/Edge Native Messaging host over stdio")
    p_ingest = sub.add_parser(
        "ingest", help="Ingest an agent hook/event JSON payload from stdin (Claude, Codex, ONTOS)"
    )
    p_ingest.add_argument(
        "--adapter",
        choices=["claude-hook", "codex-hook", "codex-jsonl", "ontos"],
        required=True,
    )
    p_ingest.add_argument(
        "--hook-safe",
        action="store_true",
        help="Fail open (exit 0 silently) if PHŌNĒ gateway is offline so agent hooks are never disrupted",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    cfg = RuntimeConfig.from_env()

    if args.command == "serve":
        if args.port is not None:
            cfg.port = args.port
        app = create_app(cfg)
        uvicorn.run(app, host=cfg.host, port=cfg.port, log_level="info", access_log=False)
        return 0

    if args.command == "doctor":
        return cmd_doctor(cfg, args.as_json)

    if args.command == "token":
        _print_result({"endpoint": _base_url(cfg), "token": cfg.admin_token}, args.as_json)
        return 0

    if args.command == "native-host":
        from phone_runtime.native_messaging import run_native_host_stdio

        return run_native_host_stdio(cfg)

    if args.command == "ingest":
        from phone_runtime.adapters import (
            adapt_claude_stop_hook,
            adapt_codex_app_server_message,
            adapt_codex_stop_hook,
            adapt_ecosystem_event,
        )

        raw = sys.stdin.read().strip()
        if not raw:
            if not args.hook_safe:
                _print_result({"ingested": 0}, args.as_json)
            return 0
        lines = [ln for ln in raw.splitlines() if ln.strip()] if args.adapter == "codex-jsonl" else [raw]
        results = []
        try:
            for line in lines:
                payload = json.loads(line)
                if args.adapter == "claude-hook":
                    ev = adapt_claude_stop_hook(payload)
                elif args.adapter == "codex-hook":
                    ev = adapt_codex_stop_hook(payload)
                elif args.adapter == "codex-jsonl":
                    ev = adapt_codex_app_server_message(payload)
                else:
                    ev = adapt_ecosystem_event(payload)
                if ev is not None:
                    results.append(
                        _request(cfg, "POST", "/v1/speak", json_body=ev.model_dump(mode="json"))
                    )
        except (httpx.ConnectError, httpx.TimeoutException, json.JSONDecodeError, ValueError):
            if args.hook_safe:
                return 0
            raise
        if not args.hook_safe:
            _print_result({"ingested": len(results), "results": results}, args.as_json)
        return 0

    if args.command == "mcp":
        from phone_runtime.audio import SoundDeviceAudioPlayer
        from phone_runtime.coordinator import SpeechCoordinator
        from phone_runtime.engine import KokoroOnnxEngine
        from phone_runtime.mcp_server import PhoneMcpServer
        from phone_runtime.policy import PolicyEngine, TokenPolicy

        mm = ModelManager(cfg.model_dir)
        pol = PolicyEngine(cfg.admin_token, cfg.rate_limit_per_minute)
        mcp_policy = TokenPolicy(
            token=cfg.admin_token,
            client_id="local-mcp",
            scopes=frozenset({"read", "speak", "control"}),
            max_priority="high",
            allow_interrupt=False,
        )
        coord = SpeechCoordinator(cfg, KokoroOnnxEngine(mm), SoundDeviceAudioPlayer(), mm, pol)
        coord.start()
        try:
            return PhoneMcpServer(coord, mcp_policy).serve_stdio()
        finally:
            coord.stop_service()

    if args.command == "models" and args.download:
        mm = ModelManager(cfg.model_dir)
        model_path, voices_path = mm.download(KOKORO_V1_INT8)
        _print_result(
            {"downloaded": True, "model": str(model_path), "voices": str(voices_path)},
            args.as_json,
        )
        return 0

    if args.command == "speak":
        text = sys.stdin.read().strip() if args.stdin else (args.text or "").strip()
        if not text:
            print("Error: Provide text argument or --stdin.", file=sys.stderr)
            return 2
        if args.out_wav:
            with httpx.Client(timeout=60.0) as client:
                resp = client.post(
                    f"{_base_url(cfg)}/v1/synthesize",
                    headers=_headers(cfg),
                    json={"text": text, "voice": args.voice or "af_heart"},
                )
            if resp.status_code >= 400:
                print(f"Error ({resp.status_code}): {resp.text}", file=sys.stderr)
                return 1
            out_path = Path(args.out_wav)
            out_path.write_bytes(resp.content)
            _print_result(
                {
                    "wav": str(out_path),
                    "bytes": len(resp.content),
                    "synth_ms": resp.headers.get("X-Phone-Synth-Ms"),
                    "duration_s": resp.headers.get("X-Phone-Duration-S"),
                },
                args.as_json,
            )
            return 0
        payload = {
            "schema_version": "1.0",
            "source_id": args.source,
            "agent_id": args.agent,
            "event_type": "speech.test" if args.source == "ajphone-cli" else "assistant.response",
            "priority": args.priority,
            "text": text,
            "voice_profile_id": args.voice,
            "reading_mode": args.mode,
            "playback_mode": "manual",
        }
        _print_result(_request(cfg, "POST", "/v1/speak", json_body=payload), args.as_json)
        return 0

    if args.command in {"pause", "resume", "stop", "skip"}:
        _print_result(_request(cfg, "POST", f"/v1/playback/{args.command}"), args.as_json)
        return 0

    if args.command == "mute":
        _print_result(
            _request(cfg, "POST", "/v1/playback/settings", json_body={"muted": not args.off}),
            args.as_json,
        )
        return 0

    if args.command in {"voices", "models", "queue", "status"}:
        _print_result(_request(cfg, "GET", f"/v1/{args.command}"), args.as_json)
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
