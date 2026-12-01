# PHŌNĒ — Implementation Roadmap (`ROADMAP.md`)

| Phase | Name | Scope & Exit Gate | Status |
|---|---|---|---|
| **Phase 0** | Discovery & Feasibility | Environment audit, Hex & Rune source investigation, Kokoro-82M CPU synthesis & cancellation benchmarks, Codex/Claude/Hex integration research, ADRs 001–003. | **Verified** |
| **Phase 1** | Repository Bootstrap | Monorepo (`pnpm` + `uv`), shared JSON Schema + TS/Python contracts, design tokens, CI workflow, `ajphone check` gate, foundational tests, authoritative docs. | **In Progress** |
| **Phase 2** | Speech Core Vertical Slice | `SpeechEngine` abstraction, real `KokoroOnnxEngine` + SHA-256 Model Manager, callback `OutputStream` audio playback (`< 50 ms` cancel), pure `PlaybackStateMachine`, bounded priority queue, deterministic content filter, deduplicator, authenticated loopback API + WebSocket, `ajphone` CLI. Exit gate: real offline speech synthesis & local playback verified. | **In Progress** |
| **Phase 3** | Windows Desktop MVP | Tauri 2 native host (requires Rust MSVC toolchain), system tray (`Shell_NotifyIcon`), global shortcuts (`Ctrl+Alt+R/P/S/N/M`), selected-text capture with clipboard preservation, non-activating `WS_EX_NOACTIVATE` floating overlay, onboarding wizard, output device switching. | **Planned** (Desktop React UI foundation built in Bootstrap; native Tauri host awaits `rustc`) |
| **Phase 4** | Browser Integration | Manifest V3 extension for Chrome/Edge, Native Messaging host, per-domain permissions, isolated ChatGPT Web adapter with response completion detection & deduplication. | **Deferred** |
| **Phase 5** | Developer Interfaces | Full OpenAPI export, local MCP server (`phone_speak`, `phone_stop`, etc.), `@ajdigital/phone-sdk` (JS/TS), `ajphone` Python SDK, scoped pairing manager. | **Deferred** (Core REST API & CLI live in Phase 2) |
| **Phase 6** | Agent Integrations | Codex App Server adapter, Claude Code `Stop` hook adapter, Antigravity adapter, multi-agent voice profiles, approval notifications. | **Deferred** |
| **Phase 7** | Hex Coordination | Cooperative Hex `local-api.json` + `POST /control` status observer (`PausedByHex`), acoustic feedback prevention, manual fallback. | **Deferred** |
| **Phase 8** | Distribution | Per-user Windows installer (Inno Setup / NSIS), model provisioning UX, upgrades/uninstall validation, SBOM, security & performance audit. | **Deferred** |
| **Phase 9** | Ecosystem Integration | ARO, ATLAS, Elenchos, optional native Rune UI shell, macOS/Linux support, Piper / OS-native / opt-in cloud speech engines. | **Deferred** |
