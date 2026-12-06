from __future__ import annotations

import hashlib
import secrets
import time
from dataclasses import dataclass

from phone_runtime.contracts import (
    DeliveryPolicy,
    DeviceCapabilities,
    DeviceRecord,
    DeviceRegistrationRequest,
    DeviceStatePatch,
    MinimalPushPayload,
    SpeechEvent,
    utc_now_iso,
)
from phone_runtime.policy import PolicyEngine, TokenPolicy

LOCAL_DESKTOP_DEVICE_ID = "local-desktop"


@dataclass(frozen=True)
class RouteDecision:
    policy: DeliveryPolicy
    dedup_key: str
    target_devices: tuple[str, ...]
    play_locally: bool
    suppressed_reason: str | None = None


def compute_dedup_key(event: SpeechEvent, cleaned_text: str) -> str:
    if event.routing and event.routing.dedup_key:
        return event.routing.dedup_key
    raw = f"{event.source_id}|{event.session_id or ''}|{cleaned_text}".encode()
    return hashlib.sha256(raw).hexdigest()[:32]


def build_minimal_push_payload(event: SpeechEvent) -> MinimalPushPayload:
    """Builds a privacy-safe APNs/FCM notification without confidential text."""
    source_label = (event.agent_id or event.source_id).upper()
    if event.event_type == "agent.approval_required":
        title = f"{source_label} · Approval required"
    elif event.event_type == "agent.task_failed":
        title = f"{source_label} · Task failed"
    elif event.event_type == "agent.task_completed":
        title = f"{source_label} · Task completed"
    elif event.event_type == "system.alert":
        title = f"{source_label} · Critical alert"
    else:
        title = f"{source_label} · New message"
    return MinimalPushPayload(
        event_id=event.event_id,
        source_id=event.source_id,
        event_type=event.event_type,
        priority=event.priority,
        title=title,
        requires_fetch=True,
    )


class DeviceRegistry:
    """Manages paired desktop/mobile/browser devices with scoped, revocable credentials."""

    def __init__(self, policy_engine: PolicyEngine) -> None:
        self._policy = policy_engine
        self._devices: dict[str, DeviceRecord] = {
            LOCAL_DESKTOP_DEVICE_ID: DeviceRecord(
                device_id=LOCAL_DESKTOP_DEVICE_ID,
                display_name="Local Windows Desktop",
                platform="windows",
                form_factor="desktop",
                operating_mode="standalone",
                preferred=True,
                do_not_disturb=False,
                online=True,
                push_provider="none",
                capabilities=DeviceCapabilities(
                    local_tts=True,
                    kokoro_onnx=True,
                    sherpa_onnx=False,
                    os_tts_fallback=True,
                    background_audio=True,
                    bluetooth_audio=True,
                    lock_screen_controls=False,
                    push_notifications=False,
                    speech_to_text=False,
                ),
                registered_at=utc_now_iso(),
            )
        }

    def list_devices(self) -> list[DeviceRecord]:
        return list(self._devices.values())

    def get(self, device_id: str) -> DeviceRecord | None:
        return self._devices.get(device_id)

    def register(self, req: DeviceRegistrationRequest) -> tuple[DeviceRecord, str]:
        if req.preferred:
            for existing in self._devices.values():
                existing.preferred = False
        record = DeviceRecord(
            device_id=req.device_id,
            display_name=req.display_name,
            platform=req.platform,
            form_factor=req.form_factor,
            operating_mode=req.operating_mode,
            preferred=req.preferred,
            do_not_disturb=req.do_not_disturb,
            online=req.online,
            push_provider=req.push_provider,
            capabilities=req.capabilities,
            registered_at=utc_now_iso(),
        )
        self._devices[req.device_id] = record
        self._policy.revoke_client(f"device:{req.device_id}")
        scoped_token = f"phdev_{secrets.token_urlsafe(24)}"
        self._policy.register_token(
            TokenPolicy(
                token=scoped_token,
                client_id=f"device:{req.device_id}",
                scopes=frozenset({"read", "speak", "control"}),
                max_priority="high",
                allow_interrupt=False,
                allowed_sources=None,
            )
        )
        return record, scoped_token

    def update_state(self, device_id: str, patch: DeviceStatePatch) -> DeviceRecord | None:
        rec = self._devices.get(device_id)
        if rec is None:
            return None
        if patch.preferred is True:
            for existing in self._devices.values():
                existing.preferred = False
            rec.preferred = True
        elif patch.preferred is False:
            rec.preferred = False
        if patch.online is not None:
            rec.online = patch.online
        if patch.do_not_disturb is not None:
            rec.do_not_disturb = patch.do_not_disturb
        return rec

    def revoke(self, device_id: str) -> bool:
        if device_id == LOCAL_DESKTOP_DEVICE_ID:
            return False
        removed = self._devices.pop(device_id, None) is not None
        if removed:
            self._policy.revoke_client(f"device:{device_id}")
        return removed


