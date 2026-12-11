; Kitul de instalare e-EEM (Inno Setup 6). Se construiește automat pe GitHub.
#define Nume "e-EEM PRO"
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
OutputBaseFilename=e-EEMPRO-{#Versiune}-instalare
SetupIconFile=..\resurse\eem.ico
UninstallDisplayIcon={app}\e-EEMPRO-pictograma.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
; fără drepturi de administrator (ca la e-PROVOL): Windows nu cere aprobări speciale
PrivilegesRequired=lowest

[Languages]
Name: "default"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "..\dist\e-EEMPRO\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; pictograma separată, cu nume propriu: scurtăturile o folosesc direct (Windows nu mai arată una veche din memorie)
Source: "..\resurse\eem.ico"; DestDir: "{app}"; DestName: "e-EEMPRO-pictograma.ico"; Flags: ignoreversion

[Icons]
Name: "{group}\{#Nume}"; Filename: "{app}\e-EEMPRO.exe"; IconFilename: "{app}\e-EEMPRO-pictograma.ico"
; scurtătura de pe desktop se pune mereu (la e-PROVOL e opțională; aici fusese debifată la prima instalare)
Name: "{autodesktop}\{#Nume}"; Filename: "{app}\e-EEMPRO.exe"; IconFilename: "{app}\e-EEMPRO-pictograma.ico"

[Run]
Filename: "{app}\e-EEMPRO.exe"; Description: "Pornește {#Nume}"; Flags: nowait postinstall skipifsilent
