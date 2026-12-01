# PHŌNĒ — Deterministic Playback State Machine (`WP-005`)

**Implementation:** `services/speech-runtime/src/phone_runtime/state_machine.py` + `coordinator.py`

## States

`disabled` | `muted` | `idle` | `queued` | `synthesizing` | `speaking` | `paused` | `paused_by_hex` | `stopping` | `error`

## Attempt-ID Fencing Invariant

Every `begin_event`, `stop`, `skip`, `mute`, and `engine_failed` increments `active_attempt_id`. Any in-flight Kokoro synthesis chunk from a superseded `attempt_id` is discarded before audio playback and its PCM buffer is released immediately.

## Emergency Control Guarantees

- **Stop current (`POST /v1/playback/stop`):** Aborts active `OutputStream` (`~31.55 ms` audio abort, `~1 ms` HTTP), increments `active_attempt_id`, clears active item.
- **Stop & Clear (`POST /v1/playback/stop-and-clear` / `ajphone stop --clear` / `Ctrl+Alt+S`):** Atomically clears all pending queue items AND aborts active playback (`1.38 ms` measured).
- **Master Mute (`POST /v1/playback/settings {muted:true}` / `ajphone mute` / `Ctrl+Alt+M`):** Aborts active playback AND suppresses all new events at admission (`reason="master_muted"`) so zero backlog accumulates.
- **Hex Non-Reversal Guarantee:** `hex_recording_ended` transitions ONLY from `paused_by_hex` when `muted == False`; it NEVER reverses manual pause, manual stop, or master mute.
- **Emergency Shutdown (`POST /v1/runtime/shutdown` / `ajphone shutdown`):** Clears queue, aborts audio, and cleanly terminates the local runtime process.
