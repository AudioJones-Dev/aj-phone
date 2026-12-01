from __future__ import annotations

from typing import Any

from phone_runtime.contracts import EventType, Priority, RoutingDirective, SpeechEvent

"""
Phase 6 Agent Integration Adapters (zero extra LLM calls, read-only normalization):
- Claude Code official `Stop` hook JSON payload
- Codex App Server JSON-RPC 2.0 event/approval notifications
- Antigravity / ONTOS / AgentOps / ATLAS structured ecosystem events
"""

_ONTOS_EVENT_MAP: dict[str, tuple[EventType, Priority]] = {
    "assistant.response": ("assistant.response", "normal"),
    "assistant.question": ("assistant.question", "high"),
    "agent.approval_required": ("agent.approval_required", "high"),
    "approval_required": ("agent.approval_required", "high"),
    "agent.task_started": ("agent.task_started", "low"),
    "task_started": ("agent.task_started", "low"),
    "agent.task_completed": ("agent.task_completed", "normal"),
    "task_completed": ("agent.task_completed", "normal"),
    "agent.task_failed": ("agent.task_failed", "high"),
    "task_failed": ("agent.task_failed", "high"),
    "agent.status_update": ("agent.status_update", "low"),
    "status_update": ("agent.status_update", "low"),
    "system.alert": ("system.alert", "critical"),
}


def _infer_hook_audience(payload: dict[str, Any]) -> str:
    """Provider Stop hooks cannot guarantee human-facing intent.
    Detect obvious subagent/internal/review turns as 'internal'; otherwise keep 'unknown'
    so explicit operator session subscription is required before automatic speech."""
    if payload.get("stop_hook_active") is True:
        return "internal"
    if payload.get("is_subagent") is True or payload.get("parent_session_id"):
        return "internal"
    agent_type = str(payload.get("agent_type") or payload.get("role") or "").lower()
    if any(tok in agent_type for tok in ("subagent", "review", "background", "worker", "internal")):
        return "internal"
    transcript_path = str(payload.get("transcript_path") or "").lower()
    if "subagent" in transcript_path:
        return "internal"
    explicit = str(payload.get("audience") or "").lower()
    if explicit in {"human_operator", "agent_to_agent", "internal", "unknown"}:
        return explicit
    return "unknown"


def _repo_id_from_cwd(cwd: Any) -> str | None:
    if not cwd:
        return None
    cleaned = str(cwd).rstrip("/\\")
    if not cleaned:
        return None
    parts = cleaned.replace("\\", "/").split("/")
    return parts[-1][:128] if parts else None


def adapt_claude_stop_hook(payload: dict[str, Any]) -> SpeechEvent | None:
    """Converts a Claude Code `Stop` hook stdin JSON payload into a SpeechEvent v1.0."""
    text = str(payload.get("last_assistant_message") or "").strip()
    if not text:
        return None
    session_id = payload.get("session_id")
    cwd = payload.get("cwd")
    audience = _infer_hook_audience(payload)
    return SpeechEvent(
        schema_version="1.0",
        source_id="claude",
        agent_id="claude-code",
        runtime_id="claude-cli",
        session_id=str(session_id) if session_id else None,
        repository_id=_repo_id_from_cwd(cwd),
        event_type="assistant.response",
        audience=audience,  # type: ignore[arg-type]
        origin="claude-stop-hook",
        priority="normal",
        text=text,
        voice_profile_id="claude",
        reading_mode="conversational",
        playback_mode="automatic",
        routing=RoutingDirective(
            delivery_policy="preferred_device",
            origin_device_id="local-desktop",
        ),
        metadata={"cwd": cwd, "adapter": "claude-stop-hook"},
    )


