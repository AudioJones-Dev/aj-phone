# Hex Reuse Matrix

**Reference Repository:** `https://github.com/anomalyco/hex`  
**Verified Commit SHA:** `024ccec21cdce9826c65718f65b52715f0aaa4fd` (`v3.5.2`, `2026-12-01`)

This matrix applies the Reuse Policy from Mandate Section 3.3: reuse MIT-licensed Hex components only when license & dependencies permit, engineering cost is materially reduced, no STT baggage is dragged in, and PHŌNĒ can maintain the result independently.

## Decision Classification

- **Direct Reuse:** Copy/vendor MIT source verbatim with notice preserved.
- **Selective Adaptation:** Port algorithms or Win32 patterns into PHŌNĒ-owned modules with attribution.
- **Architectural / UX Reference Only:** Adopt the design pattern or contract, implement independently.
- **Do Not Reuse:** Out of scope, coupled to STT/Rune, or unnecessary dependency weight.

| Hex Subsystem | Decision | Justification | STT / Heavy Coupling? | Attribution Required? |
|---|---|---|---|---|
| **Local API discovery lease & bearer auth (`src/local_api/discovery.rs`)** | **Architectural Reference** | Clean loopback security model (owner-only discovery file + per-run bearer token + strict header/body caps). PHŌNĒ implements its own FastAPI/OpenAPI + WebSocket gateway on `127.0.0.1:7865`. | None if reimplemented | Recommended in docs |
| **Control CLI conventions (`src/control/cli.rs`, `docs/cli.md`)** | **Architectural Reference** | Idempotent commands, `--json` output, stable exit codes (`0/1/2/4`), `doctor`/diagnostics ergonomics. | None | Recommended in docs |
| **Windows `%APPDATA%` vs `%LOCALAPPDATA%` path split (`src/app_paths.rs`)** | **Architectural Reference** | Prevents multi-hundred-MB Kokoro models and logs from bloating Windows Roaming profiles. | None | None (OS best practice) |
| **Windows UIA bounded helper-thread pattern (`src/accessibility/uia.rs`)** | **Selective Adaptation (Phase 6)** | Solved real-world Chromium/Electron hangs (2 s provider timeout, cached subtree requests, password-field exclusion, non-blocking drop). Valuable for Phase 6 ChatGPT Desktop / Electron capture. | None (uses `windows` crate COM/UIA) | Yes (preserve MIT notice if code ported) |
| **Windows clipboard preservation & foreground app lookup (`src/windows/paste.rs`, `src/windows/input.rs`)** | **Selective Adaptation (Phase 3)** | Generation-safe clipboard sequence tracking (`GetClipboardSequenceNumber`) and `QueryFullProcessImageNameW` solve real Windows edge cases. | Low (small Win32 helper logic) | Yes (preserve MIT notice if code ported) |
| **Windows low-level keyboard hook (`src/windows/input.rs`)** | **Architectural Reference (Phase 3)** | PHŌNĒ uses standard modifier chords (`Ctrl+Alt+R/P/S/N/M`), which can use Win32 `RegisterHotKey` (simpler, no global keystroke interception) rather than `WH_KEYBOARD_LL` (needed by Hex only for bare-Alt hold detection). | High complexity unnecessary for PHŌNĒ chords | None |
| **Windows Inno Setup per-user layout + `.com` console shim (`packaging/windows/hex.iss`)** | **Selective Adaptation (Phase 8)** | Zero-admin install, PATH-friendly console shim, clean versioned updates. | None | Yes (if `.iss` structure adapted) |
| **Design system spatial scale & copy discipline (`docs/design-system.md`)** | **UX Reference Only** | 4 pt base scale, sentence-case copy, one primary accent per screen, instant hover, tabular numerals for timers. PHŌNĒ uses its own palette (`#101113` / `#8B9DFF`) and visual identity. | None | None (no copied assets/branding) |
| **Rune HUD (`src/rune_hud.rs`, `rune_hud.wgsl`)** | **Do Not Reuse Directly** | Coupled to `rune`, `wgpu`, and 6 vendored `[patch.crates-io]` crates; visual identity is Hex's Dot scope. PHŌNĒ adopts only the non-activating Win32 window flags (`WS_EX_NOACTIVATE`) and compact pill ergonomics. | High (Rune + wgpu) | None |
| **Rune Settings UI (`src/rune_ui/*`)** | **Do Not Reuse Directly** | Tightly coupled to Rune and Hex's dictation/meeting/Annotate state. | High (Rune + Hex domain) | None |
| **STT Engine (`src/parakeet/`, `src/transcription/`, `transcribe-cpp`)** | **Do Not Reuse** | Speech-to-text, ggml/Vulkan C++ build; explicitly out of scope for PHŌNĒ. | Maximum | N/A |
| **Branding, icons, audio tones (`app/`, `assets/`, `resources/audio/`)** | **Do Not Reuse** | Prohibited by Mandate Section 3.3 (no copied branding, trademarks, or proprietary assets). | N/A | N/A |

## Summary of Bootstrap Wave Reuse

In the initial bootstrap wave (Phases 0–2), **zero Hex source files are copied directly** into PHŌNĒ. Instead, PHŌNĒ adopts Hex's verified architectural patterns (loopback authenticated API, `%LOCALAPPDATA%` model storage, `--json` CLI discipline, spatial/copy UX principles, and official Hex `POST /control` status coordination) while keeping PHŌNĒ 100% independently maintainable with zero STT or Rune-patch baggage.