class CrossDeviceRouter:
    """Evaluates cross-device delivery policies and prevents unintended duplicate speech."""

    def __init__(self, registry: DeviceRegistry, claim_ttl_seconds: float = 60.0) -> None:
        self._registry = registry
        self._claim_ttl_seconds = claim_ttl_seconds
        self._claims: dict[str, tuple[str, float]] = {}

    def _prune_claims(self, now: float) -> None:
        stale = [k for k, (_, ts) in self._claims.items() if (now - ts) > self._claim_ttl_seconds]
        for k in stale:
            del self._claims[k]

    def claim(self, dedup_key: str, device_id: str) -> tuple[bool, str]:
        """Attempts to acquire the playback lease for `dedup_key`.
        Returns (acquired, owner_device_id)."""
        now = time.monotonic()
        self._prune_claims(now)
        existing = self._claims.get(dedup_key)
        if existing is not None:
            owner, _ = existing
            return owner == device_id, owner
        self._claims[dedup_key] = (device_id, now)
        return True, device_id

    def route(self, event: SpeechEvent, cleaned_text: str) -> RouteDecision:
        policy: DeliveryPolicy = (
            event.routing.delivery_policy if event.routing is not None else "preferred_device"
        )
        dedup_key = compute_dedup_key(event, cleaned_text)
        devices = self._registry.list_devices()
        is_critical_event = event.priority == "critical" or event.event_type in {
            "agent.approval_required",
            "system.alert",
        }

        if policy == "do_not_disturb":
            return RouteDecision(
                policy=policy,
                dedup_key=dedup_key,
                target_devices=(),
                play_locally=False,
                suppressed_reason="suppressed_by_do_not_disturb",
            )

        if policy == "critical_only" and not is_critical_event:
            return RouteDecision(
                policy=policy,
                dedup_key=dedup_key,
                target_devices=(),
                play_locally=False,
                suppressed_reason="suppressed_by_critical_only",
            )

        def _eligible(d: DeviceRecord) -> bool:
            if not d.online and not d.capabilities.push_notifications:
                return False
            if d.do_not_disturb and event.priority != "critical":
                return False
            return True

        eligible = [d for d in devices if _eligible(d)]

        if policy == "desktop_only":
            targets = [d.device_id for d in eligible if d.form_factor == "desktop"]
        elif policy == "mobile_only":
            targets = [d.device_id for d in eligible if d.form_factor == "mobile"]
        elif policy == "all_authorized":
            targets = [d.device_id for d in eligible]
        else:
            # preferred_device or critical_only (when critical)
            requested = event.routing.target_device_id if event.routing else None
            chosen: DeviceRecord | None = None
            if requested:
                chosen = next((d for d in eligible if d.device_id == requested), None)
            if chosen is None:
                chosen = next((d for d in eligible if d.preferred), None)
            if chosen is None and eligible:
                chosen = eligible[0]
            targets = [chosen.device_id] if chosen else []

        if not targets:
            return RouteDecision(
                policy=policy,
                dedup_key=dedup_key,
                target_devices=(),
                play_locally=False,
                suppressed_reason="no_eligible_device",
            )

        play_locally = LOCAL_DESKTOP_DEVICE_ID in targets
        if play_locally and policy != "all_authorized" and event.event_type != "speech.test":
            acquired, _ = self.claim(dedup_key, LOCAL_DESKTOP_DEVICE_ID)
            if not acquired:
                return RouteDecision(
                    policy=policy,
                    dedup_key=dedup_key,
                    target_devices=tuple(targets),
                    play_locally=False,
                    suppressed_reason="already_claimed_by_peer_device",
                )

        return RouteDecision(
            policy=policy,
            dedup_key=dedup_key,
            target_devices=tuple(targets),
            play_locally=play_locally,
        )
