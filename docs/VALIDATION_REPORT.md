# PHŌNĒ — Functional Validation, Rune Feasibility & Release Readiness Report

**Date:** `2026-12-01`  
**Repository:** `https://github.com/AudioJones-Dev/aj-phone.git`  
**Branch:** `bootstrap/phone-foundation` (`main` untouched)  
**Validation Host:** Windows 11 Home x64 (`10.0.26300`), Intel Core Ultra 7 265KF (20c), 32 GB RAM, NVIDIA RTX 5070 (12 GB VRAM), Focusrite USB Audio / Logi Dock / Realtek HD Audio  
**Toolchains:** Python `3.13.15` (`uv 0.13.7`), Node `v26.13.0` (`corepack pnpm 12.25.1`), Rust `1.100.1` + `1.99.1` (Rune), VS 2022 Build Tools, WebView2 `158.0.4370.45`, Hex `3.5.2` (live PID `25992`), Chrome, Edge, Claude CLI, Codex CLI

---

## 1. Mandatory Capability Matrix (Strict Classification)

Classifications used strictly as mandated:
`Implemented` | `Automated-test verified` | `Live-runtime verified` | `Independently reviewed` | `Release eligible` | `Blocked` | `Deferred`

| Capability | Work Package | Classification | Measured Evidence & Honest Scope Boundary |
|---|---|---|---|
| **Local Speech Runtime & Kokoro-82M INT8 Synthesis** (`services/speech-runtime`) | WP-001 | **Live-runtime verified** | Cold boot to `/health` ready: **`1730.4 ms`–`2632.0 ms`**; `kokoro-onnx` verified SHA-256 (`kokoro-v1.0.int8.onnx` + `voices-v1.0.bin`); `54` voices; `16` audio devices (`Focusrite USB`, `Logi Dock`, `Realtek`, `wr4400_8211`); live synthesis `2026.4 ms` cold / `315.3 ms` warm (`131,116 B` WAV); `stop` HTTP **`1.04 ms`** (`31.55 ms` audio abort); loaded RSS **`215.59 MB`**. |
| **Playback Queue, Pause, Resume, Skip, Stop, Mute** | WP-001 | **Live-runtime verified** | Verified via live HTTP requests against running `127.0.0.1:7865` daemon (`speak -> queued`, `pause/resume/skip/mute_toggle -> true`, `stop -> 1.04 ms`) + `22` Pytest tests. |
| **Desktop Control Center & Floating Overlay UI (AJDS 0.1.0)** | WP-001 / WP-007 | **Live-runtime verified** | Connected live on authorized loopback origin `http://127.0.0.1:1420` to `127.0.0.1:7865`; visual screenshots captured (`phone-desktop-overview-dark.png`, `phone-desktop-overlay.png`) showing `#080808` canvas, `#E8FF5A` Speak CTA, `Operational · kokoro-onnx`, and live Focusrite output device. |
| **Windows Tauri 2 Native Shell Binary** (`apps/desktop/src-tauri`) | WP-001 / WP-009 | **Live-runtime verified** *(launch & memory)* / **Automated-test verified** *(Win32 helpers)* | Release binary built cleanly (`11.12 MB`, `RELEASE_EXE_ALIVE=True`, main process RSS **`37.69 MB`**, clean terminate); `3/3` Rust unit tests pass. **Boundary:** Interactive GUI clicks on tray menu, global hotkey chords (`Ctrl+Alt+R/P/S/N/M`), Bluetooth headset audio routing, and foreground selected-text capture require an interactive desktop operator session. |
| **Hex 3.5.2 Cooperative Coordination** | WP-002 | **Live-runtime verified** *(discovery & polling)* / **Automated-test verified** *(state transitions)* | Discovered live Hex `3.5.2` at `127.0.0.1:57155` (PID `25992`, `capture_state: idle`); 15 live `POST /control` polls measured **`10.51 ms` p50 / `11.11 ms` p95**, **`15.62 ms` CPU** total (`132.58 ms` wall), zero idle polling. Unit tests verify manual pause is never reversed by Hex resume and Hex disconnect mid-recording cleanly releases pause. **Boundary:** Live microphone dictation acoustic-feedback test requires interactive operator speech. |
| **Claude Code `Stop` Hook Adapter** | WP-003 | **Live-runtime verified** *(CLI pipe ingest & dedup)* | Live `ajphone ingest claude-hook` returned `queued` on first turn and `deduplicated` on repeat (spoken once). **Boundary:** User's personal `~/.claude/settings.json` does **not** have the Stop hook installed (`has_stop_hook: false`); requires user opt-in per `docs/ecosystem/REGISTRATION.md`. |
| **Codex App Server / CLI JSONL Adapter** | WP-003 | **Live-runtime verified** *(JSONL pipe)* / **Deferred** *(existing desktop GUI session)* | Live `ajphone ingest codex-jsonl` ingested `2` events (ignored streaming delta, queued completed turn + verbatim high-priority approval). **Explicit Distinction:** Codex CLI/App Server JSON-RPC stream works; automatic attachment to an already-running Codex desktop GUI session is **not** exposed by Codex and is not claimed. |
| **Antigravity Integration** | WP-003 | **Automated-test verified** | Event normalization (`adapt_ecosystem_event`) and local MCP stdio server (`ajphone mcp`, 9 tools) verified via Pytest. Automatic Antigravity runtime event streaming is **not** assumed; callers integrate via MCP or HTTP/CLI. |
| **ONTOS CloudEvents 1.0 Alignment** | WP-003 / WP-008 | **Live-runtime verified** | Validated against `AudioJones-Dev/ontos@7889752` (`ontos:event` v0.1.0, `status: proposed`, `consumer-manifest.json` pinned for `aj-phone`). Live `ajphone ingest ontos` ingested CloudEvents 1.0 envelope; `classification: "restricted"` suppressed by default. |
| **Chromium MV3 Browser Extension & Native Messaging** | WP-004 | **Live-runtime verified** *(native host stdio & origin rejection)* / **Automated-test verified** *(extension logic)* | Live `ajphone native-host` framed stdio exchanged `[true, true]` for `status` & `stop` (`exit 0`); untrusted `Origin: https://evil.example.com` rejected with `HTTP 403`; `3/3` Vitest extension tests pass (ChatGPT, Claude, Gemini DOM adapters, password/sensitive-domain guards, dedup). **Boundary:** System-wide Chrome/Edge registry key install and live browser sideload against chatgpt.com/claude.ai/gemini.google.com require interactive user browser session. |
| **Security, Auth, Privacy & Resilience** | WP-005 | **Live-runtime verified** | Live runtime verified: missing auth `401`, wrong token `401`, DNS rebinding `Host` `403`, untrusted `Origin` `403`, oversized `>64 KiB` body `413`, malformed JSON `422`, `0` pairing tokens leaked in logs, `0` private speech payloads leaked in logs, rate limiter + secret redactor + approval non-execution invariant verified. |
| **Isolated Rune Desktop Feasibility Prototype** (`prototypes/rune-desktop`) | WP-006 | **Automated-test verified** *(+ headless GPU snap & AccessKit tree)* | Compiled on Rust `1.99.1` pinned to `anomalyco/rune@73a372d` (`2/2` tests passed); warm GPU init **`198.8 ms`**, first frame **`83.17 ms`**, `0` frames over budget, AccessKit `--tree` verified, linear-RGB AJDS snapshots rendered (`phone-rune-speaking.png`, `phone-rune-approval.png`). **Decision:** Retain Tauri 2 for `v0.1.0`; do not migrate yet. |
| **AJDS 0.1.0 Editorial Intelligence Adoption** | WP-007 | **Live-runtime verified** | Canonical `#080808`/`#0F0F0F`/`#E8FF5A`/`#4DACFF`/`#3DFFB0`/`#FFB340`/`#FF4545`/`#F2F2F2` + Syne/DM Sans/DM Mono adopted in `packages/design-tokens`, `apps/desktop`, `prototypes/rune-desktop`, and `docs/UX.md`; WCAG AA contrast tests pass. |
| **Ecosystem Service Registration** (`AgentOps`, `ATLAS`, `KYVERNA`, `ELENCHOS`, `ONTOS`) | WP-008 | **Implemented** | `docs/ecosystem/SERVICE_MANIFEST.json` & `docs/ecosystem/REGISTRATION.md` published; PHŌNĒ remains 100% independently deployable. |
| **Windows Per-User Installer Candidate** (`packaging/windows/`) | WP-009 | **Implemented** *(PowerShell script tested; Inno Setup `.iss` authored)* | `ajphone.iss` + `install-windows.ps1` + `docs/INSTALL_WINDOWS.md` created; release `aj-phone-desktop.exe` (`11.12 MB`) compiled & smoke-tested. **Boundary:** Inno Setup `iscc.exe` is not installed on host, so compiled `PHŌNĒ-Setup-0.1.0-x64.exe` awaits CI/workstation Inno Setup execution. |
| **Independent ELENCHOS Automated Review** | WP-009 | **Blocked** | Local checkout `Elenchos AI` (`v0.2.0`) ran `status --scans-only --format json` and returned `ready: false` (`git: ready`, `runtime: missing`, `report_validator: missing` — `ELENCHOS_RUNTIME_ROOT` scanner binaries not provisioned on this host). Supplemental automated secret & artifact scan across all `142` repo files returned **`0` secrets and `0` forbidden binary artifacts**. |
| **Android On-Device `sherpa-onnx` APK Build** | Mobile Phase 3–4 | **Blocked** | `apps/mobile` TypeScript core passes `4/4` Vitest tests, but `java`, `adb`, and Android SDK/NDK (`ANDROID_HOME`) are not installed on this host. |
| **iOS Companion & Production Mobile Store Packaging** | Mobile Phase 5–8 | **Deferred** | Requires macOS/Xcode build host and Phase 5+ implementation. |
| **Public Production Release (`v0.1.0` tag / `main` merge)** | WP-009 | **Blocked** *(awaiting human approval & GPL-3.0 boundary decision)* | Requires explicit human approval to initialize/merge `main`, ELENCHOS runtime review, and GPL-3.0 `phonemizer`/`espeakng-loader` compliance decision (`ADR-003`) before closed-source binary distribution. |

---

## 2. Automated Verification Gate (`.\scripts\ajphone.ps1 check`)

All 7 verification stages pass cleanly (**47 automated tests** in `ajphone check` + **2 Rune prototype tests** = **49 total automated tests**, 0 failures):

1. **TypeScript typecheck (`tsc`)** — 6 workspace packages: **PASSED**
2. **TypeScript unit, contrast & contract tests (`vitest`)** — `20/20` passed (`design-tokens`: 3, `event-contracts`: 5, `sdk-js`: 3, `mobile`: 4, `browser-extension`: 3, `desktop`: 2)
3. **Production UI & package builds (`pnpm -r build`)** — 6 packages built cleanly (`apps/desktop/dist` compiled with AJDS 0.1.0)
4. **Python speech-runtime lint (`ruff`)** — All checks passed
5. **Python speech-runtime tests (`pytest`)** — `22/22` passed (contracts, filter, redactor, queue, state machine, security, rate limit, cross-device, MCP, native messaging, Hex coordinator, real Kokoro-82M synthesis, Claude/Codex/Antigravity/ONTOS adapters)
6. **Rust Tauri 2 native desktop shell (`cargo test`)** — `3/3` passed (`aj-phone-desktop.exe` debug `16.92 MB`, release `11.12 MB`)
7. **Python SDK (`packages/sdk-python` `ruff` + `pytest`)** — `2/2` passed
8. **Supplemental WP-006 Rune prototype (`prototypes/rune-desktop` `cargo test`)** — `2/2` passed

