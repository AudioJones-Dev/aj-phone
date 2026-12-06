# UI Framework Comparison

**Date:** `2026-12-01`  
**References Audited:** `anomalyco/hex` (`024ccec21cdce9826c65718f65b52715f0aaa4fd`), `anomalyco/rune` (`d4cf8549d68d77c4284bbb34b0301ebc350f2984`)  
**Target Environment:** Windows 11 x64 (Intel Core Ultra 7 265KF, 32 GB RAM, RTX 5070, WebView2 `158.0.4370.45`, Node `v26.13.0`, Python `3.13.15`, `uv 0.13.7`, VS 2022 Build Tools; `rustc` NOT currently installed).

## Options Evaluated (Addendum 001)

- **Option A:** Tauri 2 + React + TypeScript + Rust (monolithic desktop app owning speech core).
- **Option B:** Rune + Rust-native UI.
- **Option C:** GPUI + Rust-native UI.
- **Option D (Selected):** Core Local Speech Infrastructure Service (`127.0.0.1:7865`) with Interchangeable UI Shells — starting with React + TypeScript + Tailwind + Tauri 2 shell (`apps/desktop`), Rune-ready for Phase 9+.

## Criteria Matrix

| Criterion | Option A (Monolithic Tauri 2) | Option B (Rune + Rust) | Option C (GPUI + Rust) | Option D (Shared Service + Replaceable Tauri 2 / React Shell) |
|---|---|---|---|---|
| **Windows 11 compatibility** | High (WebView2 preinstalled: `158.0.4370.45`) | High in Hex (`3.5.2`), requires Rust `1.99.1` + MSVC | Medium (Windows lags macOS historically) | **High** (WebView2 preinstalled; web shell also runs standalone today) |
| **Native non-activating overlay** | Requires Win32 `WS_EX_NOACTIVATE` hook in Tauri Rust | First-class (`OverlaySpec`) | Supported with custom Win32 work | **High** (Win32 `WS_EX_NOACTIVATE` in Tauri shell; Rune-replaceable later) |
| **Global shortcuts & system tray** | Built-in Tauri 2 plugins (`global-shortcut`, `tray-icon`) | Built-in (`tray.rs`, `shortcuts/`) | Requires external Win32 crates | **High** (Tauri 2 plugins + thin native bridge) |
| **Accessibility** | Native DOM/ARIA via WebView2 UIA | AccessKit (`a11y/windows.rs`) | Partial / maturing on Windows | **High** (standard semantic HTML/ARIA + UIA) |
| **Startup latency** | Fast (~200–400 ms WebView2 warm) | Very fast native GPU (~100–250 ms warm shaders) | Fast native GPU | **Fast** (daemon stays warm; UI window opens on demand & closes cleanly) |
| **Idle CPU / Memory** | Low (~40–90 MB WebView2 when open; ~15 MB hidden if window destroyed) | Very low (~20–40 MB; GPU released when closed) | Low (~30–60 MB) | **Optimal for utility** (UI window can close completely while lightweight daemon idles) |
| **GPU consumption** | Minimal (zero when window closed) | Moderate when open, zero when closed (`release_gpu_when_closed`) | Moderate when open | **Zero when window closed** |
| **Development & packaging complexity** | Low (standard React/TS + Tauri WiX/NSIS) | High (8 `[patch.crates-io]` vendor overrides, pre-release churn, Rust `1.99.1`) | High (custom UI paradigm, large workspace) | **Lowest** (decoupled UI & speech core; standard tooling) |
| **Dependency maturity** | Production-stable (Tauri 2, React 19, Vite) | Pre-release (`dev` rev pin only) | Pre-1.0 (Zed-focused) | **Production-stable** |
| **Browser extension / CLI / MCP sharing** | Awkward if speech core is locked inside Tauri window lifecycle | Same if locked in UI binary | Same | **First-class** (all clients consume identical `127.0.0.1:7865` API & WS) |
| **Agent-driven testing** | Strong (Playwright + Vitest + DOM inspection) | Strong (`--snap`, `--tree`, `--script`) | Weak (custom tooling required) | **Strongest** (headless DOM/Playwright + semantic `data-phone-*` + replayable core) |
| **Time to functional MVP** | Short (blocked only by `rustc` install for Tauri host) | Long / uncertain | Long / uncertain | **Shortest** (working speech core + CLI + React UI verifiable immediately today!) |
| **Long-term Rune migration path** | Hard if business logic lives in Tauri commands | N/A | Hard | **Seamless** (swap `apps/desktop` shell without touching speech core, CLI, MCP, SDK, or extension) |

## Conclusion

**Option D** strictly dominates Options A, B, and C for PHŌNĒ:
1. It satisfies the **Primary Product Principle** ("Infrastructure first. Application second.") and Addendum 001's **Architectural Invariant** (UI shell is replaceable without rewriting speech synthesis, event normalization, filtering, adapters, scheduling, playback, API, CLI, MCP, SDKs, or browser extension).
2. It unblocks immediate verified execution on this workstation today (Python `3.13.15` + `uv` + Node `v26.13.0` + `pnpm 12.25.1` are ready, whereas `rustc` is absent).
3. It leaves a zero-friction path to add Tauri 2 native compilation once `rustc` is installed AND to build a native Rune UI shell in Phase 9+ once Rune reaches a stable release.
