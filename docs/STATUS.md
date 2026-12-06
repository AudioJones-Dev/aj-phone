# PHŌNĒ — Capability Status Matrix (`STATUS.md`)

**Last Updated:** `2026-12-01`  
**Branch:** `bootstrap/phone-foundation` (**Feature Freeze Active — `v0.1.0-alpha.1` Private Operational Qualification**)  
**Allowed Classifications:** `Proposed`, `Investigating`, `Scaffolded`, `Implemented`, `Tested`, `Verified`, `Blocked`, `Deferred`  
**Qualification Packet:** `docs/DEPLOYMENT_COMPLETION_PLAN.md` · `docs/VALIDATION_REPORT.md` · `docs/OPERATOR_TEST_CHECKLIST.md` · `docs/RELEASE_BLOCKERS.md` · `docs/LICENSING_DECISION.md` · `docs/ONTOS_COMPATIBILITY_REPORT.md` · `docs/GITHUB_RELEASE_PLAN.md` · `docs/INSTALLER_VERIFICATION_REPORT.md`

> **INCIDENT-001 Status (2026-12-01):** Remediated and running under controlled restart in **Manual mode** (`127.0.0.1:7865`, automatic reading OFF, broadcast OFF, zero session subscriptions, empty queue). All automated remediations are verified (`55/55` automated tests). Currently in **Phase 8 (Human Acceptance)** awaiting operator evidence for the 18-item gate ([INCIDENT-001_ACCEPTANCE.md](incidents/INCIDENT-001_ACCEPTANCE.md)). PR #1 and AgentOps incident hold (`50cb0e96-87d8-4e72-b0c4-ff803da3396b`) remain active; public release remains blocked (`BLK-001`..`BLK-005`).

