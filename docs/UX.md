# PHŌNĒ — UI & UX Specification (`UX.md`)

**Version:** `0.1.0`  
**Date:** `2026-12-01`  
**Design System:** AJ Digital Design System (`AJDS 0.1.0` — Editorial Intelligence Systems, sourced from `AudioJones-Dev/audiojones.com/docs/design/DESIGN.md` & `AudioJones-Dev/aj-digital-dashboard-system`, design blob `3c1e7e09f85665b28808b4c70ce0ee33d15ebaea`)  
**UX Ergonomic Reference:** `docs/research/HEX_UX_ANALYSIS.md`

---

## 1. Design Philosophy

PHŌNĒ adopts AJ Digital's **Editorial Intelligence Systems** visual language — **precision, architectural clarity, dark-first surfaces (`#080808` / `#0F0F0F`), a single Acid Lime signal accent (`#E8FF5A`), and crisp data telemetry**. No decorative marketing gradients, oversized hero banners, or off-system independent palettes.

## 2. Semantic Design Tokens (`packages/design-tokens` — AJDS 0.1.0)

| Semantic Token | Dark Value | Light Value | Role |
|---|---|---|---|
| `--phone-bg` | `#080808` | `#F4F1E9` | Window & sidebar canvas (Editorial dark / Warm paper light) |
| `--phone-surface` | `#0F0F0F` | `#FFFFFF` | Raised content panel & cards |
| `--phone-surface-elevated` | `#161616` | `#ECE7DC` | Active controls, inputs, badges |
| `--phone-border` | `#1E1E1E` | `#D8D2C5` | Hairline structural borders |
| `--phone-text-primary` | `#F2F2F2` | `#080808` | Primary labels & headings (AA/AAA verified) |
| `--phone-text-secondary` | `#A8A8A8` | `#4E4C46` | Descriptions, metadata, timestamps |
| `--phone-accent` | `#E8FF5A` | `#080808` | Acid Lime signal accent (`#080808` ink on `#E8FF5A` fills) |
| `--phone-data` | `#4DACFF` | `#1C6DC9` | Active telemetry, data streams, neutral operational signals |
| `--phone-success` | `#3DFFB0` | `#0F8C58` | Engine ready, model verified, live |
| `--phone-warning` | `#FFB340` | `#B56A00` | Approval required, degraded adapter, Hex paused |
| `--phone-error` | `#FF4545` | `#C62828` | Errors, stop / destructive confirmation |

- **Spacing:** 4 px base grid (`4, 8, 12, 16, 24, 32`).
- **Radii:** Control `4px`, Card `8px`, Floating Overlay Capsule `8px`, Pill `999px`.
- **Typography:** Display `Syne`, Body `DM Sans` (system sans fallback offline), Technical/Mono `DM Mono` (system mono fallback offline) strictly for IDs, endpoints, commands, and hashes; `tabular-nums` on all timers and latency readouts.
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
