# PHŌNĒ — UI & UX Specification (`UX.md`)

**Version:** `0.1.0`  
**Date:** `2026-12-01`  
**UX Ergonomic Reference:** `docs/research/HEX_UX_ANALYSIS.md` (independent PHŌNĒ visual identity)

---

## 1. Design Philosophy

PHŌNĒ is an operating-system audio utility — **minimal, technical, quiet, responsive, compact, accessible, and dark-mode native**. No marketing gradients, oversized hero banners, or decorative filler cards.

## 2. Semantic Design Tokens (`packages/design-tokens`)

| Semantic Token | Dark Value | Light Value | Role |
|---|---|---|---|
| `--phone-bg` | `#101113` | `#F6F7F9` | Window & sidebar canvas |
| `--phone-surface` | `#181A1E` | `#FFFFFF` | Raised content panel & cards |
| `--phone-surface-elevated` | `#22252A` | `#EEF0F4` | Active controls, inputs, badges |
| `--phone-border` | `#30343B` | `#D8DCE3` | Hairline structural borders |
| `--phone-text-primary` | `#F4F5F7` | `#111318` | Primary labels & headings (AA/AAA verified) |
| `--phone-text-secondary` | `#A1A6B0` | `#525866` | Descriptions, metadata, timestamps |
| `--phone-accent` | `#8B9DFF` | `#4A60E0` | Single primary action per screen |
| `--phone-success` | `#36B37E` | `#1F8A5B` | Engine ready, model verified, live |
| `--phone-warning` | `#D9A441` | `#B27A16` | Approval required, degraded adapter |
| `--phone-error` | `#E06464` | `#C93B3B` | Errors, stop / destructive confirmation |

- **Spacing:** 4 px base grid (`4, 8, 12, 16, 24, 32`).
- **Radii:** Card `10px`, Control `7px`, Floating Overlay Capsule `14px` (concentric inner chips `10px` / buttons `6px`).
- **Typography:** `Geist` / System UI sans-serif; `JetBrains Mono` / system monospace strictly for IDs, endpoints, commands, and hashes; `tabular-nums` on all timers and latency readouts.
- **Motion:** Instant hover response (`0ms`), reduced-motion media query (`prefers-reduced-motion: reduce`) disables waveform animation cleanly.

## 3. Control Center Navigation (`960 × 680` Default)

Grouped sidebar matching Mandate Section 12.4:
- **GENERAL:** `Overview`, `Applications`, `Voices`, `Models`, `Speech Queue`
- **PREFERENCES:** `Audio`, `Shortcuts`, `Reading Rules`, `Hex Integration`
- **DEVELOPER:** `API & SDK`, `MCP`, `Diagnostics`
- **SYSTEM:** `Privacy`, `Settings`, `About`

## 4. Floating Speech Overlay

Always-dark compact capsule (`PHŌNĒ · <SOURCE> · <State> · <mm:ss> [Pause] [Skip] [Stop]`):
- Supports all 12 specified states: `hidden`, `idle`, `capturing`, `processing`, `speaking`, `paused`, `queued`, `muted`, `error`, `approval_required`, `model_loading`, `hex_recording`.
- Approval-required uses `--phone-warning` highlight and never exposes an "Approve" button.
- Native Windows host applies `WS_EX_NOACTIVATE | WS_EX_TOPMOST | WS_EX_TOOLWINDOW` + `SW_SHOWNOACTIVATE` (Phase 3 Tauri shell) so it never steals focus from IDEs or browsers.

## 5. Agent-Native Inspection Contract

Every screen and critical status control emits semantic DOM attributes (`data-phone-screen`, `data-phone-state`, `data-phone-role`, `data-phone-ready`) so engineering agents and Playwright tests can inspect live UI state deterministically without brittle CSS selectors.
