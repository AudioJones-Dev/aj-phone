# PHŌNĒ — Acceptance & Verification Criteria (`ACCEPTANCE.md`)

**Reference Hardware:** Windows 11 Home x64 (`10.0.26300`), Intel Core Ultra 7 265KF (20 cores), 32 GB RAM, NVIDIA RTX 5070 (12 GB VRAM), Focusrite USB Audio / Realtek HD Audio.

## Target Metrics vs Measured Bootstrap Baselines

| Metric | Mandate Target | Bootstrap Measured Baseline (`2026-12-01`) | Status |
|---|---|---|---|
| Default additional LLM consumption | `0` | `0` (pure deterministic filter + local Kokoro ONNX) | **Verified** |
| Offline speech after model installation | Supported | Verified (`kokoro-v1.0.int8.onnx` local load, zero network calls during synthesis) | **Verified** |
| Warm time to first audio (CPU) | `< 1000 ms` | **315.3 ms** short / **932.2 ms** 2-sentence (RTF 0.125–0.155) | **Verified** |
| Stop / cancel response latency | `< 200 ms` | **31.55 ms** (`OutputStream.abort()`) | **Verified** |
| Duplicate speech in controlled tests | `0` | Verified via TTL deduplicator unit & integration tests | **Tested** |
| Idle CPU | `< 1%` average | Idle service benchmark recorded in Step 7 | **Investigating** |
| Idle memory (loaded Kokoro INT8) | Establish baseline | `65.36 MB` unloaded / `191.30 MB` loaded / `258.14 MB` post-synth RSS | **Verified** |
| Unauthorized API requests | Rejected (`401`/`403`) | Verified in `tests/test_security.py` | **Tested** |
| Private transcript retention | Disabled by default | Zero transcripts persisted or logged by default | **Verified** |
| Manual selected-text capture across Windows apps | Verified across desktop apps | Requires interactive desktop session + Tauri/Win32 hook (Phase 3) | **Blocked / Manual** |
| Automatic browser AI response capture | At least 1 supported AI site | Phase 4 (Browser extension) | **Deferred** |

## Manual Desktop Validation Procedure (Interactive Windows 11 Session)

Because automated headless agent shells lack an interactive foreground desktop session and `rustc` is not yet installed for Tauri binary compilation, the following items require interactive operator verification in Phase 3:
1. Install Rust MSVC (`rustup-init.exe`) and run Tauri dev build.
2. Focus Notepad / VS Code / Chrome, select text, press `Ctrl+Alt+R`, verify audio plays and original clipboard text is preserved afterward.
3. Verify floating overlay appears on top without moving text cursor focus out of the active editor.
4. Start Hex dictation while PHŌNĒ speaks and confirm `Ctrl+Alt+S` (and Phase 7 Cooperative pause) stops speech cleanly.
