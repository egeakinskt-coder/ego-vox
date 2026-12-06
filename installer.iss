#define MyAppName "EGO VOX"
#define MyAppVersion "0.1.0"
[Setup]
AppId={{7C68A2BD-9B10-4B44-9C8E-4F9B9B73A001}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={autopf}\EGO VOX
DefaultGroupName=EGO VOX
OutputDir=installer_output
OutputBaseFilename=EGO_VOX_Setup_0.1.0
Compression=lzma2
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64
[Files]
Source: "dist\EGO VOX\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
[Icons]
Name: "{group}\EGO VOX"; Filename: "{app}\EGO VOX.exe"
Name: "{autodesktop}\EGO VOX"; Filename: "{app}\EGO VOX.exe"
