; Kitul de instalare e-EEM (Inno Setup 6). Se construiește automat pe GitHub.
#define Nume "e-EEM"
#ifndef Versiune
  #define Versiune "0.1.0"
#endif

[Setup]
AppId={{B3E1C7A2-5F4D-4E8B-9A21-7C6D3E2F1A90}
AppName={#Nume}
AppVersion={#Versiune}
AppVerName={#Nume} {#Versiune}
AppPublisher=ing. Mihai Nemeti
DefaultDirName={autopf}\{#Nume}
DefaultGroupName={#Nume}
OutputDir=..\dist
OutputBaseFilename=e-EEM-{#Versiune}-instalare
SetupIconFile=..\resurse\eem.ico
UninstallDisplayIcon={app}\e-EEM.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
; fără drepturi de administrator (ca la e-PROVOL): Windows nu cere aprobări speciale
PrivilegesRequired=lowest

[Languages]
Name: "default"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktop"; Description: "Pictogramă pe desktop"; GroupDescription: "Pictograme:"

[Files]
Source: "..\dist\e-EEM\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#Nume}"; Filename: "{app}\e-EEM.exe"
Name: "{autodesktop}\{#Nume}"; Filename: "{app}\e-EEM.exe"; Tasks: desktop

[Run]
Filename: "{app}\e-EEM.exe"; Description: "Pornește {#Nume}"; Flags: nowait postinstall skipifsilent
