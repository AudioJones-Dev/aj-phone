# PHŌNĒ — Speech Admission Policy (`WP-003`)

**Implementation:** `services/speech-runtime/src/phone_runtime/admission.py` (`SpeechAdmissionController`)

## Core Principle

PHŌNĒ never assumes an incoming agent event is intended for the human operator. Every `SpeechEvent` passes through deterministic admission evaluation **before** content filtering, queueing, or Kokoro synthesis.

## Canonical Event Metadata (`SpeechEvent v1.0`)

- `event_id`, `source_id`, `agent_id`, `runtime_id`, `session_id`, `repository_id`, `work_item_id`
- `event_type`, `audience` (`human_operator` | `agent_to_agent` | `internal` | `unknown`), `classification`, `origin`
- `priority`, `dedup_key`, `correlation_id`, `created_at`, `expires_at`

Unknown metadata remains explicitly `unknown` / `null` — never fabricated.

## Evaluation Precedence (Strict Order)

1. **`classification == "restricted"`** -> **SUPPRESS** (`restricted_content`)
2. **`master_muted == True`** -> **SUPPRESS** (`master_muted`) — zero silent backlog accumulation
3. **`audience in {"agent_to_agent", "internal"}`** -> **SUPPRESS** (`audience_agent_to_agent` / `audience_internal`)
4. **`playback_mode == "manual"` or `event_type in {"speech.test", "user.selected_text", "document.read"}`** -> **ADMIT** (`manual_request`)
5. **Source / Agent / Session Muted** -> **SUPPRESS** (`source_muted` / `agent_muted` / `session_muted`)
6. **`automatic_reading == False` or `listening_mode == "manual"`** -> **SUPPRESS** (`manual_mode_active`)
7. **Per-Session Rate Limit (`12 events / 60 s`)** -> **SUPPRESS** (`session_rate_limited`)
8. **Listening Mode Rules:**
   - `focused`: admit ONLY if `session_id == focused_session_id`
   - `subscribed`: admit ONLY if `session_id in subscribed_sessions`
   - `notifications`: admit ONLY `agent.approval_required`, `system.alert`, `agent.task_failed`
   - `broadcast`: admit ONLY `audience == "human_operator"` (`unknown` remains suppressed!)
