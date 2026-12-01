# INCIDENT-001 — Root Cause Analysis (`WP-002`)

**Date:** `2026-12-01`  
**Evidence Limitation (Honest Statement):** Because PID `72484` was terminated during emergency containment (`OBS-006`) and PHŌNĒ enforces zero raw transcript persistence by default (`ADR-002`), historical per-event session IDs and spoken payload contents from the 15 live `POST /v1/speak` calls in `task-764.log` are **not** recoverable retroactively. No retrospective event logs were fabricated.

---

## 1. Confirmed Findings (Code & Preserved Runtime Log Evidence)

1. **Unconditional Automatic Admission (`coordinator.py:202` prior to remediation):**
   - `SpeechCoordinator` initialized `self.automatic_reading = True` with **no** listening-mode state machine (`manual` / `focused` / `subscribed`), **no** session subscription registry, and **no** audience gate (`human_operator` vs `agent_to_agent` / `internal` / `unknown`).
   - Preserved `task-764.log` confirmed **`15` live `POST /v1/speak HTTP/1.1 200 OK`** requests arrived during the ~21-minute window after hooks were activated, and every single one bypassed human opt-in.
2. **Global `Stop` Hooks Fired Across All Sessions Without Audience Differentiation (`adapters.py`):**
   - Both `~/.claude/settings.json` and `~/.codex/hooks.json` invoked `ajphone ingest` on `Stop` with `playback_mode="automatic"`.
   - Provider `Stop` hook JSON payloads (`session_id`, `cwd`, `last_assistant_message`) do **not** guarantee that a turn was addressed to the human operator — subagents, automated code-review gates (`stop-review-gate-hook.mjs`), and background sessions also emit `Stop` events.
3. **Master Mute Did Not Prevent Queue Backlog Accumulation (`coordinator.py:300-370`):**
   - Prior to remediation, `submit_event()` did not check `self._state.muted`, allowing up to `50` pending events to accumulate silently while muted. `POST /v1/playback/stop` only cleared `_active_item`, leaving queued items to play immediately afterward.
4. **Unbounded ONNX Runtime Threading & Memory Arena + Unbounded Automatic Response Length (`engine.py:76`, `queue.py:43`):**
   - `Kokoro(model_path, voices_path)` used default ONNX Runtime `SessionOptions`: `intra_op_num_threads=0` (spawning across all 20 cores of the Intel Core Ultra 7 265KF, explaining `3,461 s` = `57.7 min` cumulative CPU time during ~21 min of wall time) and `enable_cpu_mem_arena=True` / `enable_mem_pattern=True` (retaining large variable-length tensor arenas, driving `935 MiB` working set and `1.84 GiB` private commit).
   - `PrioritySpeechQueue` allowed `max_size=50` with no byte cap, no estimated duration cap, no per-session rate limit, and no automatic response length cap (up to `8,000` chars per event -> minutes of continuous synthesis per turn).
5. **Packaged Desktop Binary Omitted Tauri `custom-protocol` (`apps/desktop/src-tauri/Cargo.toml`):**
   - Building with raw `cargo build --release` without `tauri/custom-protocol` caused the binary to point WebView2 at `devUrl` (`http://127.0.0.1:5173`) instead of embedded `apps/desktop/dist`, leaving no usable Control Center when Vite wasn't running.
6. **CLI Omitted From Installer & User `PATH` (`packaging/windows/install-windows.ps1`):**
   - Installer copied `aj-phone-desktop.exe` only and never created `%LOCALAPPDATA%\AJDigital\PHONE\bin\ajphone.cmd` or added it to `HKCU\Environment\Path`, causing `ajphone stop` -> `CommandNotFoundException`.

---

## 2. Competing Hypotheses Evaluated

| Hypothesis | Verdict | Evidence |
|---|---|---|
| **Multiple active Codex/Claude sessions & subagents firing global `Stop` hooks** | **Probable Primary Trigger** | Confirmed 15 `POST /v1/speak 200 OK` calls in `task-764.log` with `automatic_reading=True` and zero session filtering. |
| **Long multi-paragraph agent responses saturating synthesis** | **Confirmed Contributing Factor** | No automatic text-length cap existed (`max_length=8000`); default 20-thread ONNX CPU arena caused `57.7 min` cumulative CPU and `1.84 GiB` private commit. |
| **Queue accumulation while trying to stop/mute** | **Confirmed Contributing Factor** | `stop()` did not clear pending items and `muted=True` still admitted up to 50 items into `self.queue`. |
| **Hook-safe retry storm** | **Ruled Out** | `--hook-safe` executes once per hook invocation and exits `0` immediately with no retry loop. |
| **Hex acoustic feedback loop (Hex dictating PHŌNĒ speech back into agent)** | **Unverified / Unknown** | Hex `3.5.2` was running (`PID 25992`, `idle` at probe time), and live microphone interaction was not recorded during the incident; requires interactive operator test (`WP-010`) before claiming acoustic feedback immunity. |
| **True Python object memory leak vs ONNX arena retention** | **Arena Retention Confirmed in Soak** | Disabling `enable_cpu_mem_arena`/`enable_mem_pattern`, capping `intra_op_num_threads=4`, and explicitly releasing chunk PCM buffers kept RSS flat at **`217.98 MB`** and private memory flat at **`798.89 MB`** (`+5 MB` delta across 8 real Kokoro syntheses + 15-item flood). |
