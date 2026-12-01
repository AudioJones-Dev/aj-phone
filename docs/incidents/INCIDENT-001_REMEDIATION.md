# INCIDENT-001 — Remediation Summary (`WP-003`..`WP-014`)

**Date:** `2026-12-01`  
**Branch:** `bootstrap/phone-foundation` (synced to review PR [#1](https://github.com/AudioJones-Dev/aj-phone/pull/1))

---

## Core Architectural Invariant Restored

> **Silence by default. Explicit subscription. Bounded playback. Immediate human control.**

## Summary of Code & Operational Remediations

1. **Explicit Speech Admission Policy (`services/speech-runtime/src/phone_runtime/admission.py`, `contracts.py`, `adapters.py`):**
   - Fresh startup ALWAYS enters **`listening_mode = "manual"`**, **`automatic_reading = False`**, `subscribed_sessions = []`.
   - Suppresses `master_muted`, `restricted` classification, `agent_to_agent`, `internal` (including detected subagent/review/background Stop hooks), muted session/source/agent, and unsubscribed/unknown-audience automatic events **before** queueing or synthesis.
   - Tracks every observed session for operator discovery and optional read-only AgentOps linkage (`C:\Users\AJDigital\AgentOps\data\registry.sqlite`).
2. **Operator Listening Modes & Session Controls (`api.py`, `coordinator.py`, `cli.py`):**
   - Implemented all 5 modes: `manual` (default), `focused`, `subscribed`, `notifications`, `broadcast` (human-operator only).
   - Added `/v1/mode`, `/v1/sessions`, `/v1/sessions/{id}/{subscribe,unsubscribe,focus,mute}`, `/v1/sources/{id}/mute`, `/v1/agents/{id}/mute`.
3. **Emergency Audio & Runtime Controls (`coordinator.py`, `api.py`, `cli.py`, `apps/desktop`):**
   - Added **`POST /v1/playback/stop-and-clear`** (`1.38 ms`), **`POST /v1/runtime/shutdown`** (clean authenticated process exit — never hunt for a Python PID), and **Master Mute** zero-backlog suppression.
   - Exposed across Control Center persistent header, Currently Speaking panel, System Tray (`Master Mute`, `Stop & Clear`, `Disable Automatic Reading`, `Shutdown Speech Runtime`, `Exit Desktop Shell`), global shortcuts (`Ctrl+Alt+S` -> Stop & Clear), and CLI (`ajphone stop --clear`, `ajphone mute`, `ajphone unmute`, `ajphone mode manual`, `ajphone sessions`, `ajphone shutdown`).
4. **Desktop Control Center Remediation (`apps/desktop`, `apps/desktop/src-tauri`):**
   - Enabled `tauri/custom-protocol` by default (`7b04d55`), centered/focused `main` window on startup (`2f924a4`), added persistent emergency header, Currently Speaking panel, Listening Modes & Sessions screens, and verified visually via real Win32 screenshot (`phone-native-desktop-live.png`) with zero Vite server dependency.
   - Disabled Uvicorn default access logs (`access_log=False`) so WebSocket query tokens never print to stdout.
5. **Bounded Queue & ONNX Runtime Resource Controls (`config.py`, `queue.py`, `engine.py`):**
   - `max_queue_size=10`, `max_auto_text_chars=900` (~60s; `agent.approval_required` never truncated), `max_queued_text_bytes=32 KiB`, `max_queued_duration_seconds=120 s`, `per_session_rate_limit_per_minute=12`.
   - `Kokoro.from_session` configured with `intra_op_num_threads=4`, `inter_op_num_threads=1`, `enable_cpu_mem_arena=False`, `enable_mem_pattern=False`, plus explicit PCM buffer release (`del synth` + `gc.collect()`).
6. **CLI PATH Installation (`packaging/windows/install-windows.ps1`):**
   - Installs `%LOCALAPPDATA%\AJDigital\PHONE\bin\ajphone.cmd` and safely updates `HKCU\Environment\Path` (deduplicated, reversible on uninstall); verified `ajphone` resolves cleanly from a fresh PowerShell session.
7. **Browser Extension MV3 Bundle (`apps/browser-extension`):**
   - Added MV3 `service_worker.ts`, `content.ts`, and `scripts/bundle.mjs` emitting loadable `dist/{manifest.json,background.js,content.js}` with automatic browser reading **disabled by default** per domain.
8. **Regression Suite (`tests/test_incident_001_regressions.py`):**
   - Added automated regression tests covering every INCIDENT-001 scenario (`28/28` runtime Pytest tests passing).
