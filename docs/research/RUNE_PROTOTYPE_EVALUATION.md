# WP-006 — Isolated Rune Desktop Feasibility Prototype Evaluation

**Date:** `2026-12-01`  
**Prototype Path:** `prototypes/rune-desktop/`  
**Pinned Upstream Commit:** `https://github.com/anomalyco/rune.git` @ `73a372dd63b81b3a5f06264f066bd3d06ba4afd7` (`dev` branch)  
**Rust Toolchain Required:** `1.99.1` (`prototypes/rune-desktop/rust-toolchain.toml`)  
**Decision:** **Keep Tauri 2 (`apps/desktop`) as the production Windows desktop shell for `v0.1.0`. Retain `prototypes/rune-desktop` as a verified, isolated feasibility prototype demonstrating ADR-001 UI shell replaceability.**

---

## 1. Objective & Scope

Validate whether [Rune](https://github.com/anomalyco/rune) can serve as a native GPU-rendered Windows 11 desktop client for PHŌNĒ while:
1. Preserving the working Tauri 2 + React shell (`apps/desktop`) completely untouched.
2. Consuming the existing authenticated loopback speech gateway (`http://127.0.0.1:7865`) with zero speech queue, policy, or synthesis logic inside the UI (`ADR-001` / `ADR-002`).
3. Adopting AJ Digital Design System (`AJDS 0.1.0` — Editorial Intelligence Systems) colors.
4. Measuring real Windows 11 build behavior, GPU frame performance, AccessKit accessibility tree output, binary footprint, and native OS integration gaps.

---

## 2. Implemented Prototype Surface (`prototypes/rune-desktop/`)

- **Engine Status Panel:** displays engine (`kokoro-onnx`), active model (`kokoro-v1.0-int8`), state badge (`idle`, `speaking`, `paused`, `hex_recording`, `approval_required`, `muted`), and loopback gateway connectivity pill (`127.0.0.1:7865`).
- **Voice Profile Selector:** selectable AJDS radio chips (`default`, `coder`, `alerts`, `reviewer`) wired to `POST /v1/playback/settings`.
- **Playback Controls:** `Speak Test` (`#E8FF5A`), `Pause/Resume`, `Skip`, `Stop` (`#FF4545`), `Mute`, and `Sync` wired to `POST /v1/speak` and `POST /v1/playback/*`.
- **Speech Queue View:** displays privacy-preserving queue metadata (source ID, priority indicator, character count, state) with zero transcript persistence.
- **Floating Playback HUD Strip:** integrated status capsule including the `approval_required` warning state (explicitly verified by automated AccessKit test to expose **zero** "Approve" execution control).
- **Deterministic Headless Inspection:** supports `--scene speaking`, `--scene approval`, `--scene hex-paused`, `--snap <png>`, and `--tree <json>`.

---

## 3. Measured Windows 11 Benchmarks & Observations

Measured on Windows 11 x64 (`10.0.26300`), Intel Core Ultra 7 265KF, NVIDIA RTX 5070 (12 GB VRAM):

| Dimension | Tauri 2 Production Shell (`apps/desktop`) | Rune Prototype (`prototypes/rune-desktop`) |
|---|---|---|
| **Pinned / Stable Release** | Stable `tauri 2.x` on crates.io | Pre-release `dev` commit `73a372d` (`v0.0.1` workspace) |
| **Rust Toolchain** | Works on latest stable (`1.100.1`) | Requires pinned Rust `1.99.1` |
| **Workspace Patch Burden** | `0` `[patch.crates-io]` entries | **9** mandatory `[patch.crates-io]` overrides (`wgpu-hal`, `naga`, `winit`, `sctk-adwaita`, `parley_engine`, `accesskit_windows`, `accesskit_atspi_common`, `accesskit_unix`, `accesskit_macos`) |
| **Cold Compile + Test Time** | ~42s (`aj-phone-desktop`) | `200.1 s` (463 crates including `wgpu` + `naga` + `parley`) |
| **Incremental Re-test / Link** | ~13.5 s | `35.9 s` (MSVC link of debug binary) |
| **Debug Binary Size** | `16.92 MB` | `60.54 MB` (unoptimized debuginfo; WebView2 not needed) |
| **Runtime Memory / Rendering** | `51.4 MB` main Rust process + WebView2 renderer | Direct `wgpu` DX12/Vulkan native GPU rendering (`73` layout nodes, `551` glyphs) |
| **GPU Init & First Frame** | WebView2 init (~400–800 ms) | Cold shader cache `2443.3 ms` / warm GPU init **`270.3 ms`**; first frame **`83.07 ms`**; **`0`** frames over 16.67 ms budget after first |
| **Headless Visual & A11y Verification** | Requires external CDP / Playwright browser | Built-in `--snap <png>` & `--tree <json>` (AccessKit JSON verified) |
| **Color Space Subtlety Observed** | CSS uses sRGB hex (`#080808`) natively | Rune `Color { r, g, b, a }` expects **linear RGB**; raw sRGB floats render washed-out grey unless converted to linear RGB |
| **Blocking IO Detection** | None built-in | Built-in debug warning caught synchronous `ureq` loopback probe blocking `init` (`603 ms` wall, `3 ms` CPU) |
| **System Tray Support** | Native via `tauri::tray::TrayIconBuilder` (implemented) | Not built into Rune core (would require external `tray-icon` crate wiring) |
| **Global Shortcuts (`Ctrl+Alt+*`)** | Native via `tauri-plugin-global-shortcut` (implemented) | Not built into Rune core (would require external `global-hotkey` crate wiring) |
| **Non-Focus-Stealing Floating HUD** | Verified Win32 `WS_EX_NOACTIVATE | WS_EX_TOPMOST | WS_EX_TOOLWINDOW` | `WindowOptions::overlay(display)` exists, but click-through/no-activate desktop HUD ergonomics on Windows need bespoke Win32 testing |
| **Selected-Text Capture** | Implemented (`SendInput Ctrl+C` + generation-safe clipboard restore) | Not implemented in prototype (would require custom Win32 FFI; prototype uses `#![forbid(unsafe_code)]`) |
| **Packaging & Windows Installer** | Standard Tauri / Inno Setup per-user `.exe` | Standalone Rust `.exe` (no WebView2 dependency), but requires bundling DX12/Vulkan runtime expectations |

---

## 4. Automated Test & Visual Evidence

- `cargo test` inside `prototypes/rune-desktop/`: **`2 passed, 0 failed`** (`0.12s`):
  - `tests::voice_selection_and_stop_control_update_state_and_a11y_tree` — proves interactive pointer click on `alerts` voice chip updates state, `btn-stop` clears queue & transitions to `idle`, AccessKit exposes `"Stop all speech immediately"`, and zero `"approve"` control exists in the accessibility tree.
  - `tests::loopback_guard_rejects_remote_endpoints` — verifies non-loopback endpoints are refused.
- Headless snapshots rendered & visually inspected:
  - `phone-rune-speaking.png` (`--scene speaking`, AJDS linear-RGB dark theme)
  - `phone-rune-approval.png` (`--scene approval`, amber `#FFB340` HUD warning border, zero Approve button)
  - `phone-rune-tree.json` (`--tree`, full AccessKit JSON hierarchy with semantic `role`, `name`, `key`, and `bounds`)

---

## 5. Architectural Verdict

**Recommendation: Do NOT migrate the production desktop shell from Tauri 2 to Rune in `v0.1.0`.**

Rune is extraordinarily promising for AJ Digital's long-term native UI strategy — its built-in headless `--snap`, AccessKit `--tree`, zero-frame-drop `wgpu` rendering, and built-in main-thread IO warnings are best-in-class, and **PHŌNĒ's ADR-001 architecture proved that a completely different native Rust GPU shell can drive the exact same `127.0.0.1:7865` speech gateway in ~500 lines of `#![forbid(unsafe_code)]` Rust**.

However, replacing Tauri 2 today would introduce unacceptable operational risk:
1. Pre-release `dev` API churn requiring Rust `1.99.1` and 9 vendored `[patch.crates-io]` overrides.
2. Missing turnkey Windows OS utility primitives (system tray, global shortcuts, clipboard/selection capture) that Tauri 2 + `apps/desktop/src-tauri` already provide.
3. Blocking IO in `init` would need async background polling via `rune::Latest` + worker thread before daily desktop use.

**Next Gate for Rune Adoption:** Re-evaluate in Phase 9+ once Rune publishes versioned crates without workspace `[patch.crates-io]` overrides and exposes stable tray / global hotkey integration on Windows 11.
