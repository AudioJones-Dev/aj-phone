# PHŌNĒ — Release Blocker Register (`Decisions 002, 005, 006, 010`)

**Last Updated:** `2026-12-01`  
**Release Candidate:** `v0.1.0-alpha.1` (Private Alpha Eligible; **NOT** Public Distribution Eligible)

---

## Readiness Distinction (Mandatory)

| Gate | Status | Rationale |
|---|---|---|
| **Private Local Operational Testing (Workstation)** | **Ready for Human Operator Testing** | Local speech runtime, Kokoro-82M INT8 (`506.9–675.8 ms` warm E2E TTFA), Tauri 2 release binary (`11.12 MB`), and 49/49 automated tests pass. |
| **Public / Closed-Source Binary Distribution (`v0.1.0`)** | **BLOCKED (4 Open Blockers)** | Blocked by ELENCHOS readiness, GPL-3.0 runtime phonemizer resolution, interactive operator sign-off, and GitHub `main` governance initialization. |

---

## Active Release Blockers

| ID | Blocker | Severity | Owner / System | Blocks Private Use? | Blocks Public Release? | Concrete Exit Criterion |
|---|---|---|---|---|---|---|
| **INCIDENT-001** | **P0 Operational Control, Session Isolation & Resource Consumption** (automated remediation, soak test, desktop custom-protocol, CLI PATH & MV3 bundle complete; **human acceptance pending**) | **P0 — Critical** | **PHŌNĒ** / **Human Operator** | **Contained** (manual restart pending approval) | **Yes** | Complete all 18 checks in `docs/incidents/INCIDENT-001_ACCEPTANCE.md` after controlled Manual-mode restart. |
| **BLK-001** | **ELENCHOS Independent Assurance Runtime Unavailable** (`ready: false`, missing `runtime` scanners & `report_validator`) | **P0 — Critical** | **ELENCHOS** (`AudioJones-Dev/elenchos`) / Ecosystem | No | **Yes** | Provision `ELENCHOS_RUNTIME_ROOT` (`gitleaks`, `semgrep`, `osv-scanner`, `report_validator`), confirm `elenchos status --scans-only` exits `0`, and complete clean `elenchos review` on `aj-phone`. Handoff: `docs/handoffs/ELENCHOS_READINESS_HANDOFF.md`. |
| **BLK-002** | **GPL-3.0 Transitive Runtime Dependencies (`phonemizer 3.6.0` + `espeakng-loader 0.2.4`)** | **P0 — Critical** | **PHŌNĒ** (`ADR-003`) / Owner | No *(personal local use)* | **Yes** *(closed-source binary distribution)* | Either replace GPL-3.0 G2P with Apache-2.0 Misaki/alternative (passing quality/perf benchmarks) OR ratify publishing `services/speech-runtime` under GPL-3.0-compatible terms as a separate process. Analysis: `docs/LICENSING_DECISION.md`. |
| **BLK-003** | **Interactive Windows Operator Sign-Off Pending** (Bluetooth, tray, global shortcuts, `Ctrl+Alt+R`, live Hex mic dictation, opt-in Claude/Codex hooks, Chrome/Edge extension sideload) | **P0 — High** | **Human Operator** / **PHŌNĒ** | In Progress | **Yes** | Complete all 12 items in `docs/OPERATOR_TEST_CHECKLIST.md` with observed pass/fail notes. |
| **BLK-004** | **GitHub `main` Branch Initialization & Reviewed PR Baseline** (`origin` currently has only `bootstrap/phone-foundation`) | **P1 — High** | **Owner** / GitHub Governance | No | **Yes** | Execute `docs/GITHUB_RELEASE_PLAN.md`: initialize minimal governance `main`, enable branch protection, run independent ELENCHOS + human PR review of `bootstrap/phone-foundation -> main`. |
| **BLK-005** | **Inno Setup `.exe` Compiler (`iscc.exe`) Not Provisioned on Host** | **P1 — Medium** | **PHŌNĒ** / CI Runner | No *(PowerShell installer works)* | **Yes** *(for `.exe` Setup installer)* | Run `iscc /DAppVersion=0.1.0 packaging\windows\ajphone.iss` on runner with Inno Setup 6 and verify install/upgrade/uninstall of emitted `PHŌNĒ-Setup-0.1.0-x64.exe`. |
| **BLK-006** | **Codex Desktop Automatic Capture Unverified** | **P2 — Medium** | **PHŌNĒ** | No *(CLI pipe & `Ctrl+Alt+R` work)* | No *(if documented as deferred)* | Validate Codex `26.1120` `~/.codex/hooks.json` `Stop` hook live or keep explicitly documented as deferred (`docs/CODEX_INTEGRATION_ASSESSMENT.md`). |
| **BLK-007** | **ONTOS `ontos:event` Remains `proposed` (`v0.2.0` consumer alignment pending Wave 1)** | **P2 — Medium** | **ONTOS** / **PHŌNĒ** | No | No *(pinned `v0.1.0` compatible)* | Reconcile pinned `@ajdigital/ontos-contracts` (`v0.2.0`) via ONTOS Wave 1 adoption after `main` merge (`docs/ONTOS_COMPATIBILITY_REPORT.md`). |
| **BLK-008** | **Android SDK/NDK & macOS Xcode Unavailable for Native Mobile Builds** | **P2 — Deferred** | **PHŌNĒ Mobile** (`Decision 011`) | No | No *(explicitly deferred past Windows v0.1.0)* | Deferred until Windows bidirectional loop is operator-verified. |
