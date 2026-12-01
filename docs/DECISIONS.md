# PHŌNĒ Architectural Decisions Log

| ID | Date | Title | Status | Summary |
|---|---|---|---|---|
| [ADR-001](adr/ADR-001-UI-FRAMEWORK.md) | 2026-12-01 | Desktop UI Framework & Interchangeable Shell | Accepted | Start with React + TypeScript + Vite (`apps/desktop`) with Tauri 2 native Windows shell planned for Phase 3; keep speech core UI-agnostic so a native Rune shell remains viable in Phase 9+. |
| [ADR-002](adr/ADR-002-SPEECH-CORE-BOUNDARY.md) | 2026-12-01 | Speech Core Boundary & Protocol Invariant | Accepted | All consumers (desktop UI, browser extension, CLI, MCP, SDKs) talk to one authenticated loopback HTTP/WebSocket gateway (`127.0.0.1:7865`) using versioned `schema_version = "1.0"` contracts. |
| [ADR-003](adr/ADR-003-SPEECH-RUNTIME.md) | 2026-12-01 | Speech Runtime & Kokoro-82M Inference | Accepted | Shared local Python/uv FastAPI service using `kokoro-onnx` + ONNX Runtime CPU INT8 (verified 315 ms warm latency, 31.5 ms cancel, 258 MB RSS) with process isolation for GPL-3.0 G2P (`espeakng-loader`) until Apache-2.0 Misaki G2P replaces it. |
| [ADR-004](adr/ADR-004-MOBILE-CROSS-DEVICE.md) | 2026-12-01 | Mobile & Cross-Device Architecture | Accepted | Extend PHŌNĒ to Android/iOS via React Native + Expo Dev Builds, `sherpa-onnx` (Apache-2.0) Kokoro + OS TTS fallback, Android Media3, iOS AVFoundation, optional Clerk/APNs/FCM for Mode 3, and unified cross-device routing/dedup over the existing speech core. |
| DEC-004 | 2026-12-01 | Windows Storage Layout | Accepted | Follow Hex's verified split: roaming user config/profiles in `%APPDATA%\aj-phone`, machine-local models/logs in `%LOCALAPPDATA%\aj-phone` (never committed to git). |
| DEC-005 | 2026-12-01 | Hex Bidirectional Coordination | Accepted | Keep Hex and PHŌNĒ independent; use Hex's official documented `%APPDATA%\hex\local-api.json` + `POST /control` `status` query (`capture.state`, `meeting.state`) in Cooperative mode only while PHŌNĒ is speaking. |
| DEC-006 | 2026-12-01 | Global Shortcut Defaults | Accepted | Verified `Ctrl+Alt+R/P/S/N/M` free of collisions on Windows 11 and non-overlapping with Hex (`Left Alt`, `Ctrl+Alt+V`). All bindings remain user-editable. |

---

## Owner Ratification Decisions (`2026-12-01` — Operational Qualification Wave)

| Decision | Topic | Status | Summary & Binding Constraints |
|---|---|---|---|
| **Decision 001** | Desktop Framework | **Ratified** | Accept **Tauri 2** (`apps/desktop`) as production desktop framework for PHŌNĒ `v0.1.0`. Preserve `prototypes/rune-desktop/` and `docs/research/RUNE_PROTOTYPE_EVALUATION.md`; defer production Rune migration until Rune stabilizes native tray/shortcut primitives and removes 9 workspace `[patch.crates-io]` overrides. |
| **Decision 002** | Feature Freeze (`v0.1.0-rc`) | **Active** | Temporary feature freeze established. Focus strictly on operational usability, live runtime integration, reliability, security, licensing, installation, and independent verification. |
| **Decision 003** | Private Operational Testing | **Active** | Reproducible 12-item operator checklist authored (`docs/OPERATOR_TEST_CHECKLIST.md`). Automated checks never conflated with human verification. Explicit owner approval required before mutating global harness files (`~/.claude/settings.json`, `~/.codex/hooks.json`) or Chrome/Edge registry keys. |
| **Decision 004** | Codex Desktop Integration | **Ratified (Investigating)** | Codex CLI JSONL pipe verified (`ajphone ingest codex-jsonl`); automatic capture from existing Codex Desktop sessions remains deferred pending opt-in live test of newly discovered Codex `26.1120` `~/.codex/hooks.json` `Stop` hook (`docs/CODEX_INTEGRATION_ASSESSMENT.md`); manual `Ctrl+Alt+R` fallback provided. |
| **Decision 005** | Independent Assurance (ELENCHOS) | **Ratified (Blocked `BLK-001`)** | Registered as ecosystem P0 blocker (`docs/RELEASE_BLOCKERS.md`) with reproducible handoff (`docs/handoffs/ELENCHOS_READINESS_HANDOFF.md`). Internal secret scan explicitly not treated as a substitute for ELENCHOS. |
| **Decision 006** | Runtime Licensing (`ADR-003`) | **Ratified (Blocked `BLK-002`)** | Full 45-package runtime audit & Misaki Apache-2.0 evaluation documented (`docs/LICENSING_DECISION.md`). Resolve GPL-3.0 `phonemizer`/`espeakng-loader` before any closed-source binary distribution. |
| **Decision 007** | ONTOS Alignment | **Ratified** | Reconciled against `AudioJones-Dev/ontos` `v0.2.0` (`d822865`, `docs/ONTOS_COMPATIBILITY_REPORT.md`). Zero independent schema redefinition; Wave 1 consumer adoption queued after `main` merge. |
| **Decision 008** | AgentOps Registration | **Ratified** | Registered as independently deployable communication service (`docs/ecosystem/AGENTOPS_REGISTRATION.json` & `.md`) with explicit blockers, evidence refs, and read-only-first boundaries. |
| **Decision 009** | ATLAS Integration | **Ratified** | Standalone desktop preserved; status, queue, voice config, and authorized playback controls exposed over reusable loopback OpenAPI contracts without duplicating speech runtime. |
| **Decision 010** | GitHub Release Governance | **Ratified** | Safe `main` baseline initialization & independent PR review procedure documented (`docs/GITHUB_RELEASE_PLAN.md`). Never force-push or initialize `main` directly from unreviewed feature branch. |
| **Decision 011** | Mobile Companion Scope | **Ratified (Deferred)** | Preserve `apps/mobile` core (`4/4` tests) and cross-device contracts; defer native Android/iOS builds until Windows bidirectional loop is operator-verified. |
