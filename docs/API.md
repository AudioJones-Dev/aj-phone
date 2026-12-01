# PHŌNĒ — Local Gateway API Contract (`API.md`)

**Base URL (Default):** `http://127.0.0.1:7865` (configurable via `PHONE_PORT`)  
**OpenAPI Spec:** Served live at `/openapi.json` (and exported to `packages/event-contracts/openapi.json`)  
**Authentication:** `Authorization: Bearer <pairing_token>` required on all `/v1/*` endpoints. `GET /health` is unauthenticated.

---

## Endpoints

| Method | Path | Auth Scope | Purpose |
|---|---|---|---|
| `GET` | `/health` | None | Minimal liveness check (`status`, `version`, `engine_ready`). No private data. |
| `POST` | `/v1/speak` | `speak` | Validate, filter, deduplicate, and enqueue a Speech Event for local playback. Returns `event_id`, `status` (`queued` / `deduplicated` / `filtered`), and `queue_position`. |
| `POST` | `/v1/synthesize` | `speak` | Synthesize speech cleanly **without** local playback; returns `audio/wav` bytes with `X-Phone-Request-Id`, `X-Phone-Synth-Ms`, and `X-Phone-Duration-S` headers. |
| `POST` | `/v1/playback/pause` | `control` | Pause current utterance preserving chunk cursor. |
| `POST` | `/v1/playback/resume` | `control` | Resume paused utterance. |
| `POST` | `/v1/playback/stop` | `control` | Immediately stop active playback (`< 200 ms`) and cancel remaining chunks of current utterance. |
| `POST` | `/v1/playback/skip` | `control` | Skip current utterance and advance immediately to next queued item. |
| `POST` | `/v1/playback/mute` | `control` | Toggle or set mute state (`{"muted": true|false}`) and/or volume/speed/output device. |
| `GET` | `/v1/voices` | `read` | List available voices from the active engine + configured voice/agent profiles. |
| `GET` | `/v1/models` | `read` | List installed/approved speech models, sizes, SHA-256 status, license, and active engine. |
| `GET` | `/v1/status` | `read` | Full operational snapshot: playback state, engine health, active voice, output device, queue depth, mute/volume, diagnostics metrics. |
| `GET` | `/v1/queue` | `read` | Current speaking item + pending queue items (text previews redacted by default unless privacy setting permits). |
| `DELETE` | `/v1/queue/{event_id}` | `control` | Cancel a specific queued item. |
| `DELETE` | `/v1/queue` | `control` | Clear all pending queued items. |
| `GET` | `/v1/adapters` | `read` | Registered application/integration adapters and declared capability flags. |
| `GET` | `/v1/audio/devices` | `read` | Enumerated local audio output devices and active selection. |
| `GET` | `/v1/devices` | `read` | List registered desktop, mobile, and browser devices and their capabilities/DND status. |
| `POST` | `/v1/devices/register` | `admin` | Pair a device and issue a scoped, revocable device bearer token. |
| `POST` | `/v1/devices/{device_id}/state` | `control` | Update device online, preferred, or Do Not Disturb state. |
| `POST` | `/v1/devices/{device_id}/claim` | `control` | Claim an event's `dedup_key` to prevent duplicate speech across connected devices. |
| `DELETE` | `/v1/devices/{device_id}` | `admin` | Revoke a paired device and immediately invalidate its scoped credential. |
| `WS` | `/v1/events` | `read` | Real-time JSON event stream (`status.changed`, `queue.updated`, `playback.started`, `playback.stopped`, `device.route`, `engine.error`). |

## Structured Error Envelope

Every error response includes a deterministic `request_id` and machine-readable `code`:

```json
{
  "error": {
    "code": "PRIORITY_ESCALATION_DENIED",
    "message": "Token scope does not permit priority 'critical'",
    "request_id": "req_8f2a91c0b4d1"
  }
}
```
