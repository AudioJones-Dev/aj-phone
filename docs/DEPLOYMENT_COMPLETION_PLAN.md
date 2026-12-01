# PHŌNĒ — Deployment Completion Plan

**Version:** `0.1.0-alpha.1` (Standing Scope Control Baseline)  
**Last Updated:** `2026-12-01`  
**Repository:** `https://github.com/AudioJones-Dev/aj-phone.git`  
**Active Branch:** `bootstrap/phone-foundation`  
**Review PR:** `#1` (`pr/phone-foundation-v0.1` -> `main`, **HOLD — NOT MERGED**)  
**Proposed Ecosystem Identity:** `phone.ajdigital.app` (`status: proposed`, `exposure_classification: local_only` per ONTOS `ADR-019` / `ontos@af1c3f8`)  
**Current Phase:** **Phase 8 — Human Acceptance** (Live in Manual mode, awaiting interactive human operator evidence)

---

## 1. Governing Invariants & Scope Freeze

All phases in this plan operate under the following non-negotiable constraints:

1. **Containment preserved (`INCIDENT-001`):** Runtime remains in **Manual mode** (`listening_mode: "manual"`, `automatic_reading: false`, broadcast OFF, zero session subscriptions, empty queue) until Phase 8 human acceptance passes.
2. **Loopback-only speech runtime:** `services/speech-runtime` MUST remain strictly bound to `127.0.0.1:7865`. Port `7865` is never exposed publicly, even under the proposed `phone.ajdigital.app` ONTOS service identity (`exposure_classification: local_only`).
3. **Local-first architecture (`ADR-002`):** Speech synthesis, admission control, queue scheduling, secret redaction, and playback remain 100% local and deterministic with zero extra LLM calls.
4. **Honest evidence rule:** Never mark any human acceptance check `Passed` without actual operator evidence recorded in `docs/incidents/INCIDENT-001_ACCEPTANCE.md` (`Passed` | `Failed` | `Blocked` | `Not Tested`).
5. **Active governance holds:** Maintain **PR #1** (do not merge into `main`) and the **AgentOps incident hold** (`50cb0e96-87d8-4e72-b0c4-ff803da3396b`) until acceptance gates are satisfied.
6. **Strict scope freeze (`v0.1.0-alpha.1`):** Do **NOT** begin mobile development, Rune migration, cloud speech hosting, or unrelated feature expansion.
7. **Bounded execution:** Use `NEXT` (`~/.gemini/config/skills/next/SKILL.md`) for single-unit bounded execution against this roadmap, respecting separate authority for remote pushes, PR merges, and external repository mutations.

---

## 2. Deployment Completion Roadmap (Phases 0–16)

