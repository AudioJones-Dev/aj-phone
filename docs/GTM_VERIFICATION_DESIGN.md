# PHŌNĒ — Go-to-Market Verification, Milestones & KPI Design

This document defines what **PHŌNĒ (φωνή)** must be at go-to-market quality, what **Verification** must prove before deployment, and the exact cumulative milestones (**M1–M4**), **KPI Scorecards**, and governance promotion rules governing progression from today's Manual-mode private alpha to Internal GTM (`v0.1.0-internal`) and Public GTM (`v1.0.0`). PHŌNĒ is a local-first, zero-extra-LLM speech output companion that follows the operator's active screen (**Context-Smart Mode** with a one-click Floating HUD Lock), reads filtered executive-first prose from the active Codex, Claude Code, Antigravity, or Chrome/Edge web chat session so the operator does not have to read lengthy output, coordinates hands-free pause/resume with Hex speech-to-text, and proves readiness through a scripted three-tier verification gate (`ajphone check` + live workstation probes + signed human acoustic/UI sign-off and ELENCHOS review).

---

## Terms

- **Verification:** Evidence-backed proof that a build satisfies its real-world GTM quality bar across automated gates, live runtime probes, and human operator sign-off. *Avoid:* `it compiles`, `smoke check`, `done`.
- **GTM Quality:** The shippable threshold where PHŌNĒ is predictable, silent-by-default, bounded in resources, legally distributable for its target audience, and verified end-to-end. *Avoid:* `feature complete`, `alpha`.
- **North Star Loop:** The single primary end-to-end user workflow whose reliability and KPIs gate a GTM release. *Avoid:* `happy path`, `demo`.
- **Context-Smart Mode:** Active-screen-aware listening mode where PHŌNĒ binds playback to the single chat session currently in focus on the operator's screen and keeps all background sessions silent. *Avoid:* `broadcast`, `read everything`, `global auto-read`.
- **KPI Scorecard:** A privacy-safe, machine-generated JSON and Markdown record produced per milestone containing measured latency, memory, isolation, and operator sign-off outcomes with zero transcript text. *Avoid:* `telemetry`, `manual checklist only`.

---

## Why

The next phase of PHŌNĒ development is **Verification** — proving that the build achieves true go-to-market quality rather than merely passing isolated unit tests. In the operator's words, the core purpose of PHŌNĒ is to be *"context smart — it switches with each screen so the screen determines the context, so if I'm in a chat session it reads the output and I can then use Hex to speech-to-text my input; the whole point was to not have to read lengthy output."* Prior operational incidents (`INCIDENT-001` multi-session runaway broadcast and the trapped-desktop single-instance window failure) demonstrated that passing unit tests alone does not guarantee real-world desktop usability, session isolation, or reliable playback controls. Defining a concrete concept of Verification, cumulative milestones, and machine-tracked KPIs establishes an unambiguous target for every build leading to GTM deployment.

---

## Locked Decisions

### Q1 — Target Market & Rollout Sequence
**Decision: Option A — Internal / Private GTM first (AJ Digital daily operator product + ecosystem), then public `v1.0.0` as a second milestone.**

| Option | User experience | Technical correctness | Risk | Cost |
|---|---|---|---|---|
| **A: Internal / Private GTM first (AJ Digital daily operator product + ecosystem), then public v1.0 as a second milestone** | good | good | mixed | good |
| B: Public Windows desktop developer product right away (one-click signed installer, zero GPL-3.0, self-serve onboarding for any Codex/Claude user) | good | mixed | mixed | mixed |
| C: Headless local speech infrastructure / SDK platform (gateway + MCP + SDKs primary, desktop UI secondary) | poor | good | mixed | good |

Qualifying PHŌNĒ first as a daily-driver AJ Digital operator product validates real-world speech quality, session isolation, and Hex coordination on the live agent stack before paying for public code-signing, clean-VM packaging, and Apache-2.0 Misaki replacement. Its weakest axis is **Risk** (`mixed`): dogfooding exclusively on one pre-configured workstation can mask clean-machine installation and onboarding flaws until the M4 public wave.

- **Why B lost:** Forces resolving GPL-3.0 phonemizer replacement (`BLK-002`), signed Inno Setup packaging (`BLK-005`), and clean-machine onboarding before completing real daily internal qualification, raising immediate cost and delivery risk.
- **Why C lost:** Treating the desktop shell as secondary sacrifices the instant visual emergency controls, HUD lock, and session discoverability that `INCIDENT-001` proved essential for human trust (`ux: poor`).