def adapt_codex_stop_hook(payload: dict[str, Any]) -> SpeechEvent | None:
    """Converts a Codex native `Stop` hook stdin JSON payload into a SpeechEvent v1.0."""
    text = str(payload.get("last_assistant_message") or "").strip()
    if not text:
        return None
    session_id = payload.get("session_id")
    cwd = payload.get("cwd")
    audience = _infer_hook_audience(payload)
    return SpeechEvent(
        schema_version="1.0",
        source_id="codex",
        agent_id="codex-agent",
        runtime_id="codex",
        session_id=str(session_id) if session_id else None,
        repository_id=_repo_id_from_cwd(cwd),
        event_type="assistant.response",
        audience=audience,  # type: ignore[arg-type]
        origin="codex-stop-hook",
        priority="normal",
        text=text,
        voice_profile_id="engineering",
        reading_mode="conversational",
        playback_mode="automatic",
        routing=RoutingDirective(
            delivery_policy="preferred_device",
            origin_device_id="local-desktop",
        ),
        metadata={"cwd": cwd, "adapter": "codex-stop-hook"},
    )


def adapt_codex_app_server_message(message: dict[str, Any]) -> SpeechEvent | None:
    """Converts a Codex App Server JSON-RPC 2.0 notification/request into a SpeechEvent v1.0.
    Handles completed assistant turns and human approval requests (spoken verbatim, never auto-approved).
    Ignores streaming partial deltas by default."""
    method = str(message.get("method") or "").strip()
    params = message.get("params") or {}
    if not isinstance(params, dict):
        return None

    # 1. Human-in-the-loop approval prompt (spoken verbatim at high priority)
    if method in {
        "item/commandExecution/requestApproval",
        "item/fileChange/requestApproval",
        "approval/request",
    }:
        command = str(params.get("command") or params.get("action") or params.get("summary") or "").strip()
        approval_id = str(params.get("approvalId") or params.get("id") or "")
        prompt_text = f"Codex approval required: {command}" if command else "Codex requires your approval."
        return SpeechEvent(
            schema_version="1.0",
            source_id="codex",
            agent_id="codex-engineer",
            session_id=str(params.get("threadId") or params.get("sessionId") or "") or None,
            event_type="agent.approval_required",
            priority="high",
            text=prompt_text,
            voice_profile_id="alerts",
            reading_mode="verbatim",
            playback_mode="automatic",
            routing=RoutingDirective(
                delivery_policy="preferred_device",
                dedup_key=f"codex:approval:{approval_id}" if approval_id else None,
            ),
            metadata={"approval_id": approval_id, "adapter": "codex-app-server"},
        )

    # 2. Completed assistant item / turn
    if method in {"item/completed", "turn/completed"}:
        item = params.get("item") if isinstance(params.get("item"), dict) else params
        role = str(item.get("role") or item.get("author") or "assistant").lower()
        if role not in {"assistant", "agent", ""}:
            return None
        text = str(item.get("text") or item.get("message") or item.get("output") or "").strip()
        if not text:
            return None
        item_id = str(item.get("id") or params.get("turnId") or "")
        return SpeechEvent(
            schema_version="1.0",
            source_id="codex",
            agent_id="codex-engineer",
            session_id=str(params.get("threadId") or params.get("sessionId") or "") or None,
            event_type="assistant.response",
            priority="normal",
            text=text,
            voice_profile_id="engineering",
            reading_mode="conversational",
            playback_mode="automatic",
            routing=RoutingDirective(
                delivery_policy="preferred_device",
                dedup_key=f"codex:item:{item_id}" if item_id else None,
            ),
            metadata={"item_id": item_id, "adapter": "codex-app-server"},
        )

    # Ignore partial streaming deltas or internal tool logs
    return None


