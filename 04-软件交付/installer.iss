; Inno Setup 脚本：开源社区 Issue 智能分诊系统安装程序
; 编译后生成 Output/IssueTriageSetup.exe
#define MyAppName "开源社区Issue智能分诊系统"
#define MyAppVersion "1.0"
#define MyAppPublisher "王正"
#define MyAppExeName "IssueTriage.exe"

[Setup]
AppId={{8F3A2C1E-5B4D-4E6A-9C7F-2A1B3C4D5E6F}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\IssueTriage
DefaultGroupName=开源社区Issue智能分诊系统
; 允许用户选择安装位置
DisableDirPage=no
; 安装完成后允许选择是否创建桌面快捷方式
DisableProgramGroupPage=yes
OutputDir=installer_output
OutputBaseFilename=IssueTriageSetup
Compression=lzma2/ultra
SolidCompression=yes
WizardStyle=modern
; 不要求管理员也可安装到用户目录
PrivilegesRequired=lowest
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
; 可选的桌面快捷方式（默认勾选）
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: checkedonce

[Files]
; 打包后的整个应用目录（非单文件）
Source: "dist\IssueTriage\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\卸载{#MyAppName}"; Filename: "{uninstallexe}"
; 按用户选择创建桌面快捷方式
Name: "{commondesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent
