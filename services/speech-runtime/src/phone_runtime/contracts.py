from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

SchemaVersion = Literal["1.0"]

EventType = Literal[
    "assistant.response",
    "assistant.question",
    "assistant.partial_response",
    "agent.approval_required",
    "agent.task_started",
    "agent.task_completed",
    "agent.task_failed",
    "agent.status_update",
    "system.alert",
    "document.read",
    "notification.read",
    "user.selected_text",
    "speech.test",
]

Priority = Literal["critical", "high", "normal", "low", "deferred"]
ReadingMode = Literal["verbatim", "conversational", "notifications"]
PlaybackMode = Literal["manual", "automatic"]
ListeningMode = Literal["manual", "focused", "subscribed", "notifications", "broadcast"]
Audience = Literal["human_operator", "agent_to_agent", "internal", "unknown"]
InterruptPolicy = Literal["none", "pause_current", "stop_current", "clear_queue"]
PlaybackStateName = Literal[
    "disabled",
    "idle",
    "queued",
    "synthesizing",
    "speaking",
    "paused",
    "paused_by_hex",
    "stopping",
    "muted",
    "error",
]
OverlayStateName = Literal[
    "hidden",
    "idle",
    "capturing",
    "processing",
    "speaking",
    "paused",
    "queued",
    "muted",
    "error",
    "approval_required",
    "model_loading",
    "hex_recording",
]
DeliveryPolicy = Literal[
    "desktop_only",
    "mobile_only",
    "preferred_device",
    "all_authorized",
    "critical_only",
    "do_not_disturb",
]
DevicePlatform = Literal["windows", "macos", "linux", "web", "android", "ios"]
DeviceFormFactor = Literal["desktop", "mobile", "browser"]
OperatingMode = Literal["standalone", "desktop_companion", "ecosystem"]
PushProvider = Literal["none", "apns", "fcm"]

PRIORITY_RANK: dict[Priority, int] = {
    "deferred": 0,
    "low": 1,
    "normal": 2,
    "high": 3,
    "critical": 4,
}


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


class RoutingDirective(BaseModel):
    model_config = ConfigDict(extra="forbid")

    delivery_policy: DeliveryPolicy = "preferred_device"
    target_device_id: str | None = Field(default=None, max_length=64)
    origin_device_id: str | None = Field(default=None, max_length=64)
    dedup_key: str | None = Field(default=None, max_length=128)


class DeviceCapabilities(BaseModel):
    model_config = ConfigDict(extra="forbid")

    local_tts: bool = True
    kokoro_onnx: bool = False
    sherpa_onnx: bool = False
    os_tts_fallback: bool = True
    background_audio: bool = False
    bluetooth_audio: bool = True
    lock_screen_controls: bool = False
    push_notifications: bool = False
    speech_to_text: bool = False


class DeviceRegistrationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: SchemaVersion = "1.0"
    device_id: str = Field(min_length=2, max_length=64, pattern=r"^[a-z0-9._-]+$")
    display_name: str = Field(min_length=1, max_length=80)
    platform: DevicePlatform
    form_factor: DeviceFormFactor
    operating_mode: OperatingMode = "desktop_companion"
    preferred: bool = False
    do_not_disturb: bool = False
    online: bool = True
    push_provider: PushProvider = "none"
    capabilities: DeviceCapabilities = Field(default_factory=DeviceCapabilities)


class DeviceStatePatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    online: bool | None = None
    preferred: bool | None = None
    do_not_disturb: bool | None = None


class DeviceRecord(BaseModel):
    device_id: str
    display_name: str
    platform: DevicePlatform
    form_factor: DeviceFormFactor
    operating_mode: OperatingMode
    preferred: bool
    do_not_disturb: bool
    online: bool
    push_provider: PushProvider
    capabilities: DeviceCapabilities
    registered_at: str


class DeviceClaimRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dedup_key: str = Field(min_length=1, max_length=128)


class MinimalPushPayload(BaseModel):
    """Privacy-safe APNs/FCM wake envelope; never carries confidential speech text."""

    event_id: str
    source_id: str
    event_type: EventType
    priority: Priority
    title: str
    requires_fetch: bool = True


class SpeechEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: SchemaVersion = "1.0"
    event_id: str = Field(
        default_factory=lambda: f"evt_{uuid.uuid4().hex[:12]}",
        min_length=1,
        max_length=128,
    )
    source_id: str = Field(min_length=1, max_length=64, pattern=r"^[a-z0-9._-]+$")
    agent_id: str | None = Field(default=None, max_length=64)
    runtime_id: str | None = Field(default=None, max_length=64)
    session_id: str | None = Field(default=None, max_length=128)
    repository_id: str | None = Field(default=None, max_length=128)
    work_item_id: str | None = Field(default=None, max_length=128)
    event_type: EventType
    audience: Audience = "unknown"
    classification: str = Field(default="internal", max_length=32)
    origin: str | None = Field(default=None, max_length=128)
    dedup_key: str | None = Field(default=None, max_length=128)
    correlation_id: str | None = Field(default=None, max_length=128)
    priority: Priority = "normal"
    text: str = Field(min_length=1, max_length=8000)
    voice_profile_id: str | None = Field(default=None, max_length=64)
    reading_mode: ReadingMode | None = None
    playback_mode: PlaybackMode = "manual"
    interrupt_policy: InterruptPolicy = "none"
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    expires_at: datetime | None = None
    routing: RoutingDirective | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class SynthesizeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=8000)
    voice: str = Field(default="af_heart", min_length=1, max_length=64)
    speed: float = Field(default=1.0, ge=0.5, le=2.0)
    lang: str = Field(default="en-us", min_length=2, max_length=16)


class PlaybackSettingsPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    muted: bool | None = None
    volume: float | None = Field(default=None, ge=0.0, le=1.0)
    speed: float | None = Field(default=None, ge=0.5, le=2.0)
    voice_profile_id: str | None = Field(default=None, max_length=64)
    output_device: str | None = Field(default=None, max_length=128)
    automatic_reading: bool | None = None
    listening_mode: ListeningMode | None = None
    focused_session_id: str | None = Field(default=None, max_length=128)


class ModePatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    listening_mode: ListeningMode
    automatic_reading: bool | None = None
    focused_session_id: str | None = Field(default=None, max_length=128)


class SessionRecord(BaseModel):
    session_id: str
    source_id: str
    agent_id: str | None = None
    runtime_id: str | None = None
    repository_id: str | None = None
    subscribed: bool = False
    focused: bool = False
    muted: bool = False
    last_seen_at: str
    events_seen: int = 0
    events_admitted: int = 0
    events_suppressed: int = 0
    last_suppression_reason: str | None = None
    agentops_linked: bool = False


class VoiceProfile(BaseModel):
    id: str
    display_name: str
    engine: str = "kokoro-onnx"
    voice: str
    language: str = "en-us"
    speed: float = 1.0
    volume: float = 0.9
    announce_source: bool = False
    output_device_id: str | None = None


class QueueItemSummary(BaseModel):
    event_id: str
    source_id: str
    agent_id: str | None = None
    session_id: str | None = None
    event_type: EventType
    audience: Audience = "unknown"
    classification: str = "internal"
    priority: Priority
    voice_profile_id: str
    created_at: str
    char_count: int
    chunk_count: int
    estimated_duration_s: float = 0.0
    admission_reason: str = "manual_request"
    text_preview: str | None = None


class DiagnosticsSnapshot(BaseModel):
    last_synth_ms: float | None = None
    last_cancel_ms: float | None = None
    events_spoken: int = 0
    events_dropped: int = 0
    events_deduplicated: int = 0
    events_suppressed: int = 0
    events_failed: int = 0
    rss_mb: float | None = None
    private_mb: float | None = None
    handle_count: int | None = None
    thread_count: int | None = None
    queued_text_bytes: int = 0
    queued_estimated_duration_s: float = 0.0


class StatusSnapshot(BaseModel):
    version: str
    playback_state: PlaybackStateName
    overlay_state: OverlayStateName
    engine_ready: bool
    engine_name: str
    model_id: str
    model_verified: bool
    active_voice_profile: str
    output_device: str
    muted: bool
    volume: float
    speed: float
    automatic_reading: bool
    listening_mode: ListeningMode = "manual"
    focused_session_id: str | None = None
    subscribed_sessions: list[str] = Field(default_factory=list)
    muted_sessions: list[str] = Field(default_factory=list)
    muted_sources: list[str] = Field(default_factory=list)
    muted_agents: list[str] = Field(default_factory=list)
    queue_depth: int
    active_event: QueueItemSummary | None = None
    diagnostics: DiagnosticsSnapshot


class AdapterCapabilities(BaseModel):
    manual_capture: bool
    automatic_capture: bool
    streaming: bool
    completion_detection: bool
    approval_notifications: bool


class AdapterRecord(BaseModel):
    id: str
    name: str
    kind: str
    status: Literal["connected", "available", "planned", "disconnected"]
    automatic_reading: bool
    capabilities: AdapterCapabilities


class SpeakResponse(BaseModel):
    request_id: str
    event_id: str
    status: Literal["queued", "deduplicated", "filtered", "dropped", "routed_remote"]
    queue_position: int | None = None
    reason: str | None = None
    routed_devices: list[str] = Field(default_factory=list)


class ErrorDetail(BaseModel):
    code: str
    message: str
    request_id: str


class ErrorEnvelope(BaseModel):
    error: ErrorDetail
