from __future__ import annotations

import asyncio
import os
import signal
import threading
import uuid
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Query, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from phone_runtime import __version__
from phone_runtime.audio import AudioPlayer, SoundDeviceAudioPlayer
from phone_runtime.config import RuntimeConfig
from phone_runtime.contracts import (
    DeviceClaimRequest,
    DeviceRegistrationRequest,
    DeviceStatePatch,
    ErrorDetail,
    ErrorEnvelope,
    ModePatch,
    PlaybackSettingsPatch,
    SpeakResponse,
    SpeechEvent,
    StatusSnapshot,
    SynthesizeRequest,
)
from phone_runtime.coordinator import DEFAULT_ADAPTERS, SpeechCoordinator
from phone_runtime.engine import KokoroOnnxEngine, SpeechEngine
from phone_runtime.models import ModelManager
from phone_runtime.policy import PolicyEngine, PolicyError, TokenPolicy


def _extract_bearer(authorization: str | None) -> str | None:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip()
    return None


def _error_response(status_code: int, code: str, message: str) -> JSONResponse:
    req_id = f"req_{uuid.uuid4().hex[:12]}"
    body = ErrorEnvelope(error=ErrorDetail(code=code, message=message, request_id=req_id))
    return JSONResponse(status_code=status_code, content=body.model_dump())


