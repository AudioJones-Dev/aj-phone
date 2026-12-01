# Hex Reference Analysis

**Reference Repository:** `https://github.com/anomalyco/hex`  
**Verified Commit SHA:** `024ccec21cdce9826c65718f65b52715f0aaa4fd`  
**Verified Package Version:** `3.5.2` (`Cargo.toml`)  
**Commit Date:** `2026-12-01 17:16:29 +0000`  
**License:** MIT License (Copyright Anomaly Innovations, Inc. / contributors; see `LICENSE` and `THIRD_PARTY_NOTICES.md`)  
**Audit Date:** `2026-12-01`  
**Isolation Location:** Cloned outside the PHŌNĒ repository into an isolated scratch workspace (`refs/hex`).

---

## 1. Executive Summary (Verified Facts)

A source-level audit of `anomalyco/hex` at `024ccec21cdce9826c65718f65b52715f0aaa4fd` reveals a critical architectural fact that differs from earlier pre-audit assumptions:

- **Hex is NOT a Tauri or Electron application.** Hex `3.5.2` is a pure **Rust 2024** native desktop application whose cross-platform UI and floating HUD are rendered by **Rune** (`anomalyco/rune`, pinned at `9d4b4636f1f7e6d172053a0b6469a334c0bfc227` inside `Cargo.toml`).
- **Hex ships a documented, bearer-authenticated Local API** (`src/local_api.rs`, `%APPDATA%\hex\local-api.json`) alongside a cross-platform control CLI (`src/control/cli.rs`, `docs/cli.md`), an MCP server (`hex mcp` via `rmcp 3.5.1`), and a TypeScript SDK (`sdk/typescript`).
- **Hex already implements Windows audio output ducking/muting/pausing during dictation** (`src/windows/audio_control.rs`, `src/audio/output_ducking.rs`) and exposes live `capture.state` (`idle | recording | transcribing | unknown`) and `meeting.state` through `POST /control` (`{"version": 6, "command": "status"}`).

---

## 2. Capability Classification Matrix

Every capability listed in Mandate Section 3.1 is classified below strictly by source evidence:

