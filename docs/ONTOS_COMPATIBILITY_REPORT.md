# PHŌNĒ — ONTOS Compatibility & Reconciliation Report (`Decision 007`)

**Date:** `2026-12-01`  
**ONTOS Repository Inspected:** `C:\Users\AJDigital\Documents\GitHub\ontos` (`https://github.com/AudioJones-Dev/ontos.git`)  
**Previous Pinned Reference:** `788975274763e44c945606475f2dde0eaaa27b14` (`v0.1.0` / Wave 3 packet)  
**Latest Upstream Tag & HEAD Inspected:** **`v0.2.0`** (`d822865` — `Merge pull request #7 from AudioJones-Dev/feat/ratify-v0.2-decisions-and-handoffs`)

---

## 1. Reconciliation Findings (`7889752` -> `v0.2.0` / `d822865`)

Inspecting `git diff --stat 7889752..HEAD` in `ontos` confirmed **zero breaking schema changes** to `ontos:event` or `ontos:principal` between `7889752` and `v0.2.0` (`d822865`):
- Changes in `v0.2.0` were strictly governance ratifications (`OWNER_RATIFICATION_RECORD_V0.2.md`, `ADR-012` Option A Qdrant Cloud, `registry/infrastructure-references.yaml`, and 3 handoffs for Neon/Supabase, Obsidian, and THEMELION).
- **ONTOS Decision 007 (`Active Repository Protection`):** ONTOS explicitly ratified keeping `aj-phone` registered as a **pending consumer** without externally mutating active worktrees.
- **ONTOS `CROSS_REPOSITORY_ADOPTION.md` (`Wave 1`):** Lists `aj-phone` (after pushing local branch) as a **Wave 1** consumer target to pin `@ajdigital/ontos-contracts` and validate event envelopes in CI.
- **ONTOS `fixtures/valid/consumer-manifest.json`:** Already registers:
  ```json
  {
    "ontos": {
      "application_id": "aj-phone",
      "version": "0.1.0",
      "domains": ["integration"],
      "owned_entities": [],
      "consumed_entities": ["ontos:event", "ontos:principal"],
      "compatibility_policy": "pinned"
    }
  }
  ```

---

## 2. Current PHŌNĒ Compatibility Boundary

| Entity / Contract | Upstream ONTOS Status | PHŌNĒ Handling | Boundary Guarantee |
|---|---|---|---|
| `ontos:event` (`CloudEvents 1.0`) | `v0.1.0` (`status: proposed`, unchanged in `v0.2.0`) | Consumed by `adapt_ecosystem_event()` (`services/speech-runtime/src/phone_runtime/adapters.py`) and `ajphone ingest ontos`. | Validates `specversion: "1.0"`, `id`, `source` URN, `type` reverse-DNS, `classification`, `data`. Suppresses `classification == "restricted"` by default. Does **not** redefine canonical ONTOS semantics. |
| `ontos:principal` | `v0.1.0` (`status: proposed`, unchanged in `v0.2.0`) | Referenced in `docs/ecosystem/SERVICE_MANIFEST.json` for caller/actor attribution. | PHŌNĒ treats principal metadata as informational attribution only; authorization remains in governing services (KYVERNA / ARO / Clerk). |
| `speech-event.v1.json` | PHŌNĒ-local operational contract (`v1.0`) | Canonical internal TTS event contract (`packages/event-contracts`). | Maps cleanly from `ontos:event` via adapter layer without polluting ONTOS with TTS-specific fields. |

---

## 3. Coordinated Upgrade Path (Zero Independent Redefinition)

1. Retain pinned `v0.1.0` / `v0.2.0`-compatible adapter mapping during the `v0.1.0-alpha.1` feature freeze.
2. After `aj-phone`'s `main` baseline is initialized and reviewed (`Decision 010`), execute ONTOS **Wave 1** adoption in an isolated PR:
   - Pin `@ajdigital/ontos-contracts` (at the approved ONTOS release tag) in `packages/event-contracts`.
   - Validate `docs/ecosystem/SERVICE_MANIFEST.json` against the official ONTOS consumer manifest schema in CI.
   - Coordinate any schema version bump strictly through the approved ONTOS governance process.