| Phase | Deliverable | Status (`STATUS.md` Aligned) | Evidence / Blocking Gate |
|---:|---|---|---|
| **0** | Architecture and repository foundation | **Verified** | `AGENTS.md`, `ADR-001`..`004`, `PRD.md`, `SPEC.md`, `ARCHITECTURE.md`, `SECURITY.md`, 7-stage `ajphone check` gate. |
| **1** | Local Kokoro speech engine | **Verified** | `services/speech-runtime/src/phone_runtime/engine.py` (`kokoro-v1.0-int8`, 54 voices, SHA-256 verified, bounded ONNX session). |
| **2** | REST, CLI and SDK interfaces | **Verified** | `127.0.0.1:7865/v1/*`, WebSocket stream, `ajphone` CLI (`PATH` shim installed), `@ajdigital/phone-sdk`, Python `ajphone` SDK, local MCP server. |
| **3** | Standalone desktop application | **Implemented / Tested** | Tauri 2 release binary (`11.24 MB`, `custom-protocol` embedded frontend, centered Control Center & Floating HUD, upgraded System Tray). |
| **4** | Windows installation | **Tested** | `packaging/windows/install-windows.ps1` + Start Menu `PHONE.lnk` + user `PATH` CLI shim; Inno Setup `.exe` blocked on `iscc.exe` (`BLK-005`). |
| **5** | Claude Code and Codex integration | **Implemented / Tested** | Opt-in Stop hooks installed (`~/.claude/settings.json`, `~/.codex/hooks.json`, backed up) with `--hook-safe` fail-open and internal/subagent suppression. |
| **6** | Speech admission and session isolation | **Tested** | `SpeechAdmissionController` (`admission.py`) + 28 runtime tests passing (`manual`/`focused`/`subscribed` modes, silence-by-default). |
| **7** | Emergency playback controls | **Tested** | Master Mute (`0` backlog), Stop & Clear (`1.38 ms`), runtime shutdown (`POST /v1/runtime/shutdown`), CLI & Tray controls passing automated tests. |
| **8** | **Human acceptance** | **Current Phase (Pending Operator Evidence)** | **Stage A (Human Control)** + **Stage B (Single-Session Isolation)** in `docs/incidents/INCIDENT-001_ACCEPTANCE.md` (18 items). |
| **9** | Hex bidirectional voice integration | **Tested (Pending Live Acoustic Acceptance)** | Hex `3.5.2` loopback discovery & state-machine unit tests passed; live mic dictation pause/resume & manual-stop respect pending operator evidence (Items 14–15). |
| **10** | Chrome and Edge integration | **Tested (Live Sideload Pending)** | MV3 bundle built (`apps/browser-extension/dist/`) and native host registered (`HKCU` Chrome & Edge, live stdio verified); live browser sideload & tab capture test pending. |
| **11** | Resource and latency qualification | **Tested (Partial — Sustained Run Pending)** | Short soak test verified (`209.79 -> 225.16 -> 217.98 MB` RSS, flat private commit `793.89 -> 798.89 MB`, 3–4 threads); sustained multi-hour workstation stability & warm latency review pending. |
| **12** | AgentOps and ATLAS integration | **Implemented (Partial)** | Registered in local AgentOps `registry.sqlite` (`project: aj-phone`, active incident hold `50cb0e96-87d8-4e72-b0c4-ff803da3396b`) and `docs/ecosystem/AGENTOPS_REGISTRATION.json`; clear hold post-Phase 8 and complete live ATLAS adapter handoff. |
| **13** | ONTOS contract compliance | **Implemented (Requires Verification)** | Reconciled with `ontos@af1c3f8` (`ADR-019`); `phone.ajdigital.app` recorded as `proposed` (`local_only`) in `ontos/registry/service-discovery.yaml` and mirrored in `docs/ecosystem/SERVICE_MANIFEST.json`. Wave 1 CI validation (`@ajdigital/ontos-contracts`) pending post-`main` merge (`BLK-007`). |
| **14** | ELENCHOS independent assurance | **Blocked (`BLK-001`)** | `Elenchos AI v0.2.0` reports `ready: false` (`runtime` scanners & `report_validator` missing). Handoff published at `docs/handoffs/ELENCHOS_READINESS_HANDOFF.md`. |
| **15** | Licensing and distribution qualification | **Blocked (`BLK-002`, `BLK-005`)** | Replace GPL-3.0 `phonemizer`/`espeakng-loader` with Apache-2.0 Misaki (or ratify GPL-compatible runtime distribution per `docs/LICENSING_DECISION.md`) and build signed/verified Inno Setup `.exe`. |
| **16** | Stable production release | **Proposed / Pending** | Merge reviewed **PR #1** into `main` (owner approval), lift AgentOps hold, pass ELENCHOS assurance, tag `v0.1.0` per `docs/GITHUB_RELEASE_PLAN.md`. |

---

## 3. Ordered Priority Sequence & Concrete Exit Criteria

Execution strictly follows the standing priority sequence. No downstream phase may bypass an open upstream acceptance gate.

