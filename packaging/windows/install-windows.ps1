<#
.SYNOPSIS
    Per-user Windows 11 installer, upgrader, uninstaller, and recovery utility for PHŌNĒ.
.EXAMPLE
    .\packaging\windows\install-windows.ps1 -Action Status
    .\packaging\windows\install-windows.ps1 -Action Install
    .\packaging\windows\install-windows.ps1 -Action Upgrade
    .\packaging\windows\install-windows.ps1 -Action Recover
    .\packaging\windows\install-windows.ps1 -Action Uninstall [-PurgeModels]
#>
param(
    [Parameter(Mandatory = $false)]
    [ValidateSet("Install", "Upgrade", "Uninstall", "Recover", "Status")]
    [string]$Action = "Status",
    [switch]$PurgeModels
)

$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$InstallDir = Join-Path $env:LOCALAPPDATA "AJDigital\PHONE"
$ConfigDir = Join-Path $env:APPDATA "aj-phone"
$ModelDir = Join-Path $env:LOCALAPPDATA "aj-phone\models"
$ReleaseExe = Join-Path $RepoRoot "apps\desktop\src-tauri\target\release\aj-phone-desktop.exe"
$DebugExe = Join-Path $RepoRoot "apps\desktop\src-tauri\target\debug\aj-phone-desktop.exe"
$StartMenuLink = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\PHONE.lnk"

function Stop-PhoneProcesses {
    $procs = Get-Process -Name "aj-phone-desktop" -ErrorAction SilentlyContinue
    if ($procs) {
        $procs | Stop-Process -Force -ErrorAction SilentlyContinue
        Start-Sleep -Milliseconds 600
    }
}

function Show-Status {
    $installedExe = Join-Path $InstallDir "aj-phone-desktop.exe"
    $pairing = Join-Path $ConfigDir "local-pairing.json"
    $kokoro = Join-Path $ModelDir "kokoro-v1.0\kokoro-v1.0.int8.onnx"
    $status = [ordered]@{
        install_dir = $InstallDir
        desktop_installed = (Test-Path $installedExe)
        start_menu_shortcut = (Test-Path $StartMenuLink)
        pairing_token_present = (Test-Path $pairing)
        kokoro_model_cached = (Test-Path $kokoro)
        release_binary_built = (Test-Path $ReleaseExe)
    }
    $status | ConvertTo-Json -Depth 4
}

function Install-OrUpgrade {
    $sourceExe = if (Test-Path $ReleaseExe) { $ReleaseExe } elseif (Test-Path $DebugExe) { $DebugExe } else {
        throw "Desktop binary not found. Build first: cargo build --release in apps/desktop/src-tauri"
    }
    Stop-PhoneProcesses
    New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
    Copy-Item -Force $sourceExe (Join-Path $InstallDir "aj-phone-desktop.exe")
    Copy-Item -Force (Join-Path $RepoRoot "THIRD_PARTY_NOTICES.md") (Join-Path $InstallDir "THIRD_PARTY_NOTICES.md")

    # Create Start Menu shortcut
    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut($StartMenuLink)
    $shortcut.TargetPath = (Join-Path $InstallDir "aj-phone-desktop.exe")
    $shortcut.WorkingDirectory = $InstallDir
    $shortcut.Description = "PHŌNĒ — Local-First Speech Infrastructure"
    $shortcut.Save()

    Write-Host "PHŌNĒ installed/upgraded at $InstallDir (preserved $ConfigDir and $ModelDir)."
}

function Recover-Runtime {
    Stop-PhoneProcesses
    New-Item -ItemType Directory -Force -Path $ConfigDir | Out-Null
    $pairing = Join-Path $ConfigDir "local-pairing.json"
    if (Test-Path $pairing) {
        $backup = "$pairing.bak.$(Get-Date -Format 'yyyyMMddHHmmss')"
        Move-Item -Force $pairing $backup
        Write-Host "Rotated pairing token (previous backed up to $backup). Restart 'ajphone serve' to regenerate."
    } else {
        Write-Host "No stale pairing file found; runtime will generate a fresh token on next start."
    }
}

function Uninstall-Phone {
    Stop-PhoneProcesses
    if (Test-Path $StartMenuLink) { Remove-Item -Force $StartMenuLink }
    if (Test-Path $InstallDir) { Remove-Item -Recurse -Force $InstallDir }
    if ($PurgeModels -and (Test-Path $ModelDir)) { Remove-Item -Recurse -Force $ModelDir }
    Write-Host "PHŌNĒ uninstalled. User config ($ConfigDir) preserved; pass -PurgeModels to also delete cached weights."
}

switch ($Action) {
    "Status" { Show-Status }
    "Install" { Install-OrUpgrade }
    "Upgrade" { Install-OrUpgrade }
    "Recover" { Recover-Runtime }
    "Uninstall" { Uninstall-Phone }
}
