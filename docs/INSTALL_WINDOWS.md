# PHŌNĒ — Windows 11 Installation, Upgrade, Uninstall & Recovery

**Version:** `0.1.0`  
**Target OS:** Windows 11 x64 (WebView2 runtime required; preinstalled on Windows 11)  
**Install Scope:** Per-user (`%LOCALAPPDATA%\AJDigital\PHONE`), zero administrator / UAC elevation required.

---

## 1. Prerequisites

- Windows 11 x64 with Microsoft Edge WebView2 Runtime (built-in)
- Python 3.11+ & `uv` (`services/speech-runtime`)
- Optional: Inno Setup 6 (`iscc.exe`) to compile `packaging/windows/ajphone.iss` into a single `PHŌNĒ-Setup-0.1.0-x64.exe` installer

---

## 2. Install

### Option A — PowerShell Per-User Installer (Works Immediately Without Inno Setup)

```powershell
# 1. Build release binary (or use prebuilt release artifact)
Push-Location apps\desktop\src-tauri
cargo build --release
Pop-Location

# 2. Install per-user desktop shell, Start Menu shortcut (PHONE.lnk), and CLI shim (%LOCALAPPDATA%\AJDigital\PHONE\bin\ajphone.cmd added to user PATH)
powershell -ExecutionPolicy Bypass -File .\packaging\windows\install-windows.ps1 -Action Install

# 3. Open a fresh PowerShell window and verify CLI discovery (starts in Manual mode — silent by default)
ajphone --help
ajphone serve
```

### Option B — Inno Setup 6 Single-File `.exe` Installer Candidate

```powershell
iscc /DAppVersion=0.1.0 packaging\windows\ajphone.iss
# Output: dist\installers\PHŌNĒ-Setup-0.1.0-x64.exe
```

*(Note: `iscc.exe` is not preinstalled on the current validation host, so `.exe` compilation is validated as a candidate script pending CI/workstation Inno Setup provisioning.)*

---

## 3. Upgrade

```powershell
powershell -ExecutionPolicy Bypass -File .\packaging\windows\install-windows.ps1 -Action Upgrade
```
- Stops any running `aj-phone-desktop.exe` cleanly.
- Replaces binaries in `%LOCALAPPDATA%\AJDigital\PHONE`.
- **Preserves** `%APPDATA%\aj-phone\local-pairing.json` and `%LOCALAPPDATA%\aj-phone\models\kokoro-v1.0\` (no model re-download required).

---

## 4. Uninstall

```powershell
# Standard uninstall (preserves user config & cached Kokoro weights)
powershell -ExecutionPolicy Bypass -File .\packaging\windows\install-windows.ps1 -Action Uninstall

# Full purge including cached model weights (~115 MB)
powershell -ExecutionPolicy Bypass -File .\packaging\windows\install-windows.ps1 -Action Uninstall -PurgeModels
```

---

## 5. Runtime Recovery Procedures

| Failure Mode | Recovery Action |
|---|---|
| **Token mismatch / HTTP 401 in desktop shell** | Run `.\packaging\windows\install-windows.ps1 -Action Recover`, then restart `ajphone serve` to issue a fresh loopback token. |
| **Corrupted Kokoro-82M weights (SHA-256 mismatch)** | Delete `%LOCALAPPDATA%\aj-phone\models\kokoro-v1.0` and re-run `ajphone serve` (SHA-256 verified re-download). |
| **Port `127.0.0.1:7865` conflict** | Identify conflicting process with `Get-NetTCPConnection -LocalPort 7865`, or launch with `$env:PHONE_PORT=7866`. |
| **Audio device unplugged / Bluetooth reconnect** | `SoundDeviceAudioPlayer` automatically falls back to Windows default output; refresh device list via `GET /v1/audio/devices` or the **Audio** tab. |
| **Hex crashes mid-dictation** | `phone-hex-observer` detects disconnect within ~1s and automatically releases the Hex pause hold without reversing any manual user pause. |
