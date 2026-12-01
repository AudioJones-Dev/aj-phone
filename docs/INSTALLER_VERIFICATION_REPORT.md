# PHŌNĒ — Windows Installer Verification Report (`Exit Gate`)

**Date:** `2026-12-01`  
**Host:** Windows 11 Home x64 (`10.0.26300`), PowerShell 5.1, WebView2 `158.0.4370.45`

---

## 1. Release Binary Artifact Audited

- **Path:** `apps/desktop/src-tauri/target/release/aj-phone-desktop.exe` (excluded from git by `.gitignore`)
- **Size:** `11.12 MB` (compiled in Rust `release` profile with AJDS 0.1.0 `apps/desktop/dist` embedded)
- **SHA-256:** `EC3EE800ED352AD0556180E28CD66AE072338C61F7EB9F8D6B6E13C5DCDE718C`
- **Live Launch Smoke Check:** Spawned cleanly (`RELEASE_EXE_ALIVE=True`), main process working set **`37.69 MB`**, clean termination.

---

## 2. Sandbox End-to-End Lifecycle Verification (`packaging/windows/install-windows.ps1`)

Tested in a clean isolated sandbox (`LOCALAPPDATA` / `APPDATA` redirected to `%TEMP%\phone-installer-test-*`, leaving real user Start Menu & `%APPDATA%\aj-phone` untouched):

| Lifecycle Action | Result | Observed Evidence |
|---|---|---|
| **Install** (`-Action Install`) | **PASSED** | Installed `aj-phone-desktop.exe` + `THIRD_PARTY_NOTICES.md` into `Local\AJDigital\PHONE`, created Start Menu `PHONE.lnk` (`desktop=True`, `shortcut=True`, `pairing=True`). |
| **Defect Found & Fixed During Test** | **FIXED** | Initial run revealed Windows PowerShell 5.1 mis-encoded UTF-8 `PHŌNĒ.lnk` without BOM (`shortcut=False`). Fixed filename to ASCII `PHONE.lnk` (`ajphone.iss` output filename also normalized to `PHONE-Setup-0.1.0-x64`) and re-verified `shortcut=True`. |
| **Upgrade** (`-Action Upgrade`) | **PASSED** | Replaced binary cleanly while preserving `local-pairing.json` (`PAIRING_PRESERVED_ON_UPGRADE=True`) and cached models directory. |
| **Recover** (`-Action Recover`) | **PASSED** | Rotated stale `local-pairing.json` to timestamped `.bak` (`RECOVER_BACKUP_CREATED=1`) for clean runtime token regeneration. |
| **Uninstall** (`-Action Uninstall`) | **PASSED** | Removed `Local\AJDigital\PHONE` and `PHONE.lnk` cleanly (`desktop=False`, `shortcut=False`) while preserving user config unless `-PurgeModels` is passed. |

---

## 3. Inno Setup 6 `.exe` Candidate (`packaging/windows/ajphone.iss`)

- **Script Status:** Authored & audited (per-user `{localappdata}\AJDigital\PHONE`, zero UAC elevation required, `CloseApplications=yes`, `HKCU` optional autostart, clean uninstall).
- **Compilation Status (`BLK-005`):** **`Blocked` on host** — `iscc.exe` (Inno Setup 6) is not installed on the current workstation. Run `iscc /DAppVersion=0.1.0 packaging\windows\ajphone.iss` on a Windows build runner with Inno Setup 6 to generate and verify `dist\installers\PHONE-Setup-0.1.0-x64.exe`.
- **Private Operational Readiness:** Fully unblocked via `packaging/windows/install-windows.ps1 -Action Install`.
- **Public Binary Distribution Readiness:** Blocked on `BLK-001` (ELENCHOS), `BLK-002` (ADR-003 GPL-3.0 G2P resolution), `BLK-003` (operator sign-off), and `BLK-005` (`iscc.exe` build).
