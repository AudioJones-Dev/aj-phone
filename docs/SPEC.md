# PHŌNĒ — Technical Specification (`SPEC.md`)

**Version:** `0.1.0`  
**Date:** `2026-12-01`

---

## 1. Speech Event Contract (`schema_version = "1.0"`)

Authoritative schema: `packages/event-contracts/schemas/speech-event.v1.json`.

```json
{
  "schema_version": "1.0",
  "event_id": "evt_unique_id",
  "source_id": "codex",
  "agent_id": "codex-engineer",
  "session_id": "session_unique_id",
  "event_type": "assistant.response",
  "priority": "normal",
  "text": "The deployment completed successfully.",
  "voice_profile_id": "engineering",
  "playback_mode": "automatic",
  "interrupt_policy": "none",
  "created_at": "2026-12-01T17:00:00Z",
  "expires_at": null,
  "metadata": { "project": "aj-phone" }
}
```

### Compatibility Policy
- `schema_version` must equal `"1.0"`. Unknown major versions are rejected (`400 UNSUPPORTED_SCHEMA_VERSION`).
- Top-level unknown fields are rejected by strict validation (`additionalProperties: false`) to prevent silent contract drift; forward-compatible extensions belong inside `metadata`.

### Supported `event_type` Values
`assistant.response`, `assistant.question`, `assistant.partial_response` (suppressed by default unless explicitly permitted), `agent.approval_required`, `agent.task_started`, `agent.task_completed`, `agent.task_failed`, `agent.status_update`, `system.alert`, `document.read`, `notification.read`, `user.selected_text`, `speech.test`.

### Priority Levels & Escalation Policy
| Priority | Rank | Default Allowed Sources |
|---|---|---|
| `critical` | 4 | Explicit `critical` scope only (e.g., `system`, operator CLI) |
| `high` | 3 | `high` scope (approvals, alerts, operator) |
| `normal` | 2 | Any authenticated source |
| `low` | 1 | Any authenticated source |
| `deferred` | 0 | Any authenticated source (spoken when queue is otherwise idle) |

Untrusted/default tokens attempting to submit `critical`/`high` or `interrupt_policy != "none"` are rejected with `403 PRIORITY_ESCALATION_DENIED` (never silently elevated).

---

## 2. Deterministic Content Filter (`FR-008`)

Applied purely deterministically before synthesis (zero LLM calls):

| Reading Mode | Behavior |
|---|---|
| `verbatim` | Strips only hidden reasoning tags (`<think>...</think>`) and applies best-effort secret redaction if enabled; preserves prose and symbols verbatim. Mandatory for `agent.approval_required` payloads (never paraphrased). |
| `conversational` | Removes `<think>...</think>`, fenced code blocks (replaced with brief optional marker or omitted), inline backticks/Markdown syntax (`**`, `#`, `[label](url)` -> `label`), raw JSON blobs, multi-line stack traces, long URLs, and deep file paths (`C:\...\...`), then normalizes whitespace. |
| `notifications` | Allows only `assistant.question`, `agent.approval_required`, `agent.task_completed`, `agent.task_failed`, `system.alert`, `notification.read`, and `speech.test`; skips ordinary prose responses. |

**Best-Effort Secret Redaction:** Matches common token prefixes (`sk-`, `ghp_`, `gho_`, `AIza`, `AKIA`, `Bearer <jwt>`, `-----BEGIN ... PRIVATE KEY-----`) and replaces them with `[redacted secret]`. Documented clearly as best-effort, never complete protection.

**Sentence-Aware Chunking (`FR-009`):** Long filtered text is split at sentence boundaries (`. `, `! `, `? `, newlines) up to `max_chunk_chars` (default `320`) and capped at `max_message_chars` (default `8000`) so the first sentence synthesizes and begins playing in `< 500 ms` while subsequent sentences pipeline behind it.

---

## 3. Playback State Machine (Rune-Inspired Pure Transition Model)

Explicit states:
`idle` | `synthesizing` | `speaking` | `paused` | `paused_by_hex` | `muted` | `error`

Every synthesis/playback job is assigned a monotonically increasing `attempt_id: int`. All asynchronous engine completions and audio callbacks carry their `attempt_id`; if `event.attempt_id != state.active_attempt_id`, the stale completion is deterministically ignored. All transitions are pure functions `(PlaybackState, TransitionEvent) -> (PlaybackState, list[Effect])`, enabling deterministic replay tests without audio hardware.

---

## 4. Speech Engine Contract (`SpeechEngine`)

Every speech engine implements:
- `initialize() -> None`
- `health_check() -> EngineHealth`
- `list_voices() -> list[VoiceProfile]`
- `synthesize(request: SynthesisRequest) -> AudioResult` (24 kHz float32 mono PCM + duration + synthesis latency)
- `cancel(request_id: str) -> None`
- `shutdown() -> None`

Primary validated implementation: **`KokoroOnnxEngine`** (`kokoro-v1.0.int8.onnx` + `voices-v1.0.bin`, 54 voices, Apache-2.0 weights, SHA-256 verified before load, CPU `CPUExecutionProvider` default).

---

## 5. Storage Layout (Windows 11)

Following Hex's verified Windows split (`docs/research/HEX_REFERENCE_ANALYSIS.md`):
- **Roaming config & profiles:** `%APPDATA%\aj-phone\` (`config.json`, `profiles.json`, `auth-tokens.json` — owner-only permissions).
- **Machine-local models & diagnostics:** `%LOCALAPPDATA%\aj-phone\models\kokoro-v1.0\` and `%LOCALAPPDATA%\aj-phone\logs\`.
- **Override env vars (for isolated tests/CI):** `PHONE_DATA_DIR`, `PHONE_MODEL_DIR`, `PHONE_TOKEN`, `PHONE_PORT`.