---

### Q2 — Binding Definition of Verification
**Decision: Option A — Three-tier evidence gate: automated CI (`ajphone check`) + scripted live workstation probes (soak, memory, latency, isolation) + signed human acoustic/UI sign-off and independent ELENCHOS review.**

| Option | User experience | Technical correctness | Risk | Cost |
|---|---|---|---|---|
| **A: Three-tier evidence gate (`ajphone check` + scripted live workstation probes + signed human acoustic/UI sign-off and independent ELENCHOS review)** | good | good | good | mixed |
| B: Automated CI and synthetic soak tests only (live Bluetooth, tray, and acoustic checks remain advisory) | poor | mixed | poor | good |
| C: Human daily dogfooding only (ship once it feels stable for a week without formal soak or scanner gates) | mixed | poor | poor | good |

Only a three-tier gate covers all three real failure classes: code/schema regressions via CI, memory/CPU/handle leaks via scripted live probes, and real-world desktop visibility, Bluetooth routing, and acoustic quality via human sign-off plus independent ELENCHOS assurance. Its weakest axis is **Cost** (`mixed`): every release candidate requires recurring operator sign-off time and scanner execution.

- **Why B lost:** Synthetic tests passed while both `INCIDENT-001` and the hidden-desktop single-instance window bug broke the real user experience (`ux: poor`, `risk: poor`).
- **Why C lost:** Informal dogfooding cannot catch subtle secret-redaction regressions, admission edge cases, or gradual private-memory creep before they fail in production (`correct: poor`, `risk: poor`).

---

### Q3 — Release-Blocking North Star Loop
**Decision: Custom Operator Specification — Context-Smart active-screen bidirectional voice loop (the active screen determines which chat session is read aloud; the operator replies via Hex speech-to-text; lengthy output is spoken so the operator does not have to read walls of text).**

| Option | User experience | Technical correctness | Risk | Cost |
|---|---|---|---|---|
| A: Full hands-free bidirectional agent loop (Hex STT -> selected Codex/Claude session -> PHŌNĒ Admission -> Kokoro -> Bluetooth headset, with instant emergency controls) | good | mixed | mixed | mixed |
| B: Single-session agent voice output only (selected Codex/Claude session -> PHŌNĒ -> Bluetooth/desktop, with Hex coordination verified as an optional add-on) | mixed | good | good | good |
| C: Universal desktop reader first (`Ctrl+Alt+R` selected text + Chrome/Edge extension + Manual Control Center, with coding-agent hooks secondary) | mixed | good | good | good |
| **Chosen (Custom): Context-Smart active-screen switching across chat sessions + Hex STT input + executive reading of lengthy output** | — | — | — | — |

Rather than forcing manual session picking on every task switch, the North Star Loop anchors GTM verification to **active-screen context switching** combined with **Hex speech-to-text** and **hands-free reading of lengthy agent output**. Options A, B, and C were refined by this decision: A's manual session selection was upgraded to Context-Smart screen following; B was rejected because excluding Hex breaks the hands-free two-way workflow; C was rejected because a manual-only desktop reader misses the core mission of communicating with AI agents without reading lengthy terminal or chat output.

---

### Q4 — Context-Smart Active-Screen Binding & Crosstalk Prevention
**Decision: Option B — Context-Smart Follow + one-click Session Lock: auto-follows the active screen using deterministic foreground window-to-session matching (falling back to silence on ambiguity), paired with a Floating HUD Lock button.**

| Option | User experience | Technical correctness | Risk | Cost |
|---|---|---|---|---|
| A: Strict active-window matching only (foreground window title + process selects one session; switching windows or ambiguity immediately silences) | mixed | good | good | good |
| **B: Context-Smart Follow + one-click Session Lock (deterministic window-to-session matching with silence fallback + Floating HUD Lock toggle)** | good | good | mixed | good |
| C: Process-only fallback (whenever any Codex or Claude window is in front, speak whichever session finishes next) | mixed | poor | poor | good |

Auto-following the active screen removes manual UUID hunting while the HUD Lock preserves audio when an agent thinks for 20 seconds while the operator glances at another window or steps away from the desk. Its weakest axis is **Risk** (`mixed`): a forgotten Lock toggle could continue speaking a pinned session after switching screens, so the Floating HUD MUST render an unmistakable active Lock indicator next to Master Mute and Stop & Clear.

