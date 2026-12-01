# PHŌNĒ — CLI Installation & PATH Reference (`WP-009`)

## Installed Location

Running `powershell -ExecutionPolicy Bypass -File .\packaging\windows\install-windows.ps1 -Action Install` (or `-Action Upgrade`) installs:
- **CLI Shim:** `%LOCALAPPDATA%\AJDigital\PHONE\bin\ajphone.cmd`
- **User PATH Entry:** Safely appends `%LOCALAPPDATA%\AJDigital\PHONE\bin` to `HKCU\Environment\Path` (deduplicated; preserves all unrelated PATH entries).

> **Terminal Restart Note:** Open a **new** PowerShell or Windows Terminal window after installation so Windows loads the updated `HKCU\Environment\Path`.

## Verified Commands (Fresh PowerShell Session)

```powershell
ajphone status
ajphone stop
ajphone stop --clear
ajphone mute
ajphone unmute
ajphone mode manual
ajphone mode focused --session <session_id>
ajphone sessions
ajphone subscribe <session_id>
ajphone unsubscribe <session_id>
ajphone queue
ajphone shutdown
ajphone doctor
```

## Absolute-Path Fallback (Zero PATH Dependency)

```powershell
& "$env:LOCALAPPDATA\AJDigital\PHONE\bin\ajphone.cmd" stop --clear
& "$env:LOCALAPPDATA\AJDigital\PHONE\bin\ajphone.cmd" shutdown
```

## Uninstall & Reversibility

Running `.\packaging\windows\install-windows.ps1 -Action Uninstall` cleanly removes `%LOCALAPPDATA%\AJDigital\PHONE\bin` from `HKCU\Environment\Path` and deletes the installed binaries without touching unrelated PATH entries or user config.