| Priority | Qualification Track | Maps to Phase | Concrete Exit Criterion |
|---:|---|---:|---|
| **1** | **Human control acceptance** | Phase 8 (Stage A) | Operator verifies desktop visibility, Manual mode silence, Bluetooth device routing, audible Speak test, Master Mute, Stop & Clear, unmute non-replay, System Tray, global hotkeys, and fresh PowerShell `ajphone` CLI (`INCIDENT-001_ACCEPTANCE.md` items 1–10, 17). |
| **2** | **Single-session isolation** | Phase 8 (Stage B) | Operator subscribes/focuses one active Codex session, confirms exactly one spoken response, verifies unrelated Codex/Claude/subagent sessions remain silent and visible as suppressed, and verifies independent Claude toggle (`INCIDENT-001_ACCEPTANCE.md` items 11–13, 16). |
| **3** | **Hex integration acceptance** | Phase 9 | Live spoken dictation through Hex `3.5.2` pauses PHŌNĒ immediately without acoustic feedback; ending dictation respects prior manual stop/mute (`INCIDENT-001_ACCEPTANCE.md` items 14–15). |
| **4** | **Sustained resource stability** | Phase 11 | Multi-hour active workstation session stays within bounded memory (~210–250 MB RSS, flat private commit), `<1%` idle CPU, bounded queue (`<=10` items / `<=120 s`), and acceptable warm synthesis latency (`INCIDENT-001_ACCEPTANCE.md` item 18). |
| **5** | **Chrome and Edge acceptance** | Phase 10 | Operator sideloads `apps/browser-extension/dist/` into Chrome/Edge, verifies native messaging handshake, explicit manual read-selection works, and automatic browser capture remains OFF by default per domain. |
| **6** | **AgentOps and ATLAS integration** | Phase 12 | Resolve AgentOps incident hold `50cb0e96-87d8-4e72-b0c4-ff803da3396b` after Stages 1–4 pass; verify read-only AgentOps active-session attribution and live ATLAS CloudEvents/HTTP adapter intake without bypassing admission policy. |
| **7** | **ONTOS compliance** | Phase 13 | Confirm `phone.ajdigital.app` (`status: proposed`, `exposure_classification: local_only`) consistency across `aj-phone` and `ontos` (`registry/service-discovery.yaml` + `registry/applications.yaml`); pin `@ajdigital/ontos-contracts` in CI during ONTOS Wave 1 adoption. |
| **8** | **ELENCHOS independent verification** | Phase 14 | Unblock `BLK-001` (`elenchos status --scans-only` returns `ready: true`), run independent `elenchos review` on `aj-phone`, and record zero critical/high unresolved findings. |
| **9** | **Licensing resolution** | Phase 15 | Resolve `BLK-002` (`ADR-003` / `docs/LICENSING_DECISION.md` — Apache-2.0 Misaki G2P or ratified GPL-3.0 sidecar boundary) and `BLK-005` (`iscc.exe` installer build verification). |
| **10** | **Stable release qualification** | Phase 16 | All P0/P1 blockers (`INCIDENT-001`, `BLK-001`..`BLK-005`) closed, `.\scripts\ajphone.ps1 check` green, owner approves merging **PR #1** into `main`, and `v0.1.0` release checklist completed. |

---

## 4. Proposed Ecosystem Service Identity (`phone.ajdigital.app`)

Per ONTOS `ADR-019` (`AudioJones-Dev/ontos@af1c3f8`, `registry/service-discovery.yaml`), PHŌNĒ's canonical namespace identity is recorded as a **proposed**, **local-only** application identity:

- **Application ID:** `aj-phone`
- **Canonical Subdomain:** `phone.ajdigital.app`
- **Registry Status:** `proposed` (`verification_status: unverified` pending Phases 8–13)
- **Deployment Environment / Hosting:** `local` / `local-workstation`
- **Exposure Classification:** `local_only` (`web_url: null`, `api_endpoint: null`, `health_endpoint: null`)
- **Runtime Loopback Endpoint (Private Host Only):** `http://127.0.0.1:7865` (**public binding prohibited**)
- **Authorization Requirement:** `local-host-only-no-public-exposure` (bearer pairing token in `%APPDATA%\aj-phone\local-pairing.json`)

> **Governance Note:** Upstream `AudioJones-Dev/ontos` already contains this `proposed` entry at `af1c3f8`. No external mutation to `ontos` is performed from this repository without separate owner authorization. Future promotion from `unverified` -> `verified` occurs strictly in Phase 13 after human acceptance and Wave 1 contract verification.

---

## 5. End-to-End Target Interaction Loop (North Star Acceptance)

```mermaid
flowchart LR
    U["You Speak"] --> H["Hex (Speech to Text)"]
    H -->|Recording pauses playback| P["PHŌNĒ Admission Policy"]
    H --> A["Selected AI Agent"]
    A --> R["Agent Response"]
    R --> P
    P -->|Authorized session| K["Kokoro Speech Synthesis"]
    P -->|Unrelated or internal| S["Silent (Suppressed)"]
    K --> B["Bluetooth Headset"]
    E["Emergency Controls (Mute / Stop & Clear / Shutdown)"] -.-> K
```

---

## 6. Out-of-Scope & Deferred Tracks (Explicitly Frozen)

- **Mobile Companion (`apps/mobile`):** Deferred until Windows `v0.1.0` bidirectional loop is operator-verified (`BLK-008`).
- **Rune Native Desktop Migration (`prototypes/rune-desktop`):** Deferred; Tauri 2 remains ratified for `v0.1.0` (`docs/research/RUNE_PROTOTYPE_EVALUATION.md`).
- **Cloud / Hosted TTS:** Prohibited under local-first `v0.1.0` architecture; no public exposure of port `7865`.
- **Unrelated Feature Expansion:** Frozen until Phase 16 completes.
