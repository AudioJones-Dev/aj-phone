# Ecosystem Handoff — Restore ELENCHOS Independent Assurance Runtime (`Decision 005`)

**Target Repository:** `https://github.com/AudioJones-Dev/elenchos.git`  
**Local Checkout Inspected:** `C:\Users\AJDigital\Documents\GitHub\Elenchos AI`  
**Blocking Impact:** Blocks independent release qualification (`BLK-001`) for **PHŌNĒ (`aj-phone`)** and all downstream AJ Digital repositories requiring deterministic pre-merge scanner assurance.  
**Date:** `2026-12-01`

---

## 1. Reproducible Diagnostic Evidence

Executed on Windows 11 x64 (`10.0.26300`), Python `3.13.15`:

```powershell
python -B "C:\Users\AJDigital\Documents\GitHub\Elenchos AI\elenchos.py" status --scans-only --format json
```

**Observed Output (Exit Code `1`):**
```json
{
  "tool_version": "0.2.0",
  "mode": "scans_only",
  "ready": false,
  "checks": {
    "git": "ready",
    "runtime": "missing",
    "report_validator": "missing"
  }
}
```

**Important Integrity Note:** PHŌNĒ ran an internal regex secret & binary-artifact scan across 144 files (`0` hits) as basic hygiene, and explicitly does **not** represent that script as a substitute for independent ELENCHOS assurance (Gitleaks + Semgrep + OSV + JSON Schema validated report).

---

## 2. Missing Components Identified (Per `Elenchos AI/docs/INTEGRATIONS.md`)

1. **`ELENCHOS_RUNTIME_ROOT` directory & `runtime.toml`** (currently unset / unprovisioned):
   - `tools/gitleaks.exe` — deterministic secret scanner
   - `.semgrep-venv/Scripts/semgrep.exe` — static analysis scanner (verified via real 1-line offline scan per ELENCHOS spec)
   - `config/semgrep-default.yaml` — offline Semgrep ruleset
   - `tools/osv-scanner.exe` — lockfile vulnerability scanner (`pnpm-lock.yaml`, `uv.lock` / `requirements.txt`)
   - `downloads/osv-db` — offline OSV advisory snapshot
2. **Report Validator (`report_validator: "missing"`):**
   - Python JSON Schema validator package (`jsonschema`) must be installed in the dedicated ELENCHOS Python environment (`python -m pip install .` from `Elenchos AI` checkout) so `elenchos validate <report.json> --format json` succeeds.
3. **Optional Local AI Review Runtime (for post-scan advisory review only):**
   - `.pr-venv/Scripts/python.exe` (PR-Agent) + `downloads/tiktoken` cache + local loopback Ollama (`11434` / `11435`, cloud inference disabled, `qwen3.5:9b`).

---

## 3. Acceptance Criteria to Clear `BLK-001`

1. Provision `ELENCHOS_RUNTIME_ROOT` in an operator-managed local directory outside repo worktrees.
2. Confirm scanner-only readiness exits `0`:
   ```powershell
   $env:ELENCHOS_RUNTIME_ROOT = '<trusted-runtime-dir>'
   elenchos status --scans-only --format json
   # Expected: "ready": true, all checks "ready"
   ```
3. Run independent scanner-only review against `aj-phone` once `main` baseline exists:
   ```powershell
   elenchos review --repo C:\Users\AJDigital\Documents\GitHub\aj-phone --base <main-sha> --head <head-sha> --scans-only --lock pnpm-lock.yaml --format json
   elenchos validate <report_path> --format json
   ```
4. Attach validated `report.json` path & SHA-256 to `aj-phone` PR and update `BLK-001` in `docs/RELEASE_BLOCKERS.md` + AgentOps registration.
