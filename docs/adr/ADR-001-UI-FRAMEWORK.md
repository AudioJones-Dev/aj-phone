# ADR-001: Desktop UI Framework & Interchangeable Shell Strategy

- **Status:** Accepted
- **Date:** 2026-12-01
- **Decision Makers:** Architecture Review (Phase 0)
- **Related Documents:** `docs/research/UI_FRAMEWORK_COMPARISON.md`, `docs/research/RUNE_REFERENCE_ANALYSIS.md`, `docs/research/UI_FEASIBILITY_SPIKES.md`, `docs/adr/ADR-002-SPEECH-CORE-BOUNDARY.md`

## Context

PHŌNĒ requires a lightweight, native-feeling Windows 11 desktop control center (`960 × 680`), a non-activating floating speech overlay, system tray controls, and accessible cross-platform UI foundations while maintaining strict separation from the speech infrastructure layer.

Phase 0 audited both `anomalyco/hex` (`024ccec21cd...`, which uses Rune in production) and `anomalyco/rune` (`d4cf8549d68d...`), alongside Tauri 2 + React + TypeScript and GPUI.

## Decision

Adopt **Option D: Interchangeable UI Shell over the Shared Local Speech Gateway**, starting with **React + TypeScript + Vite + Tailwind/Semantic CSS Tokens (`apps/desktop`)** wrapped by **Tauri 2** for the Windows 11 native shell (system tray, global shortcuts, `WS_EX_NOACTIVATE` floating overlay).

Simultaneously adopt Rune's **agent-native engineering principles** immediately:
- Explicit pure state machines with monotonic fencing tokens.
- Deterministic event replay for queue & playback testing.
- Semantic design tokens (`packages/design-tokens`) supporting Dark, Light, and System themes.
- Machine-readable UI inspection attributes (`data-phone-*`) and unified `ajphone check` verification.

## Rationale

1. **Immediate verifiable delivery:** Windows 11 WebView2 (`158.0.4370.45`), Node `v26.13.0`, and `pnpm 12.25.1` are present today, whereas `rustc`/`cargo` (required for both Tauri native builds and Rune's Rust `1.99.1` toolchain) is not installed on the current host. Because `apps/desktop` talks strictly to `127.0.0.1:7865` over HTTP/WebSocket, the full desktop UI and overlay preview can be built, tested, and verified immediately, and wrapped in Tauri 2 with zero UI rewrite once Rust is installed.
2. **Avoids pre-release dependency risk:** Rune (`d4cf8549d68d`) is explicitly pre-release, requires pinning a `dev` git rev, and mandates 8 `[patch.crates-io]` vendor overrides (`wgpu-hal`, `naga`, `winit`, `sctk-adwaita`, `parley_engine`, `accesskit_*`) in the root workspace `Cargo.toml`.
3. **Preserves future Rune adoption:** Because zero speech logic, queue state, policy, or engine code lives inside React or Tauri commands (`ADR-002`), PHŌNĒ can ship a native Rune UI shell in Phase 9+ without rewriting any speech infrastructure, CLI, MCP, SDK, or browser extension.

## Consequences

- **Positive:** Fast MVP velocity, full Playwright/Vitest agent-driven testing, rich ARIA accessibility, zero framework lock-in.
- **Negative / Trade-offs:** Native Windows Tauri packaging (tray, native global shortcuts, Win32 `WS_EX_NOACTIVATE` overlay window) requires installing the Rust MSVC toolchain before Phase 3/Phase 8 release compilation.
- **Mitigation:** Keep Tauri 2 host configuration cleanly separated in `apps/desktop/src-tauri` (added in Phase 3) and provide immediate Python/Win32 helper verification where appropriate.
