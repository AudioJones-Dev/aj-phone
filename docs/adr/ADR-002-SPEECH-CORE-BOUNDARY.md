# ADR-002: Speech Core Boundary & Protocol Invariant

- **Status:** Accepted
- **Date:** 2026-12-01
- **Decision Makers:** Architecture Review (Phase 0)
- **Related Documents:** `docs/adr/ADR-001-UI-FRAMEWORK.md`, `docs/adr/ADR-003-SPEECH-RUNTIME.md`, `docs/API.md`

## Context

PHŌNĒ's core product principle is **Infrastructure first. Application second.** The desktop application (Tauri today, potentially Rune later), Chromium browser extension, `ajphone` CLI, local MCP server, JS/TS SDK, Python SDK, and external AI agents (Codex, Claude Code, Antigravity, ARO) must all interact with a single authoritative speech pipeline without duplicating business logic.

## Decision

Establish a strict **Process & Contract Boundary** between the **PHŌNĒ Speech Core Service** and all UI/client consumers:

1. **Single authoritative local gateway:** All speech requests, playback controls, queue mutations, voice/profile reads, and diagnostics pass through a loopback-only authenticated HTTP/1.1 + WebSocket boundary (`127.0.0.1:7865`, port configurable).
2. **Versioned Speech Event Contract (`schema_version = "1.0"`):** Defined authoritatively as JSON Schema in `packages/event-contracts/schemas/speech-event.v1.json` and mirrored with strict runtime validation in both Python (Pydantic v2) and TypeScript (Zod / typed contracts).
3. **Strict internal pipeline layering inside the speech core:**
   - **Ingress & Auth Boundary:** Loopback binding, host/origin validation, bearer pairing token check, request size caps, per-source rate limits.
   - **Event Normalization & Policy Engine:** Schema validation, source permission scopes, priority escalation guard (untrusted sources cannot claim `critical`/`high` or `interrupt_policy != "none"`).
   - **Deterministic Content Filter:** Reading modes (`verbatim`, `conversational`, `notifications`), Markdown/code/JSON/stack-trace/URL stripping, best-effort secret redaction, sentence-aware chunking.
   - **Deduplication & Priority Scheduler:** TTL content-hash deduplication, bounded priority queue (`critical > high > normal > low > deferred`, FIFO within equal priority), expiration, per-source throttling.
   - **Pure Playback State Machine:** Explicit state enum (`idle`, `synthesizing`, `speaking`, `paused`, `paused_by_hex`, `muted`, `error`) with monotonic `attempt_id` fencing tokens so stale synthesis completions are deterministically dropped.
   - **SpeechEngine Abstraction:** Engine-agnostic interface (`initialize`, `health_check`, `list_voices`, `synthesize`, `cancel`, `shutdown`) cleanly separating Kokoro-82M from future engines (Piper, Windows SAPI/WinRT, macOS AVSpeech, opt-in cloud).
   - **Audio Playback Engine:** Hardware device enumeration, callback-driven `OutputStream` playback with `< 50 ms` immediate cancellation, volume/mute control, and graceful device-disconnect recovery.
4. **Zero UI coupling:** The speech core has **zero** imports or dependencies on React, Tauri, Rune, Chrome APIs, or any LLM provider.

## Consequences

- **Positive:** Any UI shell (React/Tauri, future Rune native UI, CLI, MCP, browser extension) can attach, detach, crash, or be replaced without interrupting active audio playback or losing queue invariants.
- **Positive:** Security enforcement (auth, rate limits, priority escalation, secret filtering) happens in exactly one place for all clients.
- **Negative:** Loopback IPC adds ~1–3 ms serialization overhead per request (negligible against 315 ms TTS synthesis).