def create_app(
    config: RuntimeConfig | None = None,
    *,
    engine: SpeechEngine | None = None,
    audio: AudioPlayer | None = None,
    policy: PolicyEngine | None = None,
) -> FastAPI:
    cfg = config or RuntimeConfig.from_env()
    model_manager = ModelManager(cfg.model_dir)
    eng = engine or KokoroOnnxEngine(
        model_manager,
        intra_threads=cfg.onnx_intra_threads,
        inter_threads=cfg.onnx_inter_threads,
    )
    aud = audio or SoundDeviceAudioPlayer()
    pol = policy or PolicyEngine(
        admin_token=cfg.admin_token,
        rate_limit_per_minute=cfg.rate_limit_per_minute,
    )
    coordinator = SpeechCoordinator(
        config=cfg,
        engine=eng,
        audio=aud,
        model_manager=model_manager,
        policy=pol,
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        coordinator.start(asyncio.get_running_loop())
        try:
            yield
        finally:
            coordinator.stop_service()

    app = FastAPI(
        title="PHŌNĒ Local Speech Gateway",
        version=__version__,
        description="Local-first text-to-speech infrastructure API (AJ Digital LLC)",
        lifespan=lifespan,
    )
    app.state.coordinator = coordinator
    app.state.config = cfg

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(cfg.allowed_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def security_guard_middleware(request: Request, call_next):
        # 1. DNS rebinding protection: validate Host header strictly to loopback.
        host_header = (request.headers.get("host") or "").split(":")[0].lower()
        if host_header and host_header not in {"127.0.0.1", "localhost", "[::1]", "testserver"}:
            return _error_response(403, "INVALID_HOST", "Non-loopback Host header rejected.")

        # 2. Browser Origin protection: reject arbitrary web origins.
        origin = request.headers.get("origin")
        if origin and origin not in cfg.allowed_origins:
            return _error_response(403, "UNAUTHORIZED_ORIGIN", f"Origin '{origin}' is not permitted.")

        # 3. Request body size limit.
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                if int(content_length) > cfg.max_body_bytes:
                    return _error_response(
                        413,
                        "PAYLOAD_TOO_LARGE",
                        f"Request exceeds maximum size of {cfg.max_body_bytes} bytes.",
                    )
            except ValueError:
                return _error_response(400, "INVALID_CONTENT_LENGTH", "Malformed Content-Length.")
        elif request.method in {"POST", "PUT", "PATCH"}:
            raw = await request.body()
            if len(raw) > cfg.max_body_bytes:
                return _error_response(
                    413,
                    "PAYLOAD_TOO_LARGE",
                    f"Request exceeds maximum size of {cfg.max_body_bytes} bytes.",
                )

        return await call_next(request)

    @app.exception_handler(PolicyError)
    async def _handle_policy_error(_request: Request, exc: PolicyError):
        return _error_response(exc.status_code, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def _handle_validation_error(_request: Request, exc: RequestValidationError):
        return _error_response(422, "VALIDATION_ERROR", str(exc.errors()[0].get("msg", "Invalid payload")))

    @app.exception_handler(HTTPException)
    async def _handle_http_error(_request: Request, exc: HTTPException):
        return _error_response(exc.status_code, "HTTP_ERROR", str(exc.detail))

    def _auth(authorization: str | None, scope: str) -> TokenPolicy:
        return pol.authenticate(_extract_bearer(authorization), scope)

    @app.get("/health")
    async def health() -> dict[str, Any]:
        eng_health = coordinator.engine.health_check()
        return {
            "status": "ok",
            "version": __version__,
            "engine_ready": eng_health.ready,
            "engine_name": eng_health.engine_name,
        }

    @app.post("/v1/speak", response_model=SpeakResponse)
    async def speak(
        event: SpeechEvent,
        authorization: str | None = Header(default=None),
    ) -> SpeakResponse:
        tok = _auth(authorization, "speak")
        return coordinator.submit_event(tok, event)

    @app.post("/v1/synthesize")
    async def synthesize(
        req: SynthesizeRequest,
        authorization: str | None = Header(default=None),
    ) -> Response:
        _auth(authorization, "speak")
        request_id = f"req_{uuid.uuid4().hex[:12]}"
        try:
            out = await asyncio.to_thread(
                coordinator.synthesize_only, req.text, req.voice, req.speed, req.lang
            )
        except Exception as exc:
            return _error_response(503, "ENGINE_UNAVAILABLE", str(exc))
        wav = out.to_wav_bytes()
        return Response(
            content=wav,
            media_type="audio/wav",
            headers={
                "X-Phone-Request-Id": request_id,
                "X-Phone-Synth-Ms": str(out.synth_ms),
                "X-Phone-Duration-S": str(out.duration_seconds),
                "X-Phone-Sample-Rate": str(out.sample_rate),
            },
        )

    @app.post("/v1/playback/pause", response_model=StatusSnapshot)
    async def pause(authorization: str | None = Header(default=None)) -> StatusSnapshot:
        _auth(authorization, "control")
        return coordinator.pause()

    @app.post("/v1/playback/resume", response_model=StatusSnapshot)
    async def resume(authorization: str | None = Header(default=None)) -> StatusSnapshot:
        _auth(authorization, "control")
        return coordinator.resume()

    @app.post("/v1/playback/stop", response_model=StatusSnapshot)
    async def stop(
        clear: bool = Query(default=False),
        authorization: str | None = Header(default=None),
    ) -> StatusSnapshot:
        _auth(authorization, "control")
        if clear:
            status_snap, _ = coordinator.stop_and_clear()
            return status_snap
        return coordinator.stop()

    @app.post("/v1/playback/stop-and-clear")
    async def stop_and_clear(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        _auth(authorization, "control")
        status_snap, cleared = coordinator.stop_and_clear()
        return {"cleared": cleared, "status": status_snap.model_dump()}

    @app.post("/v1/playback/skip", response_model=StatusSnapshot)
    async def skip(authorization: str | None = Header(default=None)) -> StatusSnapshot:
        _auth(authorization, "control")
        return coordinator.skip()

    @app.post("/v1/playback/settings", response_model=StatusSnapshot)
    async def update_playback_settings(
        patch: PlaybackSettingsPatch,
        authorization: str | None = Header(default=None),
    ) -> StatusSnapshot:
        _auth(authorization, "control")
        return coordinator.update_settings(patch)

    @app.post("/v1/mode", response_model=StatusSnapshot)
    async def set_mode(
        patch: ModePatch,
        authorization: str | None = Header(default=None),
    ) -> StatusSnapshot:
        _auth(authorization, "control")
        return coordinator.set_mode(
            patch.listening_mode,
            automatic_reading=patch.automatic_reading,
            focused_session_id=patch.focused_session_id,
        )

    @app.get("/v1/sessions")
    async def list_sessions(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        _auth(authorization, "read")
        return coordinator.list_sessions()

    @app.post("/v1/sessions/{session_id}/subscribe", response_model=StatusSnapshot)
    async def subscribe_session(
        session_id: str,
        authorization: str | None = Header(default=None),
    ) -> StatusSnapshot:
        _auth(authorization, "control")
        return coordinator.subscribe_session(session_id)

    @app.post("/v1/sessions/{session_id}/unsubscribe", response_model=StatusSnapshot)
    async def unsubscribe_session(
        session_id: str,
        authorization: str | None = Header(default=None),
    ) -> StatusSnapshot:
        _auth(authorization, "control")
        return coordinator.unsubscribe_session(session_id)

    @app.post("/v1/sessions/{session_id}/focus", response_model=StatusSnapshot)
    async def focus_session(
        session_id: str,
        authorization: str | None = Header(default=None),
    ) -> StatusSnapshot:
        _auth(authorization, "control")
        return coordinator.focus_session(session_id)

    @app.post("/v1/sessions/{session_id}/mute", response_model=StatusSnapshot)
    async def mute_session(
        session_id: str,
        muted: bool = Query(default=True),
        authorization: str | None = Header(default=None),
    ) -> StatusSnapshot:
        _auth(authorization, "control")
        return coordinator.mute_session(session_id, muted=muted)

    @app.post("/v1/sources/{source_id}/mute", response_model=StatusSnapshot)
    async def mute_source(
        source_id: str,
        muted: bool = Query(default=True),
        authorization: str | None = Header(default=None),
    ) -> StatusSnapshot:
        _auth(authorization, "control")
        return coordinator.mute_source(source_id, muted=muted)

    @app.post("/v1/agents/{agent_id}/mute", response_model=StatusSnapshot)
    async def mute_agent(
        agent_id: str,
        muted: bool = Query(default=True),
        authorization: str | None = Header(default=None),
    ) -> StatusSnapshot:
        _auth(authorization, "control")
        return coordinator.mute_agent(agent_id, muted=muted)

    @app.post("/v1/runtime/shutdown")
    async def runtime_shutdown(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        _auth(authorization, "admin")
        coordinator.stop_and_clear()
        if os.environ.get("PHONE_DISABLE_PROCESS_EXIT") != "1":

            def _terminate() -> None:
                import time as _time

                _time.sleep(0.15)
                os.kill(os.getpid(), signal.SIGTERM)

            threading.Thread(target=_terminate, daemon=True).start()
        return {"shutting_down": True}

    @app.get("/v1/voices")
    async def list_voices(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        _auth(authorization, "read")
        return {
            "engine": coordinator.engine.name,
            "voices": coordinator.engine.list_voices(),
            "profiles": [p.model_dump() for p in coordinator.voice_profiles.values()],
            "active_profile": coordinator.active_voice_profile,
        }

    @app.get("/v1/models")
    async def list_models(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        _auth(authorization, "read")
        return {
            "model_dir": str(coordinator.model_manager.root),
            "models": coordinator.model_manager.list_models(),
        }

    @app.get("/v1/status", response_model=StatusSnapshot)
    async def status(authorization: str | None = Header(default=None)) -> StatusSnapshot:
        _auth(authorization, "read")
        return coordinator.get_status()

    @app.get("/v1/queue")
    async def get_queue(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        _auth(authorization, "read")
        return coordinator.get_queue()

    @app.delete("/v1/queue/{event_id}")
    async def delete_queue_item(
        event_id: str, authorization: str | None = Header(default=None)
    ) -> dict[str, Any]:
        _auth(authorization, "control")
        removed = coordinator.remove_queued(event_id)
        if not removed:
            raise HTTPException(status_code=404, detail=f"Queue item '{event_id}' not found")
        return {"removed": True, "event_id": event_id}

    @app.delete("/v1/queue")
    async def clear_queue(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        _auth(authorization, "control")
        cleared = coordinator.clear_queue()
        return {"cleared": cleared}

    @app.get("/v1/adapters")
    async def list_adapters(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        _auth(authorization, "read")
        return {"adapters": [a.model_dump() for a in DEFAULT_ADAPTERS]}

    @app.get("/v1/audio/devices")
    async def list_audio_devices(
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        _auth(authorization, "read")
        return {
            "active": coordinator.audio.current_device_name(),
            "devices": coordinator.audio.list_output_devices(),
        }

    @app.get("/v1/devices")
    async def list_registered_devices(
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        _auth(authorization, "read")
        return {"devices": [d.model_dump() for d in coordinator.devices.list_devices()]}

    @app.post("/v1/devices/register")
    async def register_device(
        req: DeviceRegistrationRequest,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        _auth(authorization, "admin")
        record, scoped_token = coordinator.devices.register(req)
        return {"device": record.model_dump(), "token": scoped_token}

    @app.post("/v1/devices/{device_id}/state")
    async def update_device_state(
        device_id: str,
        patch: DeviceStatePatch,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        _auth(authorization, "control")
        updated = coordinator.devices.update_state(device_id, patch)
        if updated is None:
            raise HTTPException(status_code=404, detail=f"Device '{device_id}' not found")
        return {"device": updated.model_dump()}

    @app.post("/v1/devices/{device_id}/claim")
    async def claim_event(
        device_id: str,
        req: DeviceClaimRequest,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        _auth(authorization, "control")
        if coordinator.devices.get(device_id) is None:
            raise HTTPException(status_code=404, detail=f"Device '{device_id}' not found")
        acquired, owner = coordinator.router.claim(req.dedup_key, device_id)
        return {"acquired": acquired, "owner_device_id": owner, "dedup_key": req.dedup_key}

    @app.delete("/v1/devices/{device_id}")
    async def revoke_device(
        device_id: str,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        _auth(authorization, "admin")
        revoked = coordinator.devices.revoke(device_id)
        if not revoked:
            raise HTTPException(
                status_code=404, detail=f"Device '{device_id}' not found or cannot be revoked"
            )
        return {"revoked": True, "device_id": device_id}

    @app.websocket("/v1/events")
    async def events_ws(websocket: WebSocket):
        token = websocket.query_params.get("token") or _extract_bearer(websocket.headers.get("authorization"))
        origin = websocket.headers.get("origin")
        if origin and origin not in cfg.allowed_origins:
            await websocket.close(code=4403)
            return
        try:
            pol.authenticate(token, "read")
        except PolicyError:
            await websocket.close(code=4401)
            return
        await websocket.accept()
        sub = coordinator.subscribe_events()
        try:
            await websocket.send_json({"type": "snapshot", "status": coordinator.get_status().model_dump()})
            while True:
                msg = await sub.get()
                await websocket.send_json(msg)
        except WebSocketDisconnect:
            pass
        finally:
            coordinator.unsubscribe_events(sub)

    return app