- **Why A lost:** Pure active-window matching cuts off the response you were waiting for the moment you Alt-Tab to a browser, editor, or second monitor (`ux: mixed`).
- **Why C lost:** Process-only matching cannot distinguish two Codex or Claude terminals running simultaneously and risks re-introducing `INCIDENT-001` crosstalk (`correct: poor`, `risk: poor`).

---

### Q5 — Handling Lengthy Agent Output Without Extra LLM Calls
**Decision: Option A — Deterministic executive-first filter: strip code blocks, diffs, tables, URLs, and raw file paths; speak clean prose up to a configurable cap with a spoken cue (`"more details on screen"`), plus a global hotkey to read the full response on demand.**

| Option | User experience | Technical correctness | Risk | Cost |
|---|---|---|---|---|
| **A: Deterministic executive-first filter (strip code/diffs/tables/URLs/paths, configurable prose cap + spoken cue + full-read hotkey)** | good | good | mixed | good |
| B: Uncapped prose playback (strip code/URLs/paths, then read every remaining paragraph verbatim with no length cap) | poor | good | mixed | mixed |
| C: Optional local-LLM / agent-side digest before synthesis (opt-in summary pass before Kokoro speaks) | good | mixed | mixed | poor |

Deterministic filtering obeys `AGENTS.md` Core Invariant #3 (zero extra LLM consumption), prevents multi-minute monologues, and gives the operator an immediate hotkey whenever a full read-through is desired. Its weakest axis is **Risk** (`mixed`): purely rule-based filtering can occasionally truncate a useful middle detail on unusually structured responses.

- **Why B lost:** Uncapped playback turns long status reports into 5–8 minute monologues that force manual interruption and inflate synthesis/queue duration (`ux: poor`, `cost: mixed`).
- **Why C lost:** Violates the zero-extra-LLM default, adds model memory/token overhead, and introduces 1–3 seconds of extra time-to-first-audio (`cost: poor`, `correct: mixed`).

---

### Q6 — Hard Internal GTM KPI Thresholds
**Decision: Option A — Balanced Daily-Driver KPIs.**

| Option | User experience | Technical correctness | Risk | Cost |
|---|---|---|---|---|
| **A: Balanced Daily-Driver KPIs (warm TTFA <= 1.5 s, Stop/Mute <= 100 ms, 0 leaks across 20 background turns, RSS <= 300 MB over 4-hour soak, idle CPU <= 1%, 100% Hex pause/no-auto-resume accuracy)** | mixed | good | good | good |
| B: Strict Real-Time KPIs (warm TTFA <= 600 ms via sentence streaming, Stop/Mute <= 50 ms, 0 leaks, RSS <= 250 MB over 8-hour soak, idle CPU <= 1%) | good | mixed | mixed | mixed |
| C: Relaxed Alpha KPIs (warm TTFA <= 3.0 s, Stop/Mute <= 250 ms, RSS <= 500 MB over 1-hour soak, tolerating occasional minor leaks) | poor | poor | poor | good |

Balanced Daily-Driver KPIs enforce zero tolerance on unsolicited session leaks, instant emergency stops, bounded memory, and 100% Hex coordination accuracy on the verified bounded-ONNX architecture without reopening memory-arena risk before Internal GTM. Its weakest axis is **User experience** (`mixed`): a warm delay up to `1.5 s` is comfortable for agent responses, though less snappy than sub-600 ms sentence streaming.

- **Why B lost:** Requiring `<= 600 ms` warm TTFA upfront forces sentence-streaming and ONNX arena retuning that risk pushing RSS back up and delaying M3 Internal GTM (`correct: mixed`, `risk: mixed`, `cost: mixed`).
- **Why C lost:** A 3-second lag breaks conversational rhythm with Hex, and tolerating any background leak violates the post-`INCIDENT-001` trust boundary (`ux: poor`, `correct: poor`, `risk: poor`).

---

### Q7 — Supported Chat Surfaces for Internal GTM v1.0
**Decision: Options A + B + C + D (Multi-Select) — Codex, Claude Code, Antigravity / IDE Agent Chat, and Chrome & Edge web chats are ALL in scope for Internal GTM v1.0.**

