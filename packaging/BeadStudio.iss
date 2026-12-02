; BeadStudio 安装包脚本（Inno Setup 6）
; 构建：ISCC.exe /DMyAppVersion=3.0.0 packaging\BeadStudio.iss
; 需要先跑 packaging\build.ps1，使 dist\BeadStudio 存在。

#ifndef MyAppVersion
  #define MyAppVersion "3.0.0"
#endif

#define MyAppName "BeadStudio"
#define MyAppPublisher "BeadStudio"
#define MyAppExeName "BeadStudio.exe"
#define DistDir "..\dist\BeadStudio"

[Setup]
; 同一个 AppId 决定升级时覆盖旧版本，不要随便改。
AppId={{7C4A2F0E-9B31-4C8D-9E2A-5D6F1038B7A1}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
; 装到用户目录、不需要管理员权限，也不会弹 UAC
PrivilegesRequired=lowest
OutputDir=..\release
OutputBaseFilename=BeadStudio-{#MyAppVersion}-Setup
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
LicenseFile=..\LICENSE

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式"; GroupDescription: "附加任务:"; Flags: checkedonce

[Files]
Source: "{#DistDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\卸载 {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{userdesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "立即启动 {#MyAppName}"; Flags: nowait postinstall skipifsilent

; 说明：%LOCALAPPDATA%\BeadStudio 里保存图纸、数据库和日志，属于用户资产，
; 卸载时有意保留，不在这里删除。
