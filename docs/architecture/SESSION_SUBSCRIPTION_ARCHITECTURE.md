# PHŌNĒ — Session Subscription & Listening Modes Architecture (`WP-004`)

**Implementation:** `services/speech-runtime/src/phone_runtime/admission.py`, `api.py`, `apps/desktop/src/App.tsx`

## Startup Invariant

Every fresh runtime start initializes:
- `listening_mode = "manual"`
- `automatic_reading = False`
- `focused_session_id = None`
- `subscribed_sessions = []`

Broadcast mode is **never** enabled automatically at startup.

## Listening Modes

| Mode | Automatic Admission Behavior |
|---|---|
| `manual` *(default)* | Speaks only manual requests (`Speak`, CLI, `Ctrl+Alt+R`). All automatic events suppressed (but sessions are still discovered in `GET /v1/sessions`). |
| `focused` | Speaks automatic events exclusively from `focused_session_id`. |
| `subscribed` | Speaks automatic events only from sessions explicitly in `subscribed_sessions`. |
| `notifications` | Speaks only `agent.approval_required`, `system.alert`, and `agent.task_failed`. |
| `broadcast` | Speaks eligible `audience == "human_operator"` events across unmuted sessions (`unknown`, `internal`, `agent_to_agent` remain suppressed). |

## AgentOps Custody Boundary

PHŌNĒ performs strictly **read-only** SQLite lookups (`?mode=ro`) against `~/AgentOps/data/registry.sqlite` (when present) to surface active AgentOps sessions for one-click operator subscription. PHŌNĒ never mutates AgentOps tables or builds a competing custody registry.
