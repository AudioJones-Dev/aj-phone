# Rune Capability Matrix

**Reference Repository:** `https://github.com/anomalyco/rune`  
**Verified Commit SHA:** `d4cf8549d68d77c4284bbb34b0301ebc350f2984` (`2026-12-01`)

Status classification: **Implemented**, **Experimental**, **Planned**, or **Unverified (runtime build not executed on this machine due to absent Rust `1.99.1` toolchain)**.

| Capability | Status in Source | Runtime Verified on This Machine? | Source Evidence (`d4cf8549d68d...`) |
|---|---|---|---|
| Rust workspace architecture | **Implemented** | No (`rustc` absent) | `Cargo.toml` (26 library crates + examples + 8 vendored patches) |
| Renderer abstraction (wgpu D3D12/Vulkan/Metal + native Metal) | **Implemented** | No | `crates/rune-gpu/`, `crates/rune/src/render/` |
| Dedicated render thread & command channel | **Planned** | N/A | `PLAN.md` §3 vs `ARCHITECTURE.md:61` (single-threaded today) |
| Windows 11 platform support (`win32/*`, DXBC, WARP fallback) | **Implemented** | No | `crates/rune/src/platform/win32/*` (25+ modules) |
| WebGPU / WebGL2 / WASM support | **Experimental / Implemented** | No | `crates/rune/src/platform/web.rs`, `WEB.md`, `examples/web-hello` |
| Floating overlays & HUDs (`OverlaySpec`, `OverlayHandle`) | **Implemented** | No | `crates/rune/src/overlay.rs`, `examples/overlay/src/main.rs` |
| Non-activating Windows overlay (`WS_EX_NOACTIVATE`) | **Implemented** | No | `crates/rune/src/overlay.rs:21-24` |
| System tray integration (`Shell_NotifyIcon`) | **Implemented** | No | `crates/rune/src/tray.rs` |
| Clipboard integration (text, HTML, secret) | **Implemented** | No | `crates/rune/src/clipboard/*` |
| OS credential storage (Windows Credential Manager) | **Implemented** | No | `crates/rune/src/credentials/windows.rs` |
| Global shortcuts | **Implemented** | No | `crates/rune/src/shortcuts/` (referenced in `ARCHITECTURE.md:115`) |
| Accessibility (AccessKit Windows/macOS/Unix/Web) | **Implemented** | No | `crates/rune/src/a11y/windows.rs`, `vendor/accesskit_windows` |
| Semantic design tokens & themes | **Implemented** | No | `crates/rune-core/`, `themes/opencode/` |
| Component library (`rune-kit`) | **Implemented** | No | `crates/rune-kit/src/` (buttons, switch, select, combobox, markdown, etc.) |
| Analytic spring animation (`rune-motion`) | **Implemented** | No | `crates/rune-motion/`, `crates/rune-gpu/src/springs.rs` |
| Explicit state machines (`rune::machine`) | **Implemented** | No | `crates/rune-core/src/machine.rs` |
| Headless rendering, `--snap`, `--tree`, `--script` | **Implemented** | No | `crates/rune/src/tooling.rs`, commit `d4cf8549d68d` |
| Deterministic replay & differential CPU reference (`rune-ref`) | **Implemented** | No | `crates/rune-ref/`, `crates/rune/src/tooling/` |
| Hot reload (`rune dev` + Dioxus `dx 0.7.10`) | **Experimental** | No | `crates/rune-cli/src/dx.rs`, `crates/rune/src/hot.rs` |
| Performance instrumentation (`procwatch`, `rune-perf`) | **Implemented** | No | `crates/procwatch/`, `crates/rune-perf/` |
| Hex Settings & OpenCode UI integration | **Implemented** | No | `examples/settings/src/main.rs`, `themes/opencode/`, verified in `hex/src/rune_ui/` |