| Capability | Status | Evidence / Notes |
|---|---|---|
| Environment & toolchain discovery | **Verified** | Windows 11 x64 (`10.0.26300`), Intel Core Ultra 7 265KF, 32 GB RAM, RTX 5070, Python `3.13.15`, `uv 0.13.7`, Node `v26.13.0`, `corepack pnpm 12.25.1`, Rust `1.100.1` + `1.99.1`, VS 2022 Build Tools, WebView2 `158.0.4370.45`, Hex `3.5.2`, Chrome, Edge. |
| Hex source audit (`024ccec21cd...`, `v3.5.2`) | **Verified** | 6 reports in `docs/research/HEX_*.md`. |
| Rune source audit & isolated WP-006 prototype (`73a372dd63b...`) | **Verified** | `prototypes/rune-desktop/` (`2/2` Rust tests, `198.8 ms` GPU init, `83.17 ms` first frame, AccessKit `--tree`, linear-RGB AJDS PNGs) & `docs/research/RUNE_PROTOTYPE_EVALUATION.md`; decision: retain Tauri 2 for `v0.1.0`. |
| Mobile references audit (`sherpa-onnx`, `openmobiletts`, Hex/Rune mobile) | **Verified** | `docs/research/MOBILE_REFERENCE_ANALYSIS.md`, `docs/adr/ADR-004-MOBILE-CROSS-DEVICE.md`, `docs/CROSS_DEVICE.md`. |
| Architecture Decision Records (`ADR-001`..`004`) | **Verified** | `docs/adr/`, `docs/DECISIONS.md`. |
| Core engineering & validation specifications | **Verified** | `AGENTS.md`, `PRD.md`, `SPEC.md`, `ARCHITECTURE.md`, `SECURITY.md`, `API.md`, `UX.md`, `CROSS_DEVICE.md`, `ROADMAP.md`, `ACCEPTANCE.md`, `INSTALL_WINDOWS.md`, `VALIDATION_REPORT.md`, `HANDOFF.md`. |
| AJDS 0.1.0 Editorial Intelligence Design Tokens | **Verified** | `packages/design-tokens/` (`#080808`, `#0F0F0F`, `#E8FF5A`, `#4DACFF`, `#3DFFB0`, `#FFB340`, `#FF4545`, `#F2F2F2`; Syne/DM Sans/DM Mono; 3/3 Vitest WCAG AA contrast tests; live-rendered in Desktop & Rune). |
| Shared Speech Event & Device Contracts (`v1.0` + OpenAPI) | **Verified** | `packages/event-contracts/` (`speech-event.v1.json`, `device-registration.v1.json`, Zod/TS validators, `openapi.json`, 5/5 Vitest tests). |
| Cross-Device Registry, Delivery Router & Claim Dedup | **Verified** | `services/speech-runtime/src/phone_runtime/devices.py` + `/v1/devices/*` routes + minimal push envelopes (`test_cross_device.py` PASSED). |
| Deterministic Content Filter & Secret Redactor | **Verified** | `services/speech-runtime/src/phone_runtime/filter.py` (7/7 Pytest tests). |
| Priority Scheduler, Deduplicator & Pure State Machine | **Verified** | `queue.py`, `state_machine.py` with `attempt_id` fencing & deterministic replay (3/3 Pytest tests). |
| Security & Policy Engine (Auth, Origin, Host, Rate Limit, Log Privacy) | **Verified** | Live-runtime verified (`401`/`403`/`413`/`422`, `0` token/transcript leaks in logs) + 2 Pytest suites. |
| Kokoro-82M v1.0 ONNX CPU Engine & SHA-256 Model Manager | **Verified** | `engine.py`, `models.py`; 54 voices, `315.3 ms` warm synth (RTF 0.125), **true E2E time-to-first-audible-speech `506.87–675.83 ms` warm / `1215.35 ms` cold**, SHA-256 verified, `215.59 MB` RSS. |
| Audio Playback Engine & Fast Cancellation | **Verified** | `audio.py` (`SoundDeviceAudioPlayer`), 16+ live Windows endpoints enumerated, **`1.04 ms`** HTTP stop / **`31.55 ms`** audio abort. |
| Local Gateway (`127.0.0.1:7865` REST + WebSocket) | **Verified** | Live daemon verified (`1.73s`–`2.63s` startup to ready). |
| `ajphone` CLI & 7-Stage `ajphone check` Gate | **Verified** | `cli.py` + `scripts/ajphone.ps1`; all 7 stages pass (`47` automated tests + `2` Rune tests = `49`). |
| Desktop Control Center & Floating Overlay UI | **Verified** | Live-connected screenshot verified on `http://127.0.0.1:1420` -> `127.0.0.1:7865` showing live `kokoro-onnx` & Focusrite USB Audio (`2/2` Vitest tests). |
| Native Tauri 2 Windows Shell (`apps/desktop/src-tauri`) | **Tested** | Release binary `11.12 MB` (`37.69 MB` RSS, clean launch & terminate), `3/3` Rust tests; interactive tray/hotkey/selected-text session requires human operator verification. |
| Hex 3.5.2 Cooperative Coordinator (`hex_coordinator.py`) | **Tested** | Live Hex `3.5.2` discovery on port `57155` (`10.51 ms` p50 / `11.11 ms` p95 poll, `15.62 ms` CPU/15 polls, zero idle polling) + manual-pause/disconnect state-machine unit tests; live mic dictation acoustic check awaits interactive operator. |
| Claude Code / Codex / Antigravity / ONTOS Adapters | **Verified** | Live CLI ingest verified for `claude-hook` (deduped), `codex-jsonl` (ignores deltas, speaks approvals verbatim), and `ontos` (CloudEvents 1.0 + `restricted` guard); Codex existing GUI session capture explicitly unsupported. |
| Chromium MV3 Extension & Native Messaging | **Tested** | Live `ajphone native-host` framed stdio & `403` origin rejection verified + `3/3` Vitest tests; Chrome/Edge interactive sideload awaits user browser session. |
| JavaScript (`@ajdigital/phone-sdk`) & Python (`ajphone`) SDKs | **Verified** | `3/3` Vitest + `2/2` Pytest tests pass; encrypted-endpoint guards enforced. |
| Local MCP Server (`ajphone mcp`, 9 tools) | **Verified** | JSON-RPC stdio server routed through `PolicyEngine` (`test_integrations_phase457.py` PASSED). |
| Ecosystem Registration (`AgentOps`, `ATLAS`, `KYVERNA`, `ELENCHOS`, `ONTOS`) | **Implemented** | `SERVICE_MANIFEST.json`, `AGENTOPS_REGISTRATION.json`, `ONTOS_COMPATIBILITY_REPORT.md` (reconciled against `ontos` `v0.2.0` `d822865`), `ELENCHOS_READINESS_HANDOFF.md`. |
| Windows Per-User Installer Candidate (`packaging/windows/`) | **Tested** | `install-windows.ps1` Install/Upgrade/Recover/Uninstall verified end-to-end in isolated sandbox (`PHONE.lnk` UTF-8 fix verified; `11.12 MB` release exe SHA-256 recorded in `INSTALLER_VERIFICATION_REPORT.md`); Inno Setup `.exe` build blocked on `iscc.exe` (`BLK-005`). |
| Independent ELENCHOS Automated Review | **Blocked** | `BLK-001`: `Elenchos AI v0.2.0` reports `ready: false` (`ELENCHOS_RUNTIME_ROOT` & `report_validator` missing); handoff published at `docs/handoffs/ELENCHOS_READINESS_HANDOFF.md`. |
| Runtime Licensing Compliance (`ADR-003` / Misaki) | **Blocked** | `BLK-002`: Full 45-package Python audit & Apache-2.0 Misaki evaluation in `docs/LICENSING_DECISION.md`; safe for personal use, blocks closed-source binary distribution. |
| Mobile Companion Core (`apps/mobile`) | **Tested** | 3-mode core & Expo Dev Build config tested (`4/4` Vitest tests); Android APK build **Blocked** on Android SDK/JDK (`ANDROID_HOME` absent). |
| iOS Companion & Mobile Production Packaging | **Deferred** | Mobile Amendment Phase 5–8. |
