#define AppName "ChatGPT Remote Control"
#define AppVersion "0.3.0"
#define AppPublisher "SuSu"
#define AppExeName "ChatGPTRemoteControl.exe"

[Setup]
AppId={{8E65E8B4-8E1A-4E3C-9C3A-7B9C9C0B5D31}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\ChatGPT Remote Control
DefaultGroupName={#AppName}
OutputDir=..\installer-output
OutputBaseFilename=ChatGPTRemoteControl-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=lowest
UninstallDisplayIcon={app}\ChatGPTRemoteControl.exe
CloseApplications=yes

[Files]
Source: "..\dist\ChatGPTRemoteControl\*"; DestDir: "{app}\RemoteAgent"; Flags: recursesubdirs ignoreversion
Source: "..\dist\ChatGPTRemoteControlLocal\*"; DestDir: "{app}\LocalAgent"; Flags: recursesubdirs ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\docs\INSTALL_WINDOWS.md"; DestDir: "{app}\docs"; Flags: ignoreversion

[Icons]
Name: "{group}\ChatGPT Remote Control (Remote)"; Filename: "{app}\RemoteAgent\ChatGPTRemoteControl.exe"
Name: "{group}\ChatGPT Remote Control (Local)"; Filename: "{app}\LocalAgent\ChatGPTRemoteControlLocal.exe"
Name: "{autodesktop}\ChatGPT Remote Control"; Filename: "{app}\RemoteAgent\ChatGPTRemoteControl.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"

[Run]
Filename: "{app}\docs\INSTALL_WINDOWS.md"; Description: "Open installation and configuration instructions"; Flags: postinstall shellexec skipifsilent