| Option | User experience | Technical correctness | Risk | Cost |
|---|---|---|---|---|
| **A: Codex sessions (CLI / desktop / terminal via Stop hook + active window & AgentOps title match)** | good | good | good | good |
| **B: Claude Code sessions (CLI / IDE terminal via Stop hook + active window & AgentOps title match)** | good | good | good | good |
| **C: Antigravity / IDE agent chat (via local MCP server + window context)** | good | mixed | good | good |
| **D: Chrome and Edge web chats (ChatGPT, Claude, Gemini via MV3 extension scoped to the active browser tab)** | good | mixed | mixed | mixed |

The operator selected all four surfaces (`A`, `B`, `C`, `D`) rather than deferring Antigravity and browser web chats to v1.1 so that Context-Smart Mode truly switches seamlessly across every chat surface used daily on the workstation. This intentionally accepts the higher verification surface area of C (`correct: mixed`, requires MCP/rule wiring) and D (`correct: mixed`, `risk: mixed`, `cost: mixed`, requires active-tab DOM completion observers and live Chrome/Edge QA) inside **Milestone M2**.

---

### Q8 — Trigger Contract for Chrome/Edge Web Chats & Antigravity
**Decision: Option A — Active-tab completion observer on allowlisted web-chat domains (Chrome/Edge MV3 extension emits one event only after streaming settles on the focused tab) + `ajphone mcp` (with `Ctrl+Alt+R` fallback) for Antigravity.**

| Option | User experience | Technical correctness | Risk | Cost |
|---|---|---|---|---|
| **A: Active-tab completion observer on allowlisted web-chat domains (MV3 extension waits for streaming settle on focused tab) + `ajphone mcp` (`Ctrl+Alt+R` fallback) for Antigravity** | good | mixed | mixed | good |
| B: Manual trigger only on browsers and Antigravity (hotkey or extension Speak button), reserving automatic Context-Smart speech for Codex and Claude Stop hooks | mixed | good | good | good |
| C: Windows UI Automation screen scraping across all foreground apps instead of browser extension + MCP | mixed | poor | poor | mixed |

Scoping the MV3 extension strictly to the focused tab on allowlisted domains (`chatgpt.com`, `claude.ai`, `gemini.google.com`) with a streaming-settled debounce enables hands-free web-chat playback while using `ajphone mcp` cleanly inside Antigravity. Its weakest axes are **Technical correctness** (`mixed`) and **Risk** (`mixed`): provider web DOM updates can break completion selectors, and debounce regressions could trigger early or duplicate reads unless verified against live browser tabs in M2.

- **Why B lost:** Breaks hands-free Context-Smart continuity every time the operator switches to ChatGPT, Claude web, Gemini web, or Antigravity (`ux: mixed`).
- **Why C lost:** Windows UIA accessibility trees vary wildly across Electron and Chromium apps, poll CPU continuously, and risk scraping private non-chat UI elements (`correct: poor`, `risk: poor`, `cost: mixed`).

---

### Q9 — Cumulative Verification Milestone Structure
**Decision: Option A — Four cumulative Verification Milestones (M1 -> M2 -> M3 [Internal GTM] -> M4 [Public GTM]).**

| Option | User experience | Technical correctness | Risk | Cost |
|---|---|---|---|---|
| **A: Four cumulative Verification Milestones: M1 Human Control & Containment -> M2 Context-Smart 4-Surface + Hex Loop -> M3 Sustained Stability & Ecosystem Sign-Off (Internal GTM) -> M4 Apache-2.0 Licensing, Signed Installer & ELENCHOS (Public GTM)** | good | good | good | mixed |
| B: Keep all 16 fine-grained phases as separate standalone checklists with no milestone rollups | poor | mixed | mixed | good |
| C: One single big-bang GTM verification gate after all internal and public blockers (including Misaki licensing and ELENCHOS) are resolved | poor | poor | poor | mixed |

Four cumulative milestones separate daily internal qualification (M1–M3) from external binary distribution gates (M4), giving every build a single pass/fail release scoreboard without stalling internal value behind public licensing and code-signing. Its weakest axis is **Cost** (`mixed`): running and recording a milestone scorecard takes a small recurring verification pass at each gate.

- **Why B lost:** Sixteen standalone rows obscure overall release readiness and let cross-cutting regressions slip between phases (`ux: poor`).
- **Why C lost:** Hides integration defects until the end and blocks internal rollout behind external ELENCHOS availability and Misaki migration (`ux: poor`, `correct: poor`, `risk: poor`).

---

