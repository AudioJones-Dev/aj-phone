# Hex Integration & Bidirectional Coordination Feasibility

**Reference Repository:** `https://github.com/anomalyco/hex`  
**Verified Commit SHA:** `024ccec21cdce9826c65718f65b52715f0aaa4fd` (`v3.5.2`, `2026-12-01`)  
**Audited Files:** `src/local_api.rs`, `src/local_api/discovery.rs`, `src/control/cli.rs`, `src/windows/audio_control.rs`, `src/audio/output_ducking.rs`, `docs/cli.md`, `docs/windows.md`

---

## 1. Verified Official Hex Interfaces on Windows 11

Hex `3.5.2` provides **three documented, official mechanisms** that PHŌNĒ can use without touching undocumented private APIs:

### A. Authenticated Loopback Local API (`%APPDATA%\hex\local-api.json` + `POST /control`)
- **Verified Discovery File:** `%APPDATA%\hex\local-api.json` (confirmed present on this reference workstation).
- **Verified Schema (`src/local_api/discovery.rs:14-21`):**
  ```json
  {
    "port": 54321,
    "token": "<per-launch-bearer-token>",
    "apiVersion": "2",
    "pid": 12345
  }
  ```
- **Verified Status Query (`POST http://127.0.0.1:<port>/control`, `Authorization: Bearer <token>`):**
  Request: `{"version": 6, "command": "status"}`  
  Verified Response Fields (`docs/cli.md:567-600`):
  - `listener.running` (`bool`), `listener.status` (`Enabled | Waiting for setup | No microphone | Stopped`)
  - `capture.state`: **`idle | recording | transcribing | unknown`**
  - `capture.recording`: **`dictation | service | null`**
  - `meeting.state`: **`idle | starting | recording | stopping | transcribing`**
  - `permissions.microphone`: `"ready" | ...`

### B. Control CLI (`hex status --json`)
- Wraps the exact same `local-api.json` + `POST /control` protocol via `%APPDATA%\hex\bin\hex.com`.
- Stable exit codes (`0` success, `1` error/not-running).

### C. Hex's Native Windows Audio Ducking / Media Pause (`src/windows/audio_control.rs`)
- Hex ALREADY supports `WhileDictating::Duck` (default 20% volume ramp), `WhileDictating::Mute`, and `WhileDictating::PauseMedia` (via WinRT SMTC) on Windows!
- **Crucial insight:** Even in PHŌNĒ **Standalone mode**, if the operator configures Hex's "While dictating" setting to Duck or Mute, Hex will automatically lower Windows audio output during dictation. However, Hex cannot pause PHŌNĒ's speech *position* (so words spoken while muted would be missed unless PHŌNĒ itself pauses and resumes!).

---

## 2. Capability Feasibility Matrix (Mandate FR-010)

| Coordination Signal | Detectable via Official Hex Interface? | Exact Mechanism | Limitation / Latency |
|---|---|---|---|
| **Dictation started / active** | **Yes (Verified)** | Poll `POST /control` `status` (`capture.state == "recording"`) or observe `%LOCALAPPDATA%\hex\logs\live.ndjson` (secondary). | Polling `POST /control` introduces 100–250 ms polling latency; Hex's `/control` does not yet push dictation state over SSE/WebSocket (verified: `src/local_api/meeting_events.rs` covers meetings only). |
| **Dictation completed** | **Yes (Verified)** | `capture.state` transitions `recording -> transcribing -> idle`. | Same polling bound (100–250 ms). |
| **Dictation cancelled** | **Partially (Inferred)** | `capture.state` transitions `recording -> idle` without `transcribing`, or event observed in `live.ndjson`. | Cannot always distinguish zero-speech discard vs explicit cancel from `status` alone. |
| **Meeting recording active** | **Yes (Verified)** | `meeting.state` in `starting | recording | stopping`. | Cleanly exposed in `status`. |
| **Microphone availability** | **Yes (Verified)** | `permissions.microphone` and `listener.status == "No microphone"`. | Exposed directly in `status`. |
| **Foreground application** | **Not via Hex API** | PHŌNĒ reads Windows foreground `HWND` & executable directly via Win32 (`GetForegroundWindow` + `QueryFullProcessImageNameW`), matching Hex's `src/windows/input.rs`. | Independent of Hex; works even when Hex is not installed. |

---

## 3. Recommended Bidirectional Coordination Protocol (Phase 7)

1. **Cooperative Mode (Recommended Default when Hex is detected):**
   - PHŌNĒ checks `%APPDATA%\hex\local-api.json` (read-only) and verifies `pid` is alive.
   - Only while PHŌNĒ is **actively speaking** (zero polling overhead while PHŌNĒ is idle!), a lightweight observer polls Hex `POST /control` (`{"version": 6, "command": "status"}`) at `150 ms` intervals.
   - When `capture.state == "recording"` or `meeting.state == "recording"`:
     - PHŌNĒ immediately transitions its playback state machine from `Speaking` -> `PausedByHex` (sub-50 ms audio stop via `sounddevice` abort, preserving current sentence index in the queue!).
     - This prevents PHŌNĒ's loudspeaker output from leaking into Hex's microphone AND avoids losing spoken sentences.
   - When `capture.state == "idle"` (after configurable resume delay, e.g. `400 ms` settle):
     - PHŌNĒ automatically resumes from the paused sentence (or stays paused if operator enabled "Manual resume after dictation").
2. **Standalone Mode (Fallback / Hex Not Installed):**
   - Zero dependency on Hex.
   - Operator retains immediate manual stop (`Ctrl+Alt+S`) and pause/resume (`Ctrl+Alt+P`) shortcuts.
   - Optional Windows audio-session mic-in-use detection (WASAPI `IAudioSessionManager2` capture-session check) can provide generic pause-on-any-microphone-use in Phase 7.

## 4. Security & Stability Assessment

- Reading `%APPDATA%\hex\local-api.json` is an official, documented client integration pattern used by Hex's own CLI and TypeScript SDK (`docs/cli.md:10-11`).
- PHŌNĒ must **never** store, log, or transmit Hex's bearer token; it reads it into memory strictly to send read-only `status` requests to `127.0.0.1`.
- PHŌNĒ must never send destructive control commands (`dictation`, `quit`, `settings-set`) to Hex unless the operator explicitly enables future Managed mode.
