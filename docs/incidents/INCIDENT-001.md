# INCIDENT-001 — Operational Control, Session Isolation & Resource Consumption

**Incident ID:** `INCIDENT-001`  
**Severity:** `P0 — Operator Acceptance Failure`  
**Affected Service:** `aj-phone` (`PHŌNĒ v0.1.0-alpha.1`)  
**Date Opened:** `2026-12-01`  
**Containment Status:** **CONTAINED** (port `7865` stopped, zero PHŌNĒ processes running, zero auto-restart entries, Claude/Codex verified fail-open offline)  
**Remediation Status:** **Automated Remediation & Soak Verified — Awaiting Owner Authorization to Restart in Manual Mode for Human Operator Acceptance**

---

## Summary of Confirmed Operator Observations

| Obs ID | Observation | Confirmed Cause & Status |
|---|---|---|
| `OBS-001` | Audible speech produced on workstation | Confirmed working Kokoro-82M INT8 audio output |
| `OBS-002` | Continuous uncontrolled playback resembling multi-agent chatter | **Confirmed & Remediated:** `automatic_reading` defaulted to `True` with zero session subscription / audience admission policy; `task-764.log` recorded `15` live `POST /v1/speak 200 OK` calls during a ~21 min window. |
| `OBS-003` | Desktop Control Center inaccessible | **Confirmed & Remediated:** initial release build omitted Tauri `custom-protocol` (pointed to dev URL `5173`), fixed + visually verified via real Win32 screenshot (`phone-native-desktop-live.png`). |
| `OBS-004` | `ajphone stop` returned `CommandNotFoundException` | **Confirmed & Remediated:** installer omitted CLI shim & user PATH entry; now installs `%LOCALAPPDATA%\AJDigital\PHONE\bin\ajphone.cmd` + idempotent user PATH, verified from fresh PowerShell. |
| `OBS-005` | PID `72484` reached `935 MiB` working set, `1.84 GiB` private commit, `57.7 min` cumulative CPU | **Confirmed & Remediated:** unbounded ONNX Runtime CPU threads (all 20 cores) + default CPU memory arena (`enable_cpu_mem_arena=True`) + unbounded 50-item/full-length automatic queue. Soak test after fix: **`217.98 MB` RSS, `798.89 MB` private, `4` threads, zero unbounded growth**. |
| `OBS-006` | Closing desktop did not stop speech runtime; required killing PID `72484` | **Confirmed & Remediated:** Added `POST /v1/runtime/shutdown`, `ajphone shutdown`, `ajphone stop --clear`, tray **Stop & Clear** & **Shutdown Speech Runtime**, and persistent header **Master Mute** & **Stop & Clear**. |

## Linked Incident Documents

- Root Cause Analysis: `docs/incidents/INCIDENT-001_ROOT_CAUSE.md`
- Remediation Summary: `docs/incidents/INCIDENT-001_REMEDIATION.md`
- Human Acceptance Checklist: `docs/incidents/INCIDENT-001_ACCEPTANCE.md`
