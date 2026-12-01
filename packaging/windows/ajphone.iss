; PHŌNĒ (φωνή) — Per-User Windows 11 Installer Candidate (Inno Setup 6)
; Organization: AJ Digital LLC
; Architecture: Per-user install under {localappdata}\AJDigital\PHONE (zero UAC required).
; Preserves %APPDATA%\aj-phone\ pairing/config and %LOCALAPPDATA%\aj-phone\models\ across upgrades.
; Build command (requires Inno Setup 6 `iscc.exe`):
;   iscc /DAppVersion=0.1.0 packaging\windows\ajphone.iss

#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif

[Setup]
AppId={{8F3D9E4A-2C1B-4E70-9A11-4F7C0A9B0101}
AppName=PHŌNĒ
AppVersion={#AppVersion}
AppPublisher=AJ Digital LLC
AppPublisherURL=https://github.com/AudioJones-Dev/aj-phone
DefaultDirName={localappdata}\AJDigital\PHONE
DefaultGroupName=PHŌNĒ
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\..\dist\installers
OutputBaseFilename=PHŌNĒ-Setup-{#AppVersion}-x64
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
UninstallDisplayIcon={app}\aj-phone-desktop.exe

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional icons:"; Flags: unchecked
Name: "autostart"; Description: "Launch PHŌNĒ automatically on Windows sign-in"; GroupDescription: "Startup:"; Flags: unchecked

[Files]
Source: "..\..\apps\desktop\src-tauri\target\release\aj-phone-desktop.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\packaging\windows\install-windows.ps1"; DestDir: "{app}\scripts"; Flags: ignoreversion
Source: "..\..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\docs\INSTALL_WINDOWS.md"; DestDir: "{app}\docs"; Flags: ignoreversion

[Icons]
Name: "{group}\PHŌNĒ"; Filename: "{app}\aj-phone-desktop.exe"
Name: "{group}\Uninstall PHŌNĒ"; Filename: "{uninstallexe}"
Name: "{autodesktop}\PHŌNĒ"; Filename: "{app}\aj-phone-desktop.exe"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "AJDigital.PHONE"; ValueData: """{app}\aj-phone-desktop.exe"""; Flags: uninsdeletevalue; Tasks: autostart

[Run]
Filename: "{app}\aj-phone-desktop.exe"; Description: "Launch PHŌNĒ"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\scripts"
Type: filesandordirs; Name: "{app}\docs"