---

## 3. License, Secret Hygiene & Model Redistribution Audit

- **Secret & Artifact Scan:** Scanned all `142` repository files -> **`0` leaked API keys/tokens/private keys**, **`0` committed `.onnx`, `.bin`, `.wav`, `.pem`, `.key` files**.
- **Model Redistribution (`Kokoro-82M`):** Weights (`kokoro-v1.0.int8.onnx` 88.08 MB, `voices-v1.0.bin` 26.91 MB) are licensed **Apache-2.0**, downloaded on demand outside git into `%LOCALAPPDATA%\aj-phone\models\kokoro-v1.0\`, and SHA-256 verified before loading.
- **Transitive GPL-3.0 Compliance Notice (`ADR-003`):** `kokoro-onnx` transitively depends on `phonemizer` / `espeakng-loader` (**GPL-3.0**). It is strictly process-isolated inside `services/speech-runtime` (`127.0.0.1:7865`). Desktop UI, browser extension, mobile core, and SDKs communicate purely over loopback HTTP/WebSocket/MCP. Before any closed-source binary redistribution bundling the Python runtime, replace the phonemizer with Apache-2.0 **Misaki** or publish `services/speech-runtime` under GPL-compatible terms.
- **Third-Party Attribution:** `THIRD_PARTY_NOTICES.md` tracks Hex (MIT), Rune (Apache-2.0/MIT), Kokoro-82M (Apache-2.0), `kokoro-onnx` (MIT), `sherpa-onnx` (Apache-2.0), Tauri 2 (MIT/Apache-2.0), and FastAPI (MIT).

---

## 4. Unresolved Risks & Operator Follow-Up

1. **Interactive Desktop Operator Checklist (10-minute manual sign-off):** Verify Bluetooth headset hot-swap, tray menu click, `Ctrl+Alt+R/P/S/N/M` global shortcuts, live Hex microphone dictation acoustic isolation, and Chrome/Edge sideload of `apps/browser-extension` in an interactive desktop session.
2. **ELENCHOS Runtime Provisioning:** Provision `ELENCHOS_RUNTIME_ROOT` (`gitleaks`, `semgrep`, `osv`, `report_validator`) and run `elenchos review --repo . --base main --head HEAD --scans-only` prior to merging into `main`.
3. **Inno Setup `.exe` Compilation:** Run `iscc /DAppVersion=0.1.0 packaging\windows\ajphone.iss` on a Windows build runner with Inno Setup 6 installed to emit `PHŌNĒ-Setup-0.1.0-x64.exe`.
4. **Remote Repository Base Branch:** `origin` (`https://github.com/AudioJones-Dev/aj-phone.git`) had zero branches prior to this push; `bootstrap/phone-foundation` is pushed without touching `main`. Create/initialize `main` under human review before opening/merging a PR into `main`.
