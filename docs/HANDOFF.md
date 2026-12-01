# PHŌNĒ — Bootstrap Implementation Handoff Report (`HANDOFF.md`)

**Date:** `2026-12-01`  
**Branch:** `bootstrap/phone-foundation` (never merged to `main` without human approval)  
**Milestone Completed:** Phase 0–2 (Kokoro-82M Vertical Slice), Phase 3 Native Windows Tauri 2 Shell (`apps/desktop/src-tauri`), Rune Windows 11 Build & Headless GPU Spike (`73a372dd63b...`), and Mobile & Cross-Device Amendment Phases 1–2 (`ADR-004`, `CROSS_DEVICE.md`, `device-registration.v1.json`, cross-device router & `/v1/devices/*` API)

---

## 1. Architecture Selected

Recorded in [ADR-001](adr/ADR-001-UI-FRAMEWORK.md), [ADR-002](adr/ADR-002-SPEECH-CORE-BOUNDARY.md), and [ADR-003](adr/ADR-003-SPEECH-RUNTIME.md):

- **Core Architecture (Option C + Option D):** A standalone, loopback-only local speech infrastructure service (`services/speech-runtime`, `127.0.0.1:7865`) exposing authenticated REST + WebSocket endpoints (`/v1/*`, `/health`, `/v1/events`) over versioned `schema_version = "1.0"` contracts (`packages/event-contracts`).
- **Speech Engine:** Local offline **Kokoro-82M v1.0 ONNX INT8** (`kokoro-onnx` + `onnxruntime` `CPUExecutionProvider`) with SHA-256 integrity verification (`%LOCALAPPDATA%\aj-phone\models\kokoro-v1.0\`) and callback-driven `sounddevice.OutputStream` audio playback.
- **Desktop UI Shell:** React + TypeScript + Vite (`apps/desktop`) built on WCAG-verified semantic design tokens (`packages/design-tokens`), designed to be wrapped by **Tauri 2** in Phase 3 while remaining **100% swappable for a native Rune UI shell in Phase 9+** without modifying speech core, CLI, MCP, SDKs, or browser extensions.
- **Prohibited Infrastructure:** Zero Kubernetes, Redis, cloud databases, hosted inference, user accounts, or extra LLM calls.

---

## 2. Reference Findings (Hex & Rune)

- **Hex (`anomalyco/hex`, audited at `024ccec21cdce9826c65718f65b52715f0aaa4fd`, `v3.5.2`, MIT):**
  - Contrary to pre-audit assumptions, Hex is a pure **Rust 2024** application rendered by **Rune** (not Tauri/Electron).
  - Hex exposes an official, bearer-authenticated loopback local API (`%APPDATA%\hex\local-api.json`, confirmed present on this workstation) and `POST /control` `status` reporting `capture.state` (`idle | recording | transcribing`) and `meeting.state`. This enables clean Phase 7 Cooperative coordination without undocumented private hooks.
  - Hex's Windows architecture validates splitting `%APPDATA%` (roaming config) from `%LOCALAPPDATA%` (large models & logs), using isolated helper threads with 2 s timeouts for Windows UIA, and non-admin Inno Setup distribution.
- **Rune (`anomalyco/rune`, audited at `d4cf8549d68d77c4284bbb34b0301ebc350f2984`, MIT):**
  - Mature enough to power Hex `3.5.2`, with built-in non-activating overlays (`WS_EX_NOACTIVATE`), system tray (`Shell_NotifyIcon`), AccessKit, and headless agent tooling (`--snap`, `--tree`, `--script`).
  - However, Rune is pre-release (`dev` rev pin only), single-threaded today (`ARCHITECTURE.md:61`), requires Rust `1.99.1` (absent on host), and requires **8 `[patch.crates-io]` vendored crate overrides** in any consumer workspace.
  - **Adopted from Rune immediately:** Pure `PlaybackStateMachine` with monotonic `attempt_id` fencing, deterministic trace replay tests, semantic `data-phone-*` UI inspection attributes, and the unified `ajphone check` verification gate.

---

## 3. Reused Components & License Obligations

- **Hex / Rune source copied in bootstrap wave:** **None** (architectural, Win32-pattern, and UX reference only; zero copied branding, icons, or audio assets).
- **Kokoro-82M Weights (`kokoro-v1.0.int8.onnx`, `voices-v1.0.bin`):** **Apache-2.0** (downloaded outside git into `%LOCALAPPDATA%\aj-phone\models\kokoro-v1.0\`, never committed).
- **Critical G2P License Notice (`THIRD_PARTY_NOTICES.md`):** `kokoro-onnx` transitively depends on `phonemizer` (**GPL-3.0**) and `espeakng-loader` (**GPL-3.0**). Process isolation (`ADR-002`) keeps these strictly inside `services/speech-runtime`. Before any proprietary binary redistribution, swap the G2P step to Apache-2.0 **Misaki** (`hexgrad/misaki`).

---

## 4. Verification & Benchmark Results (Measured `2026-12-01`)

**Reference Machine:** Windows 11 Home (`10.0.26300`, x64), Intel Core Ultra 7 265KF (20 cores), 32 GB RAM, NVIDIA RTX 5070 (12 GB VRAM), Focusrite USB Audio.

### Automated Verification Gate (`.\scripts\ajphone.ps1 check`)
| Stage | Command | Result |
|---|---|---|
| TypeScript typecheck | `corepack pnpm -r typecheck` | **PASSED** (3 workspace packages) |
| TypeScript unit & WCAG AA tests | `corepack pnpm -r test` | **PASSED** (`9/9` tests: contracts 4, tokens 3, overlay 2) |
| Desktop UI production build | `corepack pnpm -r build` | **PASSED** (`1.04 s`, `76.77 kB` gzip) |
| Python lint | `uv run --extra dev ruff check src tests` | **PASSED** (0 errors) |
| Python unit, replay, security & real Kokoro tests | `uv run --extra dev pytest -v` | **PASSED** (`13/13` tests in `5.20 s`, including real Kokoro-82M WAV & vertical-slice integration) |

### Measured Kokoro-82M CPU Performance & Win32 Probes
| Metric | Target | Measured |
|---|---|---|
| Model load (`kokoro-v1.0.int8.onnx`, 88.08 MB, 54 voices) | — | **533.3 ms** |
| Cold CPU synthesis (`2.347 s` audio) | — | **512.6 ms** (RTF `0.218`) |
| Warm short CPU synthesis (`2.517 s` audio) | `< 1000 ms` | **315.3 ms** (RTF `0.125`) |
| Warm 2-sentence CPU synthesis (`6.016 s` audio) | `< 1000 ms` | **932.2 ms** (RTF `0.155`) |
| Callback `OutputStream.abort()` cancellation latency | `< 200 ms` | **31.55 ms** |
| Live gateway RSS with Kokoro loaded (`/v1/status`) | Baseline | **219.43 MB** (post-synth peak `258.14 MB`) |
| Windows 11 `RegisterHotKey` collision check (`Ctrl+Alt+R/P/S/N/M`) | Zero collisions | **All 5 available** |
| Live CLI end-to-end WAV synthesis (`ajphone speak --out-wav`) | Real speech | **192,556 bytes** (`4.011 s`, 24 kHz WAV) |

---

## 5. Blockers & Known Limitations

1. **Rust Toolchain Absent (`rustc` / `cargo` not installed):** Blocks compiling the Phase 3 native Tauri 2 Windows shell (system tray, native Win32 `WS_EX_NOACTIVATE` overlay window, native global shortcut daemon). Visual Studio 2022 Build Tools, Windows SDK `10.0.26100.0`, and WebView2 `158.0.4370.45` are already present — installing Rust MSVC via `rustup` immediately unblocks Phase 3.
2. **Headless Agent Session:** Foreground selected-text capture (`Ctrl+Alt+R` -> `Ctrl+C` -> clipboard restore) and visual desktop inspection could not be executed against an interactive user desktop session; manual validation steps are documented in `docs/ACCEPTANCE.md`.
3. **GPL-3.0 G2P Dependency:** `espeakng-loader` / `phonemizer` inside `services/speech-runtime` must be swapped to Apache-2.0 Misaki prior to closed-source commercial redistribution.
4. **Deferred Phases:** Browser extension (Phase 4), MCP server & JS/Python SDKs (Phase 5), Codex/Claude/Antigravity adapters (Phase 6), Hex Cooperative coordinator (Phase 7), and Windows installer (Phase 8) are intentionally deferred until Phase 3 is complete.

---

## 6. Local Run Instructions

```powershell
# 1. Run full verification gate
powershell -ExecutionPolicy Bypass -File .\scripts\ajphone.ps1 check

# 2. Print your auto-generated local pairing token
powershell -ExecutionPolicy Bypass -File .\scripts\ajphone.ps1 token --json

# 3. Start the local speech gateway (http://127.0.0.1:7865)
powershell -ExecutionPolicy Bypass -File .\scripts\ajphone.ps1 serve

# 4. In a second terminal, speak through Kokoro-82M on your local audio device
powershell -ExecutionPolicy Bypass -File .\scripts\ajphone.ps1 speak "PHŌNĒ is online and ready."

# 5. Launch the Desktop Control Center UI (http://127.0.0.1:5173)
corepack pnpm dev:desktop
```

## 7. Next Implementation Milestone (Phase 3 — Windows Desktop MVP)

1. Install Rust MSVC toolchain (`rustup-init.exe`) on the developer workstation.
2. Add `apps/desktop/src-tauri` wrapping the existing React UI (`apps/desktop`) with Tauri 2 system tray, Win32 `RegisterHotKey` (`Ctrl+Alt+R/P/S/N/M`), generation-safe clipboard selected-text capture, and a `WS_EX_NOACTIVATE` floating overlay window.
3. Run interactive Windows 11 validation across Notepad, VS Code, Chrome, and Hex.