### Q10 — KPI Tracking & Verification Evidence Architecture
**Decision: Option A — Scripted local `ajphone verify --milestone M1..M4` runner that writes privacy-safe JSON KPI Scorecards to `docs/verification/scorecards/`, updates a git-tracked `docs/verification/KPI_DASHBOARD.md`, and exposes live runtime KPIs in the Desktop Diagnostics screen.**

| Option | User experience | Technical correctness | Risk | Cost |
|---|---|---|---|---|
| **A: Scripted local `ajphone verify --milestone M1..M4` runner -> JSON KPI Scorecards (`docs/verification/scorecards/`) + `KPI_DASHBOARD.md` + Desktop Diagnostics live KPIs** | good | good | good | good |
| B: Manual Markdown tables updated by hand in `docs/STATUS.md` and `VALIDATION_REPORT.md` after each test session | mixed | poor | mixed | good |
| C: External cloud telemetry / SaaS observability dashboard (e.g., Grafana Cloud or PostHog) | good | mixed | poor | poor |

This option is **best on every axis**: machine-generated JSON scorecards prevent stale hand-copied numbers, enforce privacy-by-default (zero transcript text retained or transmitted), surface live health directly in the desktop Diagnostics view, and run locally at zero recurring cost.

- **Why B lost:** Hand-maintained tables drift from runtime reality and miss silent regressions (`correct: poor`).
- **Why C lost:** Conflicts with PHŌNĒ's local-first, loopback-only, zero-cloud privacy architecture and adds recurring external service cost (`risk: poor`, `cost: poor`).

---

### Q11 — Governance Promotion & Hold Release Rules
**Decision: Option A — Staged promotion: lift the AgentOps `INCIDENT-001` hold once M1 + M2 pass; merge PR #1 into `main` as `v0.1.0-internal` once M3 passes; block any public release tag (`v1.0.0`) strictly on M4 (Apache-2.0 Misaki G2P, signed `.exe`, and clean ELENCHOS review).**

