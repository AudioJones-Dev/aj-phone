# Hex UX Analysis

**Reference Repository:** `https://github.com/anomalyco/hex`  
**Verified Commit SHA:** `024ccec21cdce9826c65718f65b52715f0aaa4fd` (`v3.5.2`, `2026-12-01`)  
**Primary Sources Audited:** `docs/design-system.md`, `src/rune_ui/sidebar.rs`, `src/rune_ui/onboarding.rs`, `src/rune_ui/controls.rs`, `src/rune_hud.rs`, `docs/windows.md`

---

## 1. Visual & Layout Architecture (Verified)

Hex positions itself as a quiet, native OS utility rather than a web SaaS dashboard (`docs/design-system.md`):

- **Window shell:** Deep-background left navigation sidebar paired with a raised, rounded main content panel (`radius.lg` = 8 pt).
- **Spatial discipline (4 pt base):** Strict spacing scale (`2, 4, 8, 12, 16, 24, 32, 48`). Two vertical rails govern alignment: card edge (`16 pt`) and text/control rail (`32 pt`). Row heights are tokenized (`row_h_compact = 28`, `row_h = 48`, `row_h_described = 60`, `header_h = 52`).
- **Concentric radii:** Outer radius minus inset equals inner radius (`R_inner = R_outer - inset`), enforced via compile-time assertions for floating capsules (`14 - 4 = 10`, `14 - 6 = 8`, `14 - 8 = 6`).
- **Typography:** Six disciplined roles (`22, 18, 14, 13, 12, 11`). Tabular numerals (`font-variant-numeric: tabular-nums`) are mandatory on all live counters/timers so playback clocks never jitter horizontally. Monospace is restricted strictly to code, paths, and commands.
- **One primary accent per screen:** Only a single primary action per screen carries the accent fill. Ongoing states (active recording, ready, warning) use neutral buttons with a small `status_dot` rather than loud colored banners.
- **Instant hover:** Interactive list/sidebar targets switch hover state instantaneously without laggy fade transitions, while settings rows never highlight as a whole unless the entire row is clickable.
- **Copy voice:** Sentence case everywhere, concise single-line descriptions with no trailing periods, no redundant intro paragraphs above cards, and two-step confirmations for destructive actions (`…` suffix).

---

## 2. Floating HUD & Non-Intrusive Overlay Patterns (Verified)

In `src/rune_hud.rs` and `docs/design-system.md`:

- **Zero focus stealing:** On Windows, the HUD is a topmost tool window with `WS_EX_NOACTIVATE` shown via `SW_SHOWNOACTIVATE`, ensuring dictation never disrupts the active IDE, terminal, or browser text caret.
- **Always-dark floating chrome:** Even when the main settings window follows the OS light/dark appearance, floating recording HUDs and capsules draw dark (`#101113`-class high-contrast surface) so they remain legible over any bright or dark desktop window.
- **Compact footprint:** `304 × 80 pt` on Windows (`12 pt` top margin or `24 pt` bottom margin), docked cleanly with `8 pt` gap (`overlay_dock::GAP`) from sibling floating surfaces.
- **Hardware-respectful idle:** When the HUD is hidden or the main window is closed, GPU surfaces are torn down (`release_gpu_when_closed` / `release_gpu_when_hidden`) so idle VRAM and CPU drop near zero.

---

## 3. Onboarding & System Tray Lifecycle (Verified)

- **State-machine onboarding (`src/rune_ui/onboarding.rs`, `src/desktop/onboarding.rs`):** First-run setup is driven by an explicit `Flow` state machine that tracks permissions, model download progress, and a live practice test. Steps that are already satisfied skip automatically, and setup can be replayed cleanly (`hex onboarding reset`) without deleting user settings or models.
- **Tray-first desktop behavior (`src/windows/rune.rs`):** Closing the settings window hides the UI while keeping the daemon and tray alive. Launching the executable a second time signals the running instance via a Windows named event to focus/reopen the control center instead of spawning duplicate processes.

---

## 4. Translation to PHŌNĒ UX (Independent Visual Identity)

PHŌNĒ adopts Hex's **ergonomic discipline** while maintaining a **completely independent visual identity** (Mandate Section 12):

| UX Dimension | Hex Pattern (Verified) | PHŌNĒ Adaptation |
|---|---|---|
| Color palette | `rune-theme-opencode` | Independent PHŌNĒ semantic tokens: Dark bg `#101113`, surface `#181A1E`, elevated `#22252A`, border `#30343B`, primary text `#F4F5F7`, secondary `#A1A6B0`, accent `#8B9DFF`, success `#36B37E`, warning `#D9A441`, error `#E06464` (+ Light and System themes). |
| Window layout | Sidebar + raised content panel | `960 × 680` default control center with grouped sidebar (`GENERAL`, `PREFERENCES`, `DEVELOPER`, `SYSTEM`) and raised workspace panel. |
| Floating overlay | Click-through Dot scope HUD (`304×80`, always dark) | Compact always-dark speech capsule (`PHŌNĒ · CODEX · Speaking · 00:18 [Pause] [Skip] [Stop]`), non-activating (`WS_EX_NOACTIVATE`), interactive playback controls without stealing keyboard focus, reduced-motion fallback. |
| Immediate utility | Overview shows Enabled/Disabled + active model immediately | Overview communicates Engine readiness, Kokoro model status, current voice, output device, playback state, queue depth, and a 1-click **Test voice** + **Mute/Stop** control within 2 seconds. |
| Visual verification | Named fixture scenes (`--snap`) + light/dark comparison | Semantic `data-phone-*` inspection attributes + headless Playwright screenshot & state verification across Light and Dark themes. |
