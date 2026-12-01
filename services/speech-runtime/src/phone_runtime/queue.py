from __future__ import annotations

import hashlib
import heapq
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime

from phone_runtime.contracts import PRIORITY_RANK, QueueItemSummary, SpeechEvent


@dataclass(order=True)
class QueuedSpeechItem:
    sort_key: tuple[int, int]
    event: SpeechEvent = field(compare=False)
    cleaned_text: str = field(compare=False)
    chunks: tuple[str, ...] = field(compare=False)
    voice_profile_id: str = field(compare=False)
    enqueued_monotonic: float = field(compare=False)

    def to_summary(self, allow_preview: bool = False) -> QueueItemSummary:
        preview = None
        if allow_preview:
            preview = self.cleaned_text[:80] + ("…" if len(self.cleaned_text) > 80 else "")
        return QueueItemSummary(
            event_id=self.event.event_id,
            source_id=self.event.source_id,
            agent_id=self.event.agent_id,
            event_type=self.event.event_type,
            priority=self.event.priority,
            voice_profile_id=self.voice_profile_id,
            created_at=self.event.created_at.isoformat().replace("+00:00", "Z"),
            char_count=len(self.cleaned_text),
            chunk_count=len(self.chunks),
            text_preview=preview,
        )


class PrioritySpeechQueue:
    """Bounded priority queue (critical > high > normal > low > deferred, FIFO within priority)
    with TTL content-hash deduplication and expiration."""

    def __init__(self, max_size: int = 50, dedup_window_seconds: float = 30.0) -> None:
        self._max_size = max_size
        self._dedup_window_seconds = dedup_window_seconds
        self._heap: list[QueuedSpeechItem] = []
        self._seq: int = 0
        self._recent_hashes: dict[str, float] = {}
        self.dropped_count: int = 0
        self.deduplicated_count: int = 0

    @staticmethod
    def _content_hash(source_id: str, session_id: str | None, cleaned_text: str) -> str:
        raw = f"{source_id}|{session_id or ''}|{cleaned_text}".encode()
        return hashlib.sha256(raw).hexdigest()

    def _prune_dedup(self, now: float) -> None:
        expired = [key for key, ts in self._recent_hashes.items() if (now - ts) > self._dedup_window_seconds]
        for key in expired:
            del self._recent_hashes[key]

    def _is_expired(self, item: QueuedSpeechItem) -> bool:
        if item.event.expires_at is None:
            return False
        exp = item.event.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=UTC)
        return datetime.now(UTC) > exp

    def enqueue(
        self,
        event: SpeechEvent,
        cleaned_text: str,
        chunks: tuple[str, ...],
        voice_profile_id: str,
    ) -> tuple[str, int | None]:
        now = time.monotonic()
        self._prune_dedup(now)

        # Allow explicit speech.test events to repeat freely without deduplication.
        if event.event_type != "speech.test":
            digest = self._content_hash(event.source_id, event.session_id, cleaned_text)
            if digest in self._recent_hashes:
                self.deduplicated_count += 1
                return "deduplicated", None
            self._recent_hashes[digest] = now

        if event.expires_at is not None:
            exp = event.expires_at
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=UTC)
            if datetime.now(UTC) > exp:
                self.dropped_count += 1
                return "dropped", None

        if len(self._heap) >= self._max_size:
            # Drop lowest-priority oldest item if incoming has strictly higher priority.
            ordered = sorted(self._heap)
            lowest = ordered[-1]
            incoming_neg_rank = -PRIORITY_RANK[event.priority]
            if incoming_neg_rank < lowest.sort_key[0]:
                self._heap.remove(lowest)
                heapq.heapify(self._heap)
                self.dropped_count += 1
            else:
                self.dropped_count += 1
                return "dropped", None

        self._seq += 1
        item = QueuedSpeechItem(
            sort_key=(-PRIORITY_RANK[event.priority], self._seq),
            event=event,
            cleaned_text=cleaned_text,
            chunks=chunks,
            voice_profile_id=voice_profile_id,
            enqueued_monotonic=now,
        )
        heapq.heappush(self._heap, item)
        ordered = sorted(self._heap)
        pos = next((i for i, x in enumerate(ordered) if x.event.event_id == event.event_id), 0)
        return "queued", pos

    def pop_next(self) -> QueuedSpeechItem | None:
        while self._heap:
            item = heapq.heappop(self._heap)
            if self._is_expired(item):
                self.dropped_count += 1
                continue
            return item
        return None

    def remove(self, event_id: str) -> bool:
        for idx, item in enumerate(self._heap):
            if item.event.event_id == event_id:
                self._heap.pop(idx)
                heapq.heapify(self._heap)
                return True
        return False

    def clear(self) -> int:
        count = len(self._heap)
        self._heap.clear()
        return count

    def snapshot(self, allow_preview: bool = False) -> list[QueueItemSummary]:
        return [item.to_summary(allow_preview=allow_preview) for item in sorted(self._heap)]

    def __len__(self) -> int:
        return len(self._heap)
