# PHŌNĒ — Capability Status Matrix (`STATUS.md`)

**Last Updated:** `2026-12-01`  
**Branch:** `bootstrap/phone-foundation`  
**Allowed Classifications:** `Proposed`, `Investigating`, `Scaffolded`, `Implemented`, `Tested`, `Verified`, `Blocked`, `Deferred`

| Capability | Status | Evidence / Notes |
|---|---|---|
| Environment & toolchain discovery | **Verified** | Windows 11 x64, Ultra 7 265KF, 32 GB RAM, RTX 5070, Python 3.13.15, uv 0.13.7, Node 26.13.0, pnpm 12.25.1, VS 2022 Build Tools, WebView2 158; `rustc` absent. |
| Hex source audit (`024ccec21cd...`) | **Verified** | `docs/research/HEX_*.md` (6 reports). |
| Rune source audit (`d4cf8549d68d...`) | **Verified** | `docs/research/RUNE_*.md`, `UI_FRAMEWORK_COMPARISON.md`. |
| Architecture Decision Records (`ADR-001`..`003`) | **Verified** | `docs/adr/`, `docs/DECISIONS.md`. |
| Core engineering specifications | **Verified** | `AGENTS.md`, `PRD.md`, `SPEC.md`, `ARCHITECTURE.md`, `SECURITY.md`, `API.md`, `UX.md`, `ROADMAP.md`, `ACCEPTANCE.md`. |
| Shared Speech Event Contract (`v1.0`) | **Investigating** | Scheduled in Step 5 (`packages/event-contracts`). |
| Semantic Design Tokens (`packages/design-tokens`) | **Investigating** | Scheduled in Step 5. |
| Kokoro-82M CPU Synthesis & Cancellation Spike | **Verified** | 315.3 ms warm synth, 31.55 ms abort, 54 voices, SHA-256 recorded. |
| Speech Runtime Service (`services/speech-runtime`) | **Investigating** | Scheduled in Step 6. |
| `ajphone` CLI (`speak`, `stop`, `status`, `voices`, `models`, `queue`, `doctor`, `check`) | **Investigating** | Scheduled in Step 6. |
| Desktop Control Center & Floating Overlay UI (`apps/desktop`) | **Investigating** | Scheduled in Step 6 (React/TS over live gateway). |
| Native Tauri 2 Windows Shell (tray, native hotkeys, `WS_EX_NOACTIVATE` window) | **Blocked** | Blocked on host `rustc`/`cargo` installation; React UI + Win32 hotkey probe verified independently. |
| Chromium Browser Extension & Native Messaging | **Deferred** | Phase 4. |
| Local MCP Server & JS/Python SDKs | **Deferred** | Phase 5. |
| Codex / Claude Code / Antigravity Adapters | **Deferred** | Phase 6 (`docs/research/INTEGRATIONS_FEASIBILITY.md` completed). |
| Hex Cooperative Coordinator | **Deferred** | Phase 7 (`docs/research/HEX_INTEGRATION_FEASIBILITY.md` completed). |
| Windows Installer & Auto-Updater | **Deferred** | Phase 8. |
