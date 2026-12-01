# PHŌNĒ — Capability Status Matrix (`STATUS.md`)

**Last Updated:** `2026-12-01`  
**Branch:** `bootstrap/phone-foundation`  
**Allowed Classifications:** `Proposed`, `Investigating`, `Scaffolded`, `Implemented`, `Tested`, `Verified`, `Blocked`, `Deferred`

| Capability | Status | Evidence / Notes |
|---|---|---|
| Environment & toolchain discovery | **Verified** | Windows 11 x64 (`10.0.26300`), Intel Core Ultra 7 265KF, 32 GB RAM, RTX 5070, Python `3.13.15`, `uv 0.13.7`, Node `v26.13.0`, `pnpm 12.25.1`, VS 2022 Build Tools, WebView2 `158.0.4370.45`; `rustc` absent. |
| Hex source audit (`024ccec21cd...`, `v3.5.2`) | **Verified** | 6 reports in `docs/research/HEX_*.md`. |
| Rune source audit & Windows 11 build/headless spike (`73a372dd63b...`) | **Verified** | `docs/research/RUNE_*.md`, `UI_FEASIBILITY_SPIKES.md`; `settings.exe --snap --tree` rendered `106 KB` PNG + `88 KB` tree (`115.6 ms` first frame); `overlay` checked cleanly. |
| Mobile references audit (`sherpa-onnx`, `openmobiletts`, Hex/Rune mobile) | **Verified** | `docs/research/MOBILE_REFERENCE_ANALYSIS.md`, `docs/adr/ADR-004-MOBILE-CROSS-DEVICE.md`, `docs/CROSS_DEVICE.md`. |
| Architecture Decision Records (`ADR-001`..`004`) | **Verified** | `docs/adr/`, `docs/DECISIONS.md`. |
| Core engineering specifications | **Verified** | `AGENTS.md`, `PRD.md`, `SPEC.md`, `ARCHITECTURE.md`, `SECURITY.md`, `API.md`, `UX.md`, `CROSS_DEVICE.md`, `ROADMAP.md`, `ACCEPTANCE.md`, `HANDOFF.md`. |
| Shared Speech Event & Device Contracts (`v1.0` + OpenAPI) | **Verified** | `packages/event-contracts/` (`speech-event.v1.json`, `device-registration.v1.json`, Zod/TS validators, `openapi.json`, 5/5 Vitest tests). |
| Cross-Device Registry, Delivery Router & Claim Dedup | **Verified** | `services/speech-runtime/src/phone_runtime/devices.py` + `/v1/devices/*` routes + minimal push envelopes (`test_cross_device.py` PASSED). |
| Semantic Design Tokens (Dark/Light/AA Contrast) | **Verified** | `packages/design-tokens/` (3/3 Vitest WCAG AA contrast & concentric radius tests). |
| Deterministic Content Filter & Secret Redactor | **Verified** | `services/speech-runtime/src/phone_runtime/filter.py` (7/7 Pytest tests). |
| Priority Scheduler, Deduplicator & Pure State Machine | **Verified** | `queue.py`, `state_machine.py` with `attempt_id` fencing & deterministic replay (3/3 Pytest tests). |
| Security & Policy Engine (Auth, Origin, Host, Rate Limit) | **Verified** | `policy.py`, `api.py` middleware (2 comprehensive Pytest suites covering 12 threat vectors). |
| Kokoro-82M v1.0 ONNX CPU Engine & SHA-256 Model Manager | **Verified** | `engine.py`, `models.py`; 54 voices, 315.3 ms warm synth, RTF 0.125, SHA-256 verified, `test_kokoro_integration.py` PASSED. |
| Audio Playback Engine & Fast Cancellation | **Verified** | `audio.py` (`SoundDeviceAudioPlayer`), 29 endpoints enumerated, **31.55 ms** `OutputStream.abort()` cancellation. |
| Local Gateway (`127.0.0.1:7865` REST + WebSocket) | **Verified** | Live daemon verified (`ajphone serve` -> `doctor`/`status`/`speak --out-wav`, 219.43 MB loaded RSS). |
| `ajphone` CLI & Unified `ajphone check` Gate | **Verified** | `cli.py` + `scripts/ajphone.ps1`; full 5-stage `ajphone check` passes cleanly. |
| Desktop Control Center & Floating Overlay UI | **Tested** | `apps/desktop/` builds cleanly (`1.04 s`, 76.77 kB gzip), 2/2 Vitest semantic overlay tests pass; live interactive browser rendering unverified in headless agent shell. |
| Native Tauri 2 Windows Shell (Tray, Native Hotkeys, `WS_EX_NOACTIVATE` Overlay) | **Tested** | `apps/desktop/src-tauri` compiled (`rustc 1.100.1`, Tauri `2.13.0`, `16.92 MB` exe, `3/3` Rust tests pass); interactive desktop session validation pending. |
| Android On-Device `sherpa-onnx` Kokoro APK Build | **Blocked** | Blocked on installing Android SDK/NDK + JDK (`java`, `adb`, `ANDROID_HOME` absent on host) or running EAS cloud dev build; Expo manifest & TypeScript mobile core verified (`apps/mobile`). |
| iOS Companion & Mobile Production Packaging | **Deferred** | Mobile Amendment Phase 5–8. |
| Chromium Browser Extension & Native Messaging (`apps/browser-extension`, `native_messaging.py`) | **Tested** | Manifest V3, isolated ChatGPT/Claude/Gemini adapters, password/sensitive-domain guards, deduplicator, 4-byte LE Native Messaging host (`3/3` Vitest + Pytest framing tests); live Chrome/Edge sideload validation pending. |
| JavaScript / TypeScript SDK (`packages/sdk-js`) | **Verified** | `@ajdigital/phone-sdk` typed `PhoneClient`, encrypted-endpoint enforcement, full REST + device pairing/claim APIs (`3/3` Vitest tests). |
| Mobile Companion Core & Expo Dev Build Config (`apps/mobile`) | **Tested** | All 3 operating modes (Standalone Kokoro/OS TTS fallback, Desktop Companion with claim dedup, Privacy-Minimal Push + DND + Media3/AVFoundation remote controls) tested (`4/4` Vitest tests); native Android APK build awaits Android SDK/JDK (`ANDROID_HOME` absent on host). |
| Local MCP Server (`ajphone mcp`, `mcp_server.py`) | **Verified** | All 9 mandated tools (`phone_speak`..`phone_get_queue`) over JSON-RPC stdio routed strictly through `PolicyEngine` (`test_mcp_server_tools_and_policy_bounds` PASSED). |
| Python SDK (`packages/sdk-python` / `ajphone`) | **Verified** | Typed `PhoneClient`, encrypted-endpoint guard, auto local-token discovery, `2/2` Pytest tests + Ruff clean. |
| Codex / Claude Code / Antigravity & ONTOS Adapters (`adapters.py`, `ajphone ingest`) | **Verified** | Claude `Stop` hook, Codex App Server JSON-RPC (completed turns + verbatim approvals, streaming deltas ignored), Antigravity/ATLAS ONTOS normalizer (`3/3` Pytest tests). |
| Hex Cooperative Coordinator (`hex_coordinator.py` wired into `SpeechCoordinator`) | **Tested** | Live observer thread polls Hex `%APPDATA%\hex\local-api.json` ONLY while speaking/paused_by_hex (zero idle polling), transitions `Speaking -> PausedByHex -> Speaking`. |
| Windows Installer & Auto-Updater | **Deferred** | Phase 8. |
