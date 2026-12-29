; Script de Inno Setup para el instalador de PetFood Hub (Windows x64)
; Compilar con: ISCC.exe packaging\petfood_hub.iss

#define MyAppName "PetFood Hub"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "PetFood"
#define MyAppExeName "PetFoodHub.exe"

[Setup]
AppId={{7F2C1B4E-5A63-4E8D-9B0E-3C2D4E5F6A7B}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\PetFoodHub
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
; Requiere administrador para configurar el firewall/red antes de abrir la app.
PrivilegesRequired=admin
OutputDir=..\release
OutputBaseFilename=PetFoodHub-Setup-1.0.0-windows-x64
SetupIconFile=petfood.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
VersionInfoVersion=1.0.0.0
VersionInfoDescription=Instalador de PetFood Hub
VersionInfoCompany=PetFood

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el escritorio"; GroupDescription: "Accesos directos:"; Flags: unchecked

[Files]
Source: "..\release\PetFoodHub\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\scripts\configurar_firewall.ps1"; DestDir: "{app}\scripts"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Iniciar {#MyAppName}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "powershell.exe"; Parameters: "-NoProfile -NonInteractive -ExecutionPolicy Bypass -Command ""Remove-NetFirewallRule -DisplayName 'PetFood API LAN' -ErrorAction SilentlyContinue"""; Flags: runhidden waituntilterminated; RunOnceId: "RemovePetFoodFirewallRule"

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var
  ResultCode: Integer;
  ScriptPath: String;
  ExePath: String;
  Params: String;
begin
  if CurStep = ssPostInstall then
  begin
    ScriptPath := ExpandConstant('{app}\scripts\configurar_firewall.ps1');
    ExePath := ExpandConstant('{app}\{#MyAppExeName}');
    Params := '-NoProfile -NonInteractive -ExecutionPolicy Bypass -File "' + ScriptPath +
      '" -ProgramPath "' + ExePath + '" -Port 8000 -Json';
    if not Exec('powershell.exe', Params, '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then
    begin
      MsgBox(
        'No se pudo ejecutar la configuración automática del firewall.' + #13#10 +
        'PetFood Hub intentará configurarlo al iniciar.',
        mbError, MB_OK
      );
    end
    else if ResultCode <> 0 then
    begin
      MsgBox(
        'No se pudo configurar automáticamente el firewall/red para el acceso desde el celular.' + #13#10 +
        'PetFood Hub intentará configurarlo al iniciar.',
        mbError, MB_OK
      );
    end;
  end;
end;