| Option | User experience | Technical correctness | Risk | Cost |
|---|---|---|---|---|
| **A: Staged promotion (lift AgentOps hold after M1 + M2; merge PR #1 to `main` as `v0.1.0-internal` after M3; block public `v1.0.0` strictly on M4)** | good | good | mixed | good |
| B: Keep PR #1 unmerged and the AgentOps hold active until M4 (including external ELENCHOS readiness and Misaki licensing) is 100% green | mixed | good | good | mixed |
| C: Tag `v1.0.0` publicly as soon as M3 passes, shipping `services/speech-runtime` under GPL-3.0 and deferring ELENCHOS to post-launch | mixed | poor | poor | good |

Staged promotion closes `INCIDENT-001` and establishes a clean `main` baseline once Internal GTM (M3) is proven on real hardware, without letting external ELENCHOS provisioning freeze internal progress while keeping public distribution hard-gated on M4. Its weakest axis is **Risk** (`mixed`): merging `main` as `v0.1.0-internal` happens before independent ELENCHOS review finishes, relying on CI, M3 human sign-off, and hard M4 tagging rules.

- **Why B lost:** Leaves `main` frozen and PR #1 accumulating rebase drift indefinitely while external ELENCHOS runtime provisioning (`BLK-001`) remains unresolved (`ux: mixed`, `cost: mixed`).
- **Why C lost:** Ships publicly without independent ELENCHOS assurance and forces GPL-3.0 copyleft obligations on distributed binaries (`correct: poor`, `risk: poor`).

---

## Implementation Blueprint: Milestones (M1–M4) & KPI Scorecard Contract

### Cumulative Milestone Gate Matrix

| Milestone | Scope & Required Capabilities | Mandatory Evidence (Tier 1 + Tier 2 + Tier 3) | Promotion Unlocked |
|---|---|---|---|
| **M1 — Human Control & Containment** | Manual-mode startup (`listening_mode: "manual"`, `automatic_reading: false`), visible Start Menu `.exe` on real desktop, Bluetooth routing, Speak test, Master Mute (`0` backlog, non-replay on unmute), Stop & Clear, System Tray, global hotkeys (`Ctrl+Alt+M/S/P/R`), fresh PowerShell CLI, Window `X` to tray vs runtime shutdown. | `ajphone check` PASS; `ajphone verify --milestone M1` PASS; signed operator Stage A checks (`INCIDENT-001_ACCEPTANCE.md` items 1–10, 17). | Unblocks Context-Smart Mode implementation (M2). |
| **M2 — Context-Smart 4-Surface + Hex Loop** | Foreground window + title watcher (`win32.rs` -> `/v1/context/focus`), Context-Smart Follow + Floating HUD Lock badge, Sessions UI displaying **Chat Title + Harness** ahead of short UUID, executive-first deterministic prose filter + `"more details on screen"` cue + full-read hotkey, Codex + Claude Code hooks, Antigravity `ajphone mcp`, Chrome/Edge MV3 active-tab settled-completion observer, live Hex 3.5.2 pause/no-auto-resume. | `ajphone check` PASS; `ajphone verify --milestone M2` PASS (20-turn isolation probe = `0` leaks, executive filter tests, MV3 active-tab tests); live operator sign-off across all 4 surfaces + live Hex mic dictation (`INCIDENT-001_ACCEPTANCE.md` items 11–16). | **Lift AgentOps `INCIDENT-001` hold** (`50cb0e96-87d8-4e72-b0c4-ff803da3396b`). |
| **M3 — Sustained Stability & Ecosystem (Internal GTM)** | 4-hour sustained workstation soak (`<= 300 MB` RSS, flat private commit, `<= 1%` idle CPU), live Diagnostics KPI view in desktop app, AgentOps read-only session attribution + ATLAS adapter intake through admission policy, ONTOS `phone.ajdigital.app` (`proposed`, `local_only`, loopback `127.0.0.1:7865`) manifest parity. | `ajphone check` PASS; `ajphone verify --milestone M3` PASS (4-hour soak KPI scorecard green); operator sign-off (`INCIDENT-001_ACCEPTANCE.md` item 18 + daily-driver approval). | **Internal GTM (`v0.1.0-internal`):** owner-approved merge of **PR #1** into `main`. |
| **M4 — Clean-Machine Distribution, Licensing & Assurance (Public GTM)** | Replace GPL-3.0 `phonemizer`/`espeakng-loader` with Apache-2.0 Misaki G2P (`BLK-002`, passing audio quality & TTFA parity), signed Inno Setup `PHONE-Setup-1.0.0-x64.exe` verified on a clean Windows VM (`BLK-005`), ONTOS Wave 1 CI validation (`BLK-007`), and clean independent ELENCHOS review (`BLK-001`). | `ajphone check` PASS; `ajphone verify --milestone M4` PASS; clean-VM install/upgrade/uninstall proof; `elenchos review` exit `0` with zero critical/high unresolved findings. | **Public GTM (`v1.0.0`):** tag & publish public Windows installer. |

### Binding KPI Thresholds (Internal GTM — Q6 Option A)

| KPI Metric | Target Threshold (PASS) | Measurement Method | Privacy Rule |
|---|---|---|---|
| **Warm Time-to-First-Audio (TTFA)** | `<= 1,500 ms` (p95) | Live Kokoro probe via `ajphone verify` | Synthetic fixed test phrase only |
| **Emergency Stop & Clear / Master Mute Abort** | `<= 100 ms` (audio silence + `queue_depth == 0`) | Live playback interrupt probe + human verification | Timing metrics only |
| **Session Isolation / Unsolicited Leak Count** | `0` leaks across `>= 20` background/subagent/unrelated turns | Multi-session isolation probe across all 4 surfaces | Session IDs & counters only; zero text |
| **Sustained Working Set (RSS)** | `<= 300 MB` over 4-hour active soak (flat private commit trend) | `GetProcessMemoryInfo` sampling via `/v1/status` | Numeric process telemetry only |
| **Idle CPU Utilization** | `<= 1.0%` average when idle | Process CPU delta probe | Numeric process telemetry only |
| **Hex Dictation Pause & Manual-Stop Respect** | `100%` pause on Hex recording; `0%` unwanted resume after manual stop/mute | State-machine probe + live Hex 3.5.2 mic sign-off | Boolean pass/fail only |
| **Web Chat Completion Accuracy** | `0` mid-stream triggers; `0` background-tab triggers | Focused vs background tab probe in Chrome & Edge | Event counts only; zero DOM text |
| **Automated Gate & Secret Hygiene** | `7/7` `ajphone check` stages PASS; `0` secrets; `0` forbidden artifacts | `.\scripts\ajphone.ps1 check` + secret scanner | Repo scan summary only |

### KPI Scorecard Artifact Format (`docs/verification/scorecards/<milestone>-<YYYYMMDD>-<sha>.json`)

Every `ajphone verify --milestone M1|M2|M3|M4` run emits a privacy-safe JSON scorecard containing:
- `schema_version`, `milestone`, `git_commit`, `timestamp_utc`, `overall_status` (`PASS` | `FAIL` | `PENDING_HUMAN_SIGN_OFF` | `BLOCKED`)
- `tier1_ci`: `ajphone_check_passed`, `tests_passed`, `tests_total`, `secrets_found`, `forbidden_artifacts`
- `tier2_probes`: `warm_ttfa_p95_ms`, `stop_abort_ms`, `unsolicited_leaks`, `soak_duration_min`, `rss_peak_mb`, `rss_end_mb`, `idle_cpu_pct`, `hex_pause_pass`, `surfaces_tested`
- `tier3_human_and_assurance`: `operator_signoff_status`, `operator_signed_items`, `elenchos_status`

Running `ajphone verify` regenerates `docs/verification/KPI_DASHBOARD.md` directly from the latest scorecards per milestone and exposes live runtime metrics on the Desktop **Diagnostics** screen via `GET /v1/diagnostics` / `GET /v1/status`.

---

## Routine Choices

- **Sessions List Discoverability (from live operator review):** Display **Chat Title** (from read-only AgentOps SQLite lookup or local harness/repository metadata) and **Harness badge** (`Codex`, `Claude Code`, `Antigravity`, `Chrome/Edge`) as the bold primary row headline in the Control Center **Sessions** screen, moving the truncated session UUID to secondary muted metadata. Apply after Stage A (M1) signs off and before M2 Context-Smart verification.

---

## Verified Facts

- **Speech Runtime & Kokoro-82M Baseline:** Bounded 4-thread arena-off Kokoro-82M INT8 runtime verified at `209.79 -> 225.16 -> 217.98 MB` RSS across soak testing (`793.89 -> 798.89 MB` flat private commit, `3–4` threads, `<1%` idle CPU), `1.38 ms` HTTP Stop & Clear (`31.55 ms` audio abort), and `1.38–1.58 s` warm single-call synthesis (`506.87–675.83 ms` warm E2E TTFA was previously measured with ONNX arena enabled).
- **Automated Verification Gate:** `.\scripts\ajphone.ps1 check` passes `7/7` stages (`53/53` tests: `20` Vitest + `28` Pytest runtime + `3` Rust Tauri + `2` Pytest SDK) plus `2` isolated Rune prototype tests (`55/55` total), with `0` secrets and `0` forbidden binary artifacts across `171` scanned files.
- **Win32 Foreground Detection Ready:** `apps/desktop/src-tauri/src/win32.rs` already implements `GetForegroundWindow()` + `QueryFullProcessImageNameW` (`foreground_app_name()`), providing a direct zero-LLM hook point to add `GetWindowTextW` foreground-title context events for Context-Smart Mode.
- **Read-Only AgentOps Discovery Active:** `services/speech-runtime/src/phone_runtime/admission.py` queries `C:\Users\AJDigital\AgentOps\data\registry.sqlite` strictly read-only (`?mode=ro`, `0.25 s` timeout) and live-discovers active AgentOps sessions (`title`, `harness`, `session_id`) without writing to AgentOps.
- **Live Workstation Surface Hooks:** Claude Code Stop hook (`~/.claude/settings.json`), Codex native Stop hook (`~/.codex/hooks.json`), Chrome/Edge Native Messaging Registry entries (`com.ajdigital.phone`), built MV3 extension bundle (`apps/browser-extension/dist/`), Start Menu shortcut (`PHONE.lnk`), and fresh-PowerShell CLI shim (`%LOCALAPPDATA%\AJDigital\PHONE\bin\ajphone.cmd`) are all installed and verified.
- **Desktop Visibility Root Cause Resolved:** Launching GUI binaries from an isolated agent shell desktop (`WinSta0\exebox-...`) trapped the single-instance lock (`tauri_plugin_single_instance`) off the user's real desktop (`WinSta0\Default`); terminating the trapped process allowed **Start -> `PHONE`** to open the live Control Center visibly on the operator's screen (confirmed by live operator screenshot).
- **ONTOS Service Registry Alignment:** Upstream `AudioJones-Dev/ontos` at `af1c3f8` (`ADR-019`) registers `aj-phone` in `registry/service-discovery.yaml` as `canonical_subdomain: "phone.ajdigital.app"`, `status: "proposed"`, `deployment_environment: "local"`, `exposure_classification: "local_only"`, `authorization_requirements: "local-host-only-no-public-exposure"`, mirrored in `docs/ecosystem/SERVICE_MANIFEST.json`. Port `7865` remains strictly loopback (`127.0.0.1:7865`).
- **Active Holds & External Blockers:** AgentOps incident hold `50cb0e96-87d8-4e72-b0c4-ff803da3396b` (`INCIDENT-001`), Review PR #1 (`pr/phone-foundation-v0.1` -> `main`, unmerged), `BLK-001` (`Elenchos AI v0.2.0` reports `ready: false`), `BLK-002` (GPL-3.0 `phonemizer 3.6.0` + `espeakng-loader 0.2.4`), and `BLK-005` (Inno Setup `iscc.exe` not provisioned).

---

## Risks

- **Single-Workstation Blind Spot (from Q1):** Dogfooding only on the owner's configured machine can mask clean-install failures, missing WebView2/Visual C++ runtime assumptions, and first-run onboarding friction until M4. *Mitigation:* M4 explicitly requires clean-Windows-VM install/upgrade/uninstall verification before `v1.0.0`.
- **Forgotten HUD Session Lock (from Q4):** Leaving Session Lock enabled after switching tasks could cause unexpected speech from a pinned chat. *Mitigation:* Display a high-contrast active Lock pill on the Floating HUD alongside instant Master Mute (`Ctrl+Alt+M`) and Stop & Clear (`Ctrl+Alt+S`), and auto-clear Lock on runtime restart.
- **Deterministic Filter Over-Truncation (from Q5):** Rule-based stripping and length caps can occasionally drop an important detail in unusually formatted output. *Mitigation:* Speak a clear `"more details on screen"` cue whenever truncated, exempt `agent.approval_required` from truncation, and bind a one-key "Read full last response" hotkey.
- **Web Chat DOM Selector Drift (from Q7 & Q8):** OpenAI, Anthropic, and Google frequently change ChatGPT, Claude, and Gemini DOM structures, which can break completion detection or trigger premature reads. *Mitigation:* Keep per-domain adapter modules isolated in `apps/browser-extension/src/content.ts`, enforce strict focused-tab + streaming-settled debounce checks, default new domains to OFF, and run live M2 browser tests per release.
- **Merging `main` Before External ELENCHOS Readiness (from Q11):** Staged promotion merges `v0.1.0-internal` after M3 while `BLK-001` remains open externally. *Mitigation:* Require green `ajphone check`, zero-secret scan, green M3 4-hour soak scorecard, explicit owner approval to merge PR #1, and a hard block preventing any public `v1.0.0` tag or binary release before M4 passes clean ELENCHOS review.
- **Latency vs. Memory Tension (from Q6):** Maintaining `<= 1.5 s` warm TTFA alongside `<= 300 MB` RSS across long utterances requires bounded sentence chunking so the first sentence starts speaking quickly while ONNX stays memory-bounded. *Mitigation:* Measure warm TTFA p95 inside `ajphone verify` on both short and 900-char responses.

---

## Deferred

- **Mobile Companion (`apps/mobile`, `BLK-008`):** Deferred past M3/M4. *Reopen trigger:* Windows M3 Internal GTM verified and Android SDK / macOS Xcode build environment provisioned.
- **Rune Native Desktop Migration (`prototypes/rune-desktop`):** Deferred; Tauri 2 remains ratified for `v0.1.0-internal` and `v1.0.0`. *Reopen trigger:* Measured WebView2 memory/latency regression that cannot be resolved in Tauri 2 after M4.
- **Sub-600 ms Sentence-Streaming ONNX Optimization & Optional Local-LLM Digest:** Deferred past M3 Internal GTM. *Reopen trigger:* Daily operator feedback during M3/post-M3 indicating `<= 1.5 s` TTFA or deterministic executive filtering is insufficient in real use.
- **Cloud / Hosted TTS or Public Port `7865` Exposure:** Explicitly prohibited under PHŌNĒ's local-first architecture (`ADR-002` and ONTOS `ADR-019` `local_only`). *Reopen trigger:* Separate architectural ADR ratified by the owner.

---

## Open Threads

None. Every question in the grill was answered and zero discussion threads ended without a decision.
