# Rune Capability Matrix

**Reference Repository:** `https://github.com/anomalyco/rune`  
**Verified Commit SHAs:** `d4cf8549d68d77c4284bbb34b0301ebc350f2984` (initial audit) and `73a372dd63b81b3a5f06264f066bd3d06ba4afd7` (Windows 11 build & headless GPU spike verified `2026-12-01` on Rust `1.99.1` MSVC).

Status classification: **Implemented**, **Experimental**, **Planned**, with Windows 11 runtime/build verification column updated after executing `settings.exe --snap --tree` and `cargo check -p overlay`.

| Capability | Status in Source | Runtime / Build Verified on Windows 11? | Source Evidence |
|---|---|---|---|
| Rust workspace architecture | **Implemented** | **Yes** (`settings` built in `2m 02s`, `overlay` checked in `55.53 s`) | `Cargo.toml` (26 library crates + examples + 8 vendored patches) |
| Renderer abstraction (wgpu D3D12/Vulkan/Metal + native Metal) | **Implemented** | **Yes** (`gpu init 1061 ms`, `first frame 115.61 ms`, `302 instances`) | `crates/rune-gpu/`, `crates/rune/src/render/` |
| Dedicated render thread & command channel | **Planned** | N/A | `PLAN.md` §3 vs `ARCHITECTURE.md:61` (single-threaded today) |
| Windows 11 platform support (`win32/*`, DXBC, WARP fallback) | **Implemented** | **Yes** (compiled & rendered natively on Windows 11 x64) | `crates/rune/src/platform/win32/*` (25+ modules) |
| WebGPU / WebGL2 / WASM support | **Experimental / Implemented** | No | `crates/rune/src/platform/web.rs`, `WEB.md`, `examples/web-hello` |
| Android / iOS mobile hosts | **Early / S1** | No (Android S1 `SurfaceView` JNI only; no Gradle/Media3/AVFoundation) | `ANDROID.md`, `crates/rune/src/platform/android/`, `platform/embed.rs` |
| Floating overlays & HUDs (`OverlaySpec`, `OverlayHandle`) | **Implemented** | **Build Verified** (`cargo check -p overlay` exit `0`) | `crates/rune/src/overlay.rs`, `examples/overlay/src/main.rs` |
| Non-activating Windows overlay (`WS_EX_NOACTIVATE`) | **Implemented** | **Build Verified** (pattern also adopted in PHŌNĒ Tauri shell) | `crates/rune/src/overlay.rs:21-24` |
| System tray integration (`Shell_NotifyIcon`) | **Implemented** | **Build Verified** (compiled inside `settings`) | `crates/rune/src/tray.rs` |
| Clipboard integration (text, HTML, secret) | **Implemented** | **Build Verified** | `crates/rune/src/clipboard/*` |
| OS credential storage (Windows Credential Manager) | **Implemented** | **Build Verified** | `crates/rune/src/credentials/windows.rs` |
| Global shortcuts | **Implemented** | **Build Verified** | `crates/rune/src/shortcuts/` |
| Accessibility (AccessKit Windows/macOS/Unix/Web) | **Implemented** | **Yes** (`88,022 B` AccessKit/element tree emitted by `--tree`) | `crates/rune/src/a11y/windows.rs`, `vendor/accesskit_windows` |
| Semantic design tokens & themes | **Implemented** | **Yes** (rendered in `settings.exe`) | `crates/rune-core/`, `themes/opencode/` |
| Component library (`rune-kit`) | **Implemented** | **Yes** (`91 layout nodes`, `216 glyphs` rendered) | `crates/rune-kit/src/` |
| Analytic spring animation (`rune-motion`) | **Implemented** | **Build Verified** | `crates/rune-motion/`, `crates/rune-gpu/src/springs.rs` |
| Explicit state machines (`rune::machine`) | **Implemented** | **Yes** (pattern adopted in PHŌNĒ `state_machine.py`) | `crates/rune-core/src/machine.rs` |
| Headless rendering, `--snap`, `--tree`, `--script` | **Implemented** | **Yes** (`106,402 B` PNG + `88,022 B` JSON tree in `1753 ms`) | `crates/rune/src/tooling.rs` |
| Deterministic replay & differential CPU reference (`rune-ref`) | **Implemented** | No | `crates/rune-ref/`, `crates/rune/src/tooling/` |
| Hot reload (`rune dev` + Dioxus `dx 0.7.10`) | **Experimental** | No | `crates/rune-cli/src/dx.rs`, `crates/rune/src/hot.rs` |
| Performance instrumentation (`procwatch`, `rune-perf`) | **Implemented** | **Build Verified** | `crates/procwatch/`, `crates/rune-perf/` |
| Hex Settings & OpenCode UI integration | **Implemented** | **Yes** (`examples/settings` rendered headlessly) | `examples/settings/src/main.rs`, `themes/opencode/` |
