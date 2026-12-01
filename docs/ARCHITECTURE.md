# PHŌNĒ — Architecture (`ARCHITECTURE.md`)

**Version:** `0.1.0`  
**Date:** `2026-12-01`  
**ADRs:** [ADR-001](adr/ADR-001-UI-FRAMEWORK.md), [ADR-002](adr/ADR-002-SPEECH-CORE-BOUNDARY.md), [ADR-003](adr/ADR-003-SPEECH-RUNTIME.md)

---

## 1. System Topology

```mermaid
flowchart LR
  subgraph Clients["Consumers & Shells (Replaceable)"]
    UI["Desktop UI (React/TS + Tauri 2 Shell)"]
    RUNE["Future Native Rune Shell (Phase 9+)"]
    CLI["ajphone CLI"]
    EXT["Chromium Extension (Phase 4)"]
    MCP["Local MCP Server (Phase 5)"]
    SDK["JS & Python SDKs (Phase 5)"]
  end

  subgraph Core["PHŌNĒ Speech Runtime (127.0.0.1:7865)"]
    AUTH["Loopback Auth & Rate Limiter"]
    POLICY["Policy & Priority Guard"]
    FILTER["Deterministic Content Filter & Chunker"]
    DEDUP["TTL Deduplicator"]
    SCHED["Bounded Priority Scheduler"]
    SM["Pure Playback State Machine"]
    ENG["SpeechEngine Abstraction"]
    KOKORO["Kokoro-82M ONNX (CPU INT8)"]
    AUDIO["Audio Playback Engine (OutputStream)"]
    DIAG["Diagnostics & WS Event Bus"]
  end

  HEX["Hex (STT) via local-api.json"]

  UI & CLI & EXT & MCP & SDK --> AUTH
  RUNE -. future .-> AUTH
  AUTH --> POLICY --> FILTER --> DEDUP --> SCHED --> SM
  SM --> ENG --> KOKORO --> AUDIO
  SM --> DIAG --> UI
  HEX -. "Cooperative status poll (Phase 7)" .-> SM
```

## 2. Module Boundaries

| Layer | Repository Location | Responsibility | Forbidden Dependencies |
|---|---|---|---|
| **Shared Contracts** | `packages/event-contracts/` | JSON Schema (`v1.0`), TypeScript types, runtime validator | No UI, no ONNX, no audio |
| **Design Tokens** | `packages/design-tokens/` | Dark/Light/System semantic tokens, spacing, radii, contrast tests | No runtime/API logic |
| **Speech Runtime** | `services/speech-runtime/` | Auth, policy, filter, dedup, queue, state machine, Kokoro engine, model manager, audio playback, FastAPI + WebSocket, CLI entrypoint | No React, Tauri, Rune, Chrome, or LLM SDKs |
| **Desktop Control Center** | `apps/desktop/` | Control Center screens (Overview, Applications, Voices, Models, Queue, Diagnostics, Settings) + Floating Speech Overlay UI | No direct ONNX/audio access; HTTP/WS client only |
| **Verification Scripts** | `scripts/` | Unified `ajphone` launcher and `ajphone check` engineering gate | N/A |

## 3. Concurrency & Cancellation Flow

1. Incoming `/v1/speak` requests are validated synchronously, authorized, filtered, deduplicated, and enqueued into the `PrioritySpeechQueue`.
2. A single dedicated playback worker pulls the highest-priority non-expired item, chunks it into sentences, and steps the pure `PlaybackStateMachine` with a fresh `attempt_id`.
3. Synthesis runs off the HTTP event loop in a worker thread (`asyncio.to_thread`), while audio writes through a callback-driven `sounddevice.OutputStream` (`blocksize=512`, 24 kHz float32).
4. Calling `POST /v1/playback/stop` (or `skip` / `pause` / `mute` / Hex pause) immediately flips the active `attempt_id` and aborts the `OutputStream`, terminating audible output in **~32 ms** (verified `< 200 ms` target) and cancelling any remaining chunks of that utterance without corrupting subsequent queued items.
