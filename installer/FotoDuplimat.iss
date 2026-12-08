; FotoDuplimat Setup - Inno Setup Skript
;
; Packt das mit PyInstaller gebaute, eigenstaendige dist\FotoDuplimat\-Verzeichnis
; (fertige .exe + alle Abhaengigkeiten, kein separates Python/pip-Setup noetig)
; in einen einzelnen Installer.
;
; Vor dem Bauen erst die .exe erzeugen (Konfiguration siehe FotoDuplimat.spec
; im Projekt-Wurzelverzeichnis):
;   .venv\Scripts\python.exe -m PyInstaller --noconfirm FotoDuplimat.spec
;
; Dann bauen (in dieser Datei rechtsklicken -> Compile, oder):
;   "C:\Program Files\Inno Setup 7\ISCC.exe" installer\FotoDuplimat.iss

#define AppName "FotoDuplimat"
; Muss zu version.py (APP_VERSION) passen.
#define AppVersion "0.2.0"
#define AppPublisher "yakobo1970"
#define AppURL "https://www.undabtanzbar.de/software/"
#define AppExeName "FotoDuplimat.exe"

[Setup]
AppId={{F717C71B-D116-4131-A6A0-812669666F41}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}
AppUpdatesURL=https://github.com/Yakobo1970/FotoDuplimat/releases
; Versionsinformationen der Setup.exe (ohne sie wirkt der Installer fuer Virenscanner anonym).
VersionInfoVersion={#AppVersion}
VersionInfoCompany={#AppPublisher}
VersionInfoDescription={#AppName} Setup
VersionInfoProductName={#AppName}
VersionInfoCopyright=Copyright (c) 2026 yakobo1970
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\{#AppExeName}
OutputDir=..\dist_installer
OutputBaseFilename=FotoDuplimat-{#AppVersion}-Setup
Compression=lzma2
SolidCompression=yes
; Installiert pro Benutzer nach {localappdata} - keine Admin-Rechte noetig,
; passt zur App-Datenbank, die ohnehin schon dort liegt.
PrivilegesRequired=lowest
LicenseFile=..\LICENSE
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "german"; MessagesFile: "compiler:Languages\German.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
; Kompletter PyInstaller-Output (.exe + _internal\ mit allen Abhaengigkeiten
; und gebuendeltem ExifTool) -- fertig lauffaehig, kein weiterer Setup-Schritt.
Source: "..\dist\FotoDuplimat\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
