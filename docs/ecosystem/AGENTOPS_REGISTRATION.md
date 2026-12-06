# PHŌNĒ — AgentOps Registration & ATLAS Integration Contract (`Decisions 008 & 009`)

**Date:** `2026-12-01`  
**Canonical Machine Record:** `docs/ecosystem/AGENTOPS_REGISTRATION.json`  
**Target Ecosystem Consumers:**
- **AgentOps** (`https://github.com/AudioJones-Dev/agentops.git`) — Operational custody, release readiness visibility, and blocker tracking.
- **ATLAS** (`https://github.com/AudioJones-Dev/ATLAS.git`) — Unified operator cockpit consuming PHŌNĒ status, queue, voice configuration, and authorized playback controls.

---

## 1. Alignment With AgentOps Principles (`agentops/PRODUCT.md`)

1. **Unknown is visible and distinct from zero:** Interactive operator items (`BLK-003`) and ELENCHOS assurance (`BLK-001`) are explicitly classified as `pending` / `blocked` — never reported as zero findings or passed.
2. **Ownership, runtime activity, and authorization are separate:** PHŌNĒ owns speech synthesis/queueing; KYVERNA/ARO own approvals; ELENCHOS owns independent assurance; AgentOps owns custody & blocker visibility.
3. **Every important state carries source & freshness:** All metrics and readiness flags cite exact timestamps, commit SHAs, and evidence paths.
4. **Read-only first:** AgentOps reads `AGENTOPS_REGISTRATION.json`, `GET /health`, and `GET /v1/status` without assuming global hook installation or implied cross-service enforcement.
5. **No external repo mutation without owner approval:** This registration packet is authored inside `aj-phone` and ready for ingestion into `AudioJones-Dev/agentops` once approved (per ONTOS/AgentOps pre-modification safeguards).

---

## 2. ATLAS Reusable API Integration Boundary (`Decision 009`)

- **Standalone Desktop Preserved:** `apps/desktop` (Tauri 2) remains PHŌNĒ's standalone desktop control center and floating HUD.
- **Zero Runtime Duplication:** ATLAS must **never** bundle Kokoro-82M, ONNX Runtime, or duplicate speech queueing inside ATLAS.
- **Reusable Loopback Contract (`packages/event-contracts/openapi.json`):**
  - **Status & Telemetry:** `GET /health`, `GET /v1/status`, `WS /v1/events`
  - **Queue Inspection (privacy-preserving metadata only):** `GET /v1/queue`, `DELETE /v1/queue`
  - **Voice & Audio Config:** `GET /v1/voices`, `GET /v1/audio/devices`, `POST /v1/playback/settings`
  - **Authorized Playback Controls:** `POST /v1/speak`, `POST /v1/playback/{pause,resume,stop,skip}`
  - **Auth Requirement:** ATLAS authenticates via scoped bearer token (`POST /v1/devices/register` or local pairing token) and strictly loopback/encrypted transport; PHŌNĒ rejects unauthorized browser origins with `HTTP 403`.