| Capability | Classification | Verified Source Evidence (`024ccec21cd...`) |
|---|---|---|
| Repository organization | **Verified** | Root Rust binary crate (`hex`) + Cargo workspace members (`crates/console`, `crates/router`), excluded helper crates (`crates/capture`, `crates/capture-core`), mobile targets (`ios/`, `android/`), `sdk/typescript/`, `packaging/`, `perf/`, `docs/`. |
| Desktop application framework | **Verified** | **Rune** (`rune`, `rune-kit`, `rune-motion`, `rune-theme-opencode`) pinned to git rev `9d4b4636f1f7e6d172053a0b6469a334c0bfc227` with 6 `[patch.crates-io]` overrides in `Cargo.toml`. |
| Frontend framework | **Not Applicable** | No React/HTML/CSS webview desktop frontend exists. UI is authored in Rust via `rune` and `rune-kit` (`src/rune_ui/`). `site/` is marketing/docs only. |
| Native runtime | **Verified** | Rust `edition = "2024"`, Tokio (`1.54.1`) for async/MCP, dedicated OS threads for runtime, UI, audio, and local HTTP API (`std::net::TcpListener`, 4 worker threads). |
| Operating-system abstraction | **Verified** | Platform-split modules: `src/windows/` (`windows-sys`, `windows`), `src/linux/` (`x11rb`, `wayland-client`, `zbus`), `src/macos_rune/` (`objc2*`, Swift bridges). Capabilities declared via `src/rune_ui/platform.rs`. |
| Global keyboard shortcuts | **Verified** | On Windows, low-level keyboard hook (`SetWindowsHookExW` / `KBDLLHOOKSTRUCT`) in `src/windows/input.rs` + `src/windows/input/*` (chord detection, hold/toggle/double-tap, modifier masking, watchdog). Default dictation key is bare Left Alt; Paste Last is `Ctrl+Alt+V`. |
| System tray lifecycle | **Verified** | Resident tray process (`src/windows/rune.rs`, `src/desktop/tray_icon.rs`, `src/desktop/tray_menu.rs`) driven by Rune's `Tray` (`Shell_NotifyIcon` on Windows). Uses `keep_running` + `release_gpu_when_closed` and `--hidden` login launch. |
| Floating overlays | **Verified** | `src/rune_hud.rs` + `src/rune_hud.wgsl` (click-through non-activating Rune overlay, `WS_EX_NOACTIVATE` topmost tool window on Windows, 304x80 pt, custom WGSL Dot scope compositor) plus `src/rune_ui/meeting_capsules.rs`. |
| Native window positioning | **Verified** | Managed via `rune::OverlayPlacement`, `ScreenEdge`, `src/rune_hud/hud_placement.rs`, `src/rune_hud/dock.rs`, and `keep_window_frame` on main window reopen. |
| Focus & foreground app detection | **Verified** | `src/windows/input/activity.rs` (`foreground_window`), `src/windows/input.rs` (`window_process_path` via `GetWindowThreadProcessId` + `QueryFullProcessImageNameW`), `src/windows/context.rs`. |
| Clipboard operations | **Verified** | `arboard 3.6.1` (`SetExtWindows`), `GetClipboardSequenceNumber`, `CountClipboardFormats`, and generation-safe restore in `src/windows/paste.rs` + `src/paste/clipboard_restore.rs`. |
| Text injection | **Verified** | `SendInput` (`VK_CONTROL` + `VK_V` / scancode mapping via `MapVirtualKeyExW`) in `src/windows/paste.rs`, with paste pacing and settle waits (`src/paste/pacing.rs`, `src/paste/settle.rs`). |
| Audio device enumeration | **Verified** | `cpal 0.18.2`, `src/audio/devices.rs`, `src/audio/default_endpoint.rs`, `src/audio/wasapi_capture.rs`, `src/audio/output_route.rs`. |
| Microphone access | **Verified** | WASAPI capture on Windows (`src/audio/wasapi_capture.rs`), CoreAudio on macOS, PipeWire/ALSA on Linux; microphone activity monitor (`src/microphone_activity.rs`). |
| Local inference execution | **Verified** | Speech-to-text via `transcribe-cpp = 0.4.1` (patched anomalyco fork using ggml + Vulkan 1.2 on Windows x64, CPU fallback & ARM64), plus `tract-onnx 0.23.11` for cleanup tagger (`src/dictation/cleanup/v2/onnx.rs`). **No TTS inference.** |
| Model downloading & verification | **Verified** | HTTPS downloads via `ureq 3.4.2` (`native-tls`) in `src/net.rs` and `src/transcription/`, SHA-256 verification via `sha2 0.11.0`, Hugging Face cache scanning, custom GGUF import/repair (`docs/cli.md`). |
| Model storage | **Verified** | Windows split: roaming config/history in `%APPDATA%\hex`, machine-local models and logs in `%LOCALAPPDATA%\hex` (`src/app_paths.rs`, `docs/windows.md` lines 207-212) to avoid roaming profile sync bloat. |
| Background process management | **Verified** | Single-instance Windows named event (`src/windows/rune.rs`, `src/desktop/instance.rs`), dedicated runtime thread (`WindowsDesktopHost`), `hex service --embedded` for SDK child mode. |
| IPC | **Verified** | Loopback HTTP/1.1 local API (`127.0.0.1:<ephemeral>`, bearer token in owner-only `%APPDATA%\hex\local-api.json`), internal `std::sync::mpsc` channels between UI and runtime threads. |
| Settings persistence | **Verified** | JSON (`settings.json`) with `serde_path_to_error` validation and atomic persistence (`src/app_settings/persistence.rs`). |
| Application-specific profiles | **Verified** | Contextual Modes keyed by foreground application (`src/dictation/modes.rs`, `src/application_catalog/windows.rs`, `src/rune_ui/modes.rs`). |
| Local history | **Verified** | Retained text history in `history.json` with configurable retention window and size caps (`src/history.rs`); captured audio is never retained by default. |
| Error handling & logging | **Verified** | `color-eyre 0.6.5`, `tracing 0.1.44`, `tracing-subscriber`, structured event log `logs\live.ndjson`, process/panic log `logs\process.log`. Privacy unit tests (`src/capture_host/log_privacy_tests.rs`). |
| Installer generation & updates | **Verified** | Per-user Inno Setup installer (`packaging/windows/hex.iss`, `PrivilegesRequired=lowest`), managed versioned directory (`%APPDATA%\hex\versions\<ver>\`), console shim (`hex.com`), signed self-updater (`src/updater/windows.rs`). |
| Cross-platform packaging | **Verified** | Windows Inno Setup + PS1 script (`packaging/windows/`), macOS DMG/Homebrew (`packaging/macos/`, `packaging/homebrew/`), Linux AUR/desktop (`packaging/linux/`, `packaging/aur/`), Nix (`flake.nix`). |
| Accessibility interfaces | **Verified** | Read-only Windows UI Automation client (`src/accessibility/uia.rs`, `CUIAutomation8`, cached subtree queries, 2000 ms provider timeout, budget caps, helper thread isolation, never reads password fields) + AccessKit for own UI via Rune. |
| CLI architecture | **Verified** | `clap 4.6.7` (`src/main.rs`, `src/control/cli.rs`), `--json` versioned wire protocol (`v6`), idempotent commands, stable exit codes (`0`, `1`, `2`, `4`), shell completions (`clap_complete`), Windows `hex.com` console wrapper. |
| Permission management | **Verified** | Per-OS capability & permission flow (`src/desktop/onboarding.rs`, `src/capture_host/permissions.rs`); Windows requires no admin privileges and tracks mic/model readiness. |
| User onboarding | **Verified** | State-machine-driven `Tour` (`src/rune_ui/onboarding.rs`, `src/desktop/onboarding.rs`), replayable via `hex onboarding reset`. |
| UI components & design tokens | **Verified** | `rune-kit` + `rune-theme-opencode` + `METRICS` / `MODAL` / `CAPSULE` spatial scale (`docs/design-system.md`). |
| Motion & interaction patterns | **Verified** | Instant hover (`hover_motion_within(INSTANT, INSTANT)`), analytic springs (`rune-motion`), deterministic `--snap` visual goldens. |
| Idle resource consumption | **Verified** | Benchmarked via `strobe` (`docs/perf.md`, `perf/idle.bench.ts`). Documented Windows listening-at-rest check: `cpu.work 27,219 µs · cpu.wakes 134/s` over 8 s window; GPU released when main window closed (`release_gpu_when_closed`). |
| Security boundaries | **Verified** | Loopback-only HTTP API with per-launch bearer token in owner-only `local-api.json`, strict request size limits (`MAX_HEADER_BYTES = 16 KiB`, `MAX_CONTROL_BYTES = 64 KiB`), `zeroize` crate, QuickJS transformation sandbox (1 s / 64 MiB limit), UIA password-field exclusion, no transcript logging. |
| Browser extension | **Unavailable / Not Present** | No browser extension exists in the Hex repository. Browser media interaction is handled via OS media controls (`src/audio/browser_media.rs`) and UIA (`src/accessibility/uia.rs`). |
| Text-to-speech engine | **Unavailable / Not Present** | Hex performs speech-to-text only. Its only TTS usage is generating synthetic WAV fixtures using OS speech in `perf/seeds/dictation.ts`. |

---

## 3. Architectural Inference for PHŌNĒ

1. **Direct architectural symmetry:** Hex's separation between its tray/daemon runtime (`WindowsDesktopHost`), authenticated loopback local API (`local-api.json` + `POST /control`), CLI (`hex.com`), MCP server (`hex mcp`), and UI shell (`rune_ui`) validates PHŌNĒ's "Infrastructure first, Application second" mandate.
2. **High-value Windows lessons already paid for by Hex:**
   - Splitting `%APPDATA%` (roaming settings) from `%LOCALAPPDATA%` (models + logs) prevents Windows roaming-profile login slowdowns.
   - Non-activating floating overlays on Windows require `WS_EX_NOACTIVATE` + `WS_EX_TOPMOST` + `WS_EX_TOOLWINDOW` + `SW_SHOWNOACTIVATE`.
   - Windows UI Automation queries against Chromium/Electron MUST run on a dedicated helper thread with strict provider/node/depth/deadline budgets and password-field exclusions so a hung browser never stalls the speech service.
   - Using a distinct executable name (`ajphone.exe` / `ajphone.com`) avoids game-detection false positives like Discord's `hex.exe` collision (`docs/windows.md` lines 91-101).
3. **Why PHŌNĒ should NOT fork Hex or depend on Hex crates directly:** Hex pulls in `transcribe-cpp` (ggml + Vulkan C++ build), 6 vendored Rune crate patches, QuickJS, and STT/meeting/screen-capture subsystems that PHŌNĒ does not need. Pattern reuse and selective MIT code adaptation (if/when Rust crates are built) is dramatically cleaner and lower-risk than taking a dependency on Hex.
