; Inno Setup script for Notera. Built by:  python packaging/build_windows.py --installer
; Installs per user (no admin prompt), adds Start menu and optional desktop shortcuts, and a normal uninstaller.
; Notes in %LOCALAPPDATA%\Notera are kept on uninstall.
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
[Setup]
AppId={{6F2B7C1E-5D3A-4E8B-9C1F-3A7D2E8B4C10}
AppName=Notera
AppVersion={#AppVersion}
AppPublisher=Notera
DefaultDirName={localappdata}\Programs\Notera
DefaultGroupName=Notera
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=Notera-Setup-{#AppVersion}
SetupIconFile=..\static\notera.ico
UninstallDisplayIcon={app}\Notera.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
Source: "..\dist\Notera\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\Notera"; Filename: "{app}\Notera.exe"
Name: "{group}\Uninstall Notera"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Notera"; Filename: "{app}\Notera.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Notera.exe"; Description: "Open Notera now"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{cmd}"; Parameters: "/c taskkill /im Notera.exe /f"; Flags: runhidden; RunOnceId: "StopNotera"
