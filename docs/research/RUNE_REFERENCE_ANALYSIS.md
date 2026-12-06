# Rune Reference Analysis

**Reference Repository:** `https://github.com/anomalyco/rune`  
**Verified Commit SHA:** `d4cf8549d68d77c4284bbb34b0301ebc350f2984`  
**Commit Date:** `2026-12-01 11:40:10 -0600`  
**Required Rust Toolchain:** `1.99.1` (`rust-toolchain.toml`, Edition 2024, `clippy`, `rustfmt`, `wasm32-unknown-unknown`)  
**License:** MIT License (`Copyright (c) 2026 Anomaly`; see `LICENSE` and `THIRD_PARTY_NOTICES.md`)  
**Audit Date:** `2026-12-01`  
**Isolation Location:** Cloned outside the PHŌNĒ repository into an isolated scratch workspace (`refs/rune`).

---

## 1. Executive Summary (Verified Facts)

A source-level inspection of `anomalyco/rune` (`d4cf8549d68d77c4284bbb34b0301ebc350f2984`) confirms that Rune is a substantially built, actively developed Rust GPU-rendered UI framework already powering Hex `3.5.2` on Windows, macOS, and Linux — **not** merely an early paper design. However, it remains explicitly **pre-release**, carries heavy workspace patching requirements, and still has unfinished architectural targets documented in `ARCHITECTURE.md` vs `PLAN.md`.

---

## 2. Verified Workspace Architecture (`Cargo.toml`, `ARCHITECTURE.md`)

Rune is structured as a multi-crate Cargo workspace (`resolver = "3"`):

- **Zero-Rune-dependency base crates:** `rune-motion` (analytic springs/tweens/presence), `rune-staging` (GPU upload staging), `rune-taffy` (compact Flexbox/Grid/Block layout store), `procwatch` (memory/CPU/thread vitals), `rune-highlights` (80-language syntax highlighting), `rune-i18n`, `rune-notify`, `rune-register`.
- **Core stack:** `rune-core` -> `rune-gpu` (wgpu + native Apple Metal) -> `rune-image` -> `rune-text` (Parley + DirectWrite/CoreGraphics/Windfoil outlines) -> `rune-edit` -> `rune-spell` -> `rune-media` -> `rune` (retained element tree, commit/paint pipeline, native hosts, `overlay`, `tray`, `a11y`, `tooling`).
- **Component & tooling layer:** `rune-kit` (buttons, switches, selects, popovers, combobox, markdown, mermaid, math), `themes/opencode` (`rune-theme-opencode`), `rune-cli` (`rune new/dev/doctor`), `rune-ref` (CPU reference renderer for differential visual testing), `rune-perf`, `rune-fx`, `rune-light`.
- **Vendored patched crates (`vendor/`):** **8 crates** must be patched via `[patch.crates-io]` in any downstream app's workspace root `Cargo.toml` because Cargo does not inherit `[patch]` tables from dependencies (`README.md:45-60`):
  - `wgpu-hal`, `naga`, `winit`, `sctk-adwaita`, `parley_engine`, `accesskit_windows`, `accesskit_macos`, `accesskit_atspi_common`.

---

## 3. Verified Implementation vs Planned Targets (`ARCHITECTURE.md` vs `PLAN.md`)

