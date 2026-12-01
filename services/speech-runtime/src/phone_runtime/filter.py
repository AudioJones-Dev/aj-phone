from __future__ import annotations

import re
from dataclasses import dataclass

from phone_runtime.contracts import EventType, ReadingMode

_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.IGNORECASE | re.DOTALL)
_FENCED_CODE_RE = re.compile(r"```[\s\S]*?```", re.MULTILINE)
_INLINE_CODE_RE = re.compile(r"`([^`]+)`")
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\((?:https?://|file://|mailto:)[^)]+\)")
_URL_RE = re.compile(r"https?://\S+")
_STACK_TRACE_RE = re.compile(
    r"(?:Traceback \(most recent call last\):[\s\S]*?$|(?:^\s+at\s+\S+.*(?:\n|$)){2,})",
    re.MULTILINE,
)
_WINDOWS_PATH_RE = re.compile(r"[A-Za-z]:\\(?:[^\\\s\"']+\\){2,}[^\\\s\"']+")
_UNIX_PATH_RE = re.compile(r"/(?:[A-Za-z0-9._-]+/){3,}[A-Za-z0-9._-]+")
_MD_DECORATION_RE = re.compile(r"(?:^#{1,6}\s+|\*\*|__|~~|^>\s*)", re.MULTILINE)
_WHITESPACE_RE = re.compile(r"\s+")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")

# Best-effort recognizable secret patterns (never represented as complete protection).
_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"-----BEGIN [A-Z0-9 ]+PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]+PRIVATE KEY-----"),
    re.compile(r"\b(?:sk|pk)_(?:live|test)_[A-Za-z0-9]{16,}\b"),
    re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bBearer\s+[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
)

_NOTIFICATION_EVENT_TYPES: frozenset[EventType] = frozenset(
    {
        "assistant.question",
        "agent.approval_required",
        "agent.task_completed",
        "agent.task_failed",
        "system.alert",
        "notification.read",
        "speech.test",
    }
)


@dataclass(frozen=True)
class FilterResult:
    eligible: bool
    cleaned_text: str
    chunks: tuple[str, ...]
    reason: str | None = None
    redacted_secrets: int = 0


def redact_secrets(text: str) -> tuple[str, int]:
    count = 0
    current = text
    for pattern in _SECRET_PATTERNS:
        current, n = pattern.subn("[redacted secret]", current)
        count += n
    return current, count


def split_into_chunks(text: str, max_chunk_chars: int = 320) -> tuple[str, ...]:
    if not text.strip():
        return ()
    raw_parts = [p.strip() for p in _SENTENCE_SPLIT_RE.split(text) if p.strip()]
    chunks: list[str] = []
    buffer = ""
    for part in raw_parts:
        if len(part) > max_chunk_chars:
            if buffer:
                chunks.append(buffer)
                buffer = ""
            words = part.split()
            line = ""
            for word in words:
                candidate = f"{line} {word}".strip()
                if len(candidate) > max_chunk_chars and line:
                    chunks.append(line)
                    line = word
                else:
                    line = candidate
            if line:
                chunks.append(line)
            continue

        candidate = f"{buffer} {part}".strip() if buffer else part
        if len(candidate) <= max_chunk_chars:
            buffer = candidate
        else:
            if buffer:
                chunks.append(buffer)
            buffer = part
    if buffer:
        chunks.append(buffer)
    return tuple(chunks)


def filter_speech_text(
    text: str,
    event_type: EventType,
    mode: ReadingMode = "conversational",
    *,
    enable_secret_redaction: bool = True,
    max_chunk_chars: int = 320,
    allow_partial: bool = False,
) -> FilterResult:
    if event_type == "assistant.partial_response" and not allow_partial:
        return FilterResult(
            eligible=False,
            cleaned_text="",
            chunks=(),
            reason="partial_response_suppressed",
        )

    if mode == "notifications" and event_type not in _NOTIFICATION_EVENT_TYPES:
        return FilterResult(
            eligible=False,
            cleaned_text="",
            chunks=(),
            reason="filtered_by_notifications_mode",
        )

    # Hidden reasoning tags are always removed.
    cleaned = _THINK_BLOCK_RE.sub(" ", text)

    redacted_count = 0
    if enable_secret_redaction:
        cleaned, redacted_count = redact_secrets(cleaned)

    # Approval requests must never be paraphrased or aggressively stripped.
    effective_mode: ReadingMode = "verbatim" if event_type == "agent.approval_required" else mode

    if effective_mode == "conversational":
        stripped_json = cleaned.strip()
        if (stripped_json.startswith("{") and stripped_json.endswith("}")) or (
            stripped_json.startswith("[") and stripped_json.endswith("]")
        ):
            if len(stripped_json) > 120:
                return FilterResult(
                    eligible=False,
                    cleaned_text="",
                    chunks=(),
                    reason="raw_json_suppressed",
                    redacted_secrets=redacted_count,
                )
        cleaned = _FENCED_CODE_RE.sub(" ", cleaned)
        cleaned = _STACK_TRACE_RE.sub(" ", cleaned)
        cleaned = _MD_LINK_RE.sub(r"\1", cleaned)
        cleaned = _URL_RE.sub(" ", cleaned)
        cleaned = _WINDOWS_PATH_RE.sub(" ", cleaned)
        cleaned = _UNIX_PATH_RE.sub(" ", cleaned)
        cleaned = _INLINE_CODE_RE.sub(r"\1", cleaned)
        cleaned = _MD_DECORATION_RE.sub("", cleaned)

    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()
    if not cleaned:
        return FilterResult(
            eligible=False,
            cleaned_text="",
            chunks=(),
            reason="empty_after_filter",
            redacted_secrets=redacted_count,
        )

    chunks = split_into_chunks(cleaned, max_chunk_chars=max_chunk_chars)
    return FilterResult(
        eligible=True,
        cleaned_text=cleaned,
        chunks=chunks,
        redacted_secrets=redacted_count,
    )