def adapt_ecosystem_event(
    payload: dict[str, Any],
    *,
    allow_restricted: bool = False,
) -> SpeechEvent | None:
    """Normalizes authorized Antigravity / ONTOS CloudEvents 1.0 / AgentOps / ATLAS / ARO events.

    Validated against `AudioJones-Dev/ontos` (`788975274763e44c945606475f2dde0eaaa27b14`,
    `ontos:event` v0.1.0, CloudEvents `specversion: "1.0"`).
    Suppresses `classification == "restricted"` payloads unless explicitly authorized.
    """
    # Native ONTOS CloudEvents 1.0 envelope (`specversion`, `id`, `source`, `type`, `classification`, `data`)
    if payload.get("specversion") == "1.0" and "type" in payload and "data" in payload:
        classification = str(payload.get("classification") or "internal").lower()
        if classification == "restricted" and not allow_restricted:
            return None
        data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
        ce_type = str(payload.get("type") or "")
        source_urn = str(payload.get("source") or "urn:aj:ontos:unknown")
        # Extract service slug from urn:aj:<service>:<component>
        parts = source_urn.split(":")
        source_slug = parts[2] if len(parts) >= 3 else "ontos"
        event_id = str(payload.get("id") or "")

        if "approval" in ce_type:
            ev_type: EventType = "agent.approval_required"
            prio: Priority = "high"
        elif "failed" in ce_type or "error" in ce_type:
            ev_type = "agent.task_failed"
            prio = "high"
        elif "alert" in ce_type or "critical" in ce_type:
            ev_type = "system.alert"
            prio = "critical"
        elif "completed" in ce_type or "resolved" in ce_type or "validated" in ce_type:
            ev_type = "agent.task_completed"
            prio = "normal"
        else:
            ev_type = "agent.status_update"
            prio = "low"

        text = str(
            data.get("text")
            or data.get("summary")
            or data.get("message")
            or f"{source_slug} emitted {ce_type}"
        ).strip()
        return SpeechEvent(
            schema_version="1.0",
            source_id=source_slug,
            agent_id=str(payload.get("actorid")) if payload.get("actorid") else None,
            session_id=str(payload.get("correlationid")) if payload.get("correlationid") else None,
            event_type=ev_type,
            priority=prio,
            text=text,
            voice_profile_id="alerts" if ev_type == "agent.approval_required" else "atlas",
            reading_mode="verbatim" if ev_type == "agent.approval_required" else "conversational",
            playback_mode="automatic",
            routing=RoutingDirective(
                delivery_policy=str(data.get("delivery_policy") or "preferred_device"),  # type: ignore[arg-type]
                dedup_key=f"ontos:{event_id}" if event_id else None,
            ),
            metadata={
                "ontos_event_id": event_id,
                "ontos_type": ce_type,
                "ontos_source": source_urn,
                "ontos_classification": classification,
                "ontos_contract_version": "0.1.0",
                "adapter": "ontos-cloudevents-1.0",
            },
        )

    raw_kind = str(payload.get("event_type") or payload.get("kind") or "").strip()
    mapped = _ONTOS_EVENT_MAP.get(raw_kind)
    if mapped is None:
        return None
    event_type, default_priority = mapped
    text = str(payload.get("text") or payload.get("summary") or payload.get("message") or "").strip()
    if not text:
        return None
    source_id = str(payload.get("source_id") or payload.get("source") or "antigravity").lower()
    agent_id = payload.get("agent_id") or payload.get("agent")
    priority = payload.get("priority") or default_priority
    voice_profile = payload.get("voice_profile_id")
    if not voice_profile:
        if event_type == "agent.approval_required":
            voice_profile = "alerts"
        elif source_id in {"atlas", "antigravity", "claude"}:
            voice_profile = source_id
        else:
            voice_profile = "engineering"

    delivery_policy = payload.get("delivery_policy") or "preferred_device"
    ontos_id = payload.get("ontos_event_id") or payload.get("event_id")
    return SpeechEvent(
        schema_version="1.0",
        source_id=source_id,
        agent_id=str(agent_id) if agent_id else None,
        session_id=str(payload.get("session_id")) if payload.get("session_id") else None,
        event_type=event_type,
        priority=priority,
        text=text,
        voice_profile_id=voice_profile,
        reading_mode="verbatim" if event_type == "agent.approval_required" else "conversational",
        playback_mode="automatic",
        routing=RoutingDirective(
            delivery_policy=delivery_policy,
            target_device_id=payload.get("target_device_id"),
            dedup_key=f"ontos:{ontos_id}" if ontos_id else None,
        ),
        metadata={"ontos_event_id": ontos_id, "adapter": "ecosystem-ontos"},
    )
