# Rune Reuse Matrix

**Reference Repository:** `https://github.com/anomalyco/rune`  
**Verified Commit SHA:** `d4cf8549d68d77c4284bbb34b0301ebc350f2984` (`2026-12-01`)

| Rune Concept / Subsystem | Reuse Decision | How PHŌNĒ Applies It |
|---|---|---|
| **Direct UI Framework Dependency (`rune` + `rune-kit`)** | **Deferred (Phase 9+ Option)** | Do not adopt in Phases 0–3 due to pre-release status, 8 mandatory `[patch.crates-io]` vendor overrides, and absent Rust `1.99.1` toolchain on target bootstrap environment. Preserve UI-agnostic core boundary (`ADR-002`) so a Rune shell can be added cleanly later. |
| **Pure State Machines with Fencing Tokens (`rune-core/src/machine.rs`)** | **Methodology Reuse (Adopted Now)** | PHŌNĒ implements its playback lifecycle (`Idle`, `Synthesizing`, `Speaking`, `Paused`, `PausedByHex`, `Muted`, `Error`) as an explicit pure state machine (`state + event -> next_state + effects`) with monotonic `attempt_id` fencing tokens so stale synthesis completions from cancelled utterances are discarded deterministically. |
| **Deterministic Replay (`tooling.rs`)** | **Methodology Reuse (Adopted Now)** | PHŌNĒ speech queue and playback state machine accept serializable event traces that can be replayed deterministically in unit tests without audio hardware. |
| **Headless UI Inspection & Visual Testing (`--snap`, `--tree`)** | **Methodology Reuse (Adopted Now)** | PHŌNĒ desktop UI embeds machine-readable semantic attributes (`data-phone-role`, `data-phone-state`, `data-phone-screen`) and exposes a structured `/v1/status` + `/v1/diagnostics` JSON tree inspectable by agents and Playwright tests. |
| **Windows Non-Activating Overlay Pattern (`overlay.rs:21-24`)** | **Win32 Pattern Reuse (Phase 3)** | Adopt the verified Win32 window style combination (`WS_EX_NOACTIVATE | WS_EX_TOPMOST | WS_EX_TOOLWINDOW`, `SW_SHOWNOACTIVATE`) inside Tauri's Windows overlay window setup. |
| **Semantic Design Tokens (`themes/opencode`)** | **Pattern Reuse (Adopted Now)** | Author PHŌNĒ's independent token registry (`packages/design-tokens`) as data-driven semantic tokens supporting Dark, Light, and System themes with contrast validation. |
| **Unified Verification Gate (`rune-cli` / `scripts/check`)** | **Methodology Reuse (Adopted Now)** | Implement `ajphone check` to orchestrate schema contract validation, formatting, linting, type checking, unit tests, integration tests, and security tests in one command. |
| **Bundled Cursor Assets / KaTeX Fonts / Shaders** | **Do Not Reuse** | Not needed for PHŌNĒ's webview/HTML UI shell; avoids BSD/OFL asset notice overhead. |