| Subsystem | Verified Status (`d4cf8549d68d...`) | Evidence |
|---|---|---|
| **Single-thread commit/layout/paint frame loop** | **Implemented** | `ARCHITECTURE.md:61` — Input, `poll`, view, Taffy layout, motion sampling, paint, and present run synchronously on the caller/UI thread today. |
| **Dedicated render thread + serializable command channel** | **Planned / Not Implemented** | `PLAN.md` §3 vs `ARCHITECTURE.md:61` ("Unlike the two-thread target in PLAN.md §3, Rune has no separate render thread today"). |
| **Windows 11 D3D12 / WARP rendering** | **Implemented** | `crates/rune-gpu`, `vendor/wgpu-hal` (DXGI adapter picking, `Present1` dirty rects, `LOAD_LIBRARY_SEARCH_SYSTEM32`, WARP drain markers, precompiled DXBC shaders). |
| **Windows platform shell (`platform/win32/*`)** | **Implemented** | 25+ modules covering dark mode, DWM backdrop, DirectComposition handover, layered windows, DPI drag, drop target, taskbar, jump list, session lock, pointer/touch. |
| **Non-activating floating overlays (`overlay.rs`)** | **Implemented** | Windows topmost tool window with `WS_EX_NOACTIVATE` (+ `WS_EX_TRANSPARENT | WS_EX_LAYERED` when click-through), shown with `SW_SHOWNOACTIVATE`, `release_gpu_when_hidden`. |
| **System tray (`tray.rs`)** | **Implemented** | Windows `Shell_NotifyIcon` on a message-only window (`Action`, `Check`, `Separator`), macOS `NSStatusItem`, Linux `StatusNotifierItem`. |
| **OS Credential Store (`credentials/windows.rs`)** | **Implemented** | Platform credential helpers for Windows, Apple Keychain, Linux Secret Service. |
| **Clipboard (`clipboard/*`)** | **Implemented** | Native text/HTML/rich/secret clipboard modules across Windows, macOS, Linux, Web, Android. |
| **Accessibility (`a11y/windows.rs`)** | **Implemented** | AccessKit Windows adapter with unit tests (`a11y/windows_tests.rs`). |
| **Headless Agent Tooling (`tooling.rs`)** | **Implemented** | Same renderer offscreen on a fixed virtual clock: `--snap` PNG, `--tree` element/a11y dump, `--script` synthetic input, `--trace` motion lint, `--window` multi-window support (verified in commit `d4cf8549d68d`). |
| **Explicit State Machines (`rune-core/src/machine.rs`)** | **Implemented** | Pure `step(state, event) -> Effects<Effect>` pattern with `Attempt` fencing tokens to reject stale async/timer replies. |
| **Hot Reload (`hot.rs`, `rune-cli`)** | **Experimental / Guarded** | Requires Dioxus CLI `0.7.10` (`REQUIRED_DX_VERSION`) for live function-body hot patching. |
| **WebGPU / WASM (`platform/web.rs`)** | **Implemented / Evolving** | `wasm32-unknown-unknown` canvas host with WebGPU + optional WebGL2 fallback, DOM a11y mirror, hidden `<textarea>` IME bridge. |
| **Hex Settings & OpenCode examples** | **Implemented** | `examples/settings/src/main.rs`, `examples/overlay/src/main.rs`, `themes/opencode`, `demo/opencode/`. |

---

## 4. Licensing & Third-Party Obligations (`LICENSE`, `THIRD_PARTY_NOTICES.md`)

- **Rune Core:** MIT License (`Copyright (c) 2026 Anomaly`).
- **Optional `rune-kit/math` feature:** Bundles KaTeX TrueType fonts under **SIL OFL 1.1** (`FONT_NOTICE.txt`, `OFL.txt`) and RaTeX WASM (`MIT` + `wasmi` MIT/Apache-2.0).
- **Windows Cursor Bitmaps (`crates/rune/src/input/cursor/*.png`):** Derived from Chromium cursors under **BSD 3-Clause License** (`Copyright 2015 The Chromium Authors`).
- **Downstream maintenance obligation:** Any project depending on Rune must track upstream `dev` rev bumps and synchronize all 8 `[patch.crates-io]` vendor overrides (`scripts/check_rune_pins.py`).

---

## 5. Strategic Assessment for PHŌNĒ

Rune is an **extraordinary engineering-methodology reference** (explicit state machines with fencing tokens, headless deterministic UI inspection, semantic design tokens, `WS_EX_NOACTIVATE` overlay flags, and CPU reference differential testing). However, adopting Rune as PHŌNĒ's **initial Phase 0–3 UI dependency** would:
1. Block local development immediately on this machine (Rust `1.99.1` is not installed).
2. Couple PHŌNĒ to pre-release API churn and 8 vendored crate overrides (`wgpu-hal`, `naga`, `winit`, `accesskit_*`, etc.).
3. Slow down MVP delivery relative to React + TypeScript + Tailwind + Tauri 2.

Keeping PHŌNĒ's speech core strictly independent of the UI framework (`ADR-002`) allows PHŌNĒ to adopt Rune's **agent-native verification principles immediately** while preserving a clean future path to build a native Rune shell in Phase 9+.
