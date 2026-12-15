#ifndef MyAppVersion
  #error MyAppVersion must be supplied by build_release.ps1
#endif
#ifndef MyAppVersionQuad
  #error MyAppVersionQuad must be supplied by build_release.ps1
#endif

#define MyAppName "SentriFace Edge"
#define MyPublisher "SentriFace"
#define MyCopyright "Copyright (c) 2026 suraj-singh12. All rights reserved."
#define MyExeName "SentriFaceEdge.exe"
#define MyAppId "{9B86BE35-3E8F-47F0-A9C2-A4CF4933B985}"
#ifndef MyVariant
  #define MyVariant "Commercial"
#endif

[Setup]
AppId={{#MyAppId}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyPublisher}
AppCopyright={#MyCopyright}
DefaultDirName={autopf}\SentriFace Edge
DefaultGroupName=SentriFace Edge
SetupIconFile=..\packaging\windows\SentriFace.ico
#ifdef ResearchModels
LicenseFile=..\LICENSE
#else
LicenseFile=..\EULA.txt
#endif
UninstallDisplayIcon={app}\{#MyExeName}
PrivilegesRequired=admin
SetupArchitecture=x64
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
OutputDir=..\installer_output
OutputBaseFilename=SentriFaceEdge-{#MyAppVersion}-{#MyVariant}-x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
CloseApplications=yes
CloseApplicationsFilter={#MyExeName}
RestartApplications=no
VersionInfoVersion={#MyAppVersionQuad}
VersionInfoCompany={#MyPublisher}
VersionInfoCopyright={#MyCopyright}
VersionInfoProductName={#MyAppName}
VersionInfoProductVersion={#MyAppVersion}
MinVersion=10.0.17763

[Files]
Source: "..\build\ui.dist\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
#ifndef ResearchModels
Source: "..\EULA.txt"; DestDir: "{app}"; Flags: ignoreversion
#endif
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\packaging\windows\Install-OfflinePolicy.ps1"; Flags: dontcopy
Source: "..\packaging\windows\Remove-OfflinePolicy.ps1"; DestDir: "{app}\support"; Flags: ignoreversion
#ifdef ResearchModels
Source: "..\build\research-models\*"; DestDir: "{app}\bundled-models"; Flags: ignoreversion
#endif

[Icons]
Name: "{autoprograms}\SentriFace Edge"; Filename: "{app}\{#MyExeName}"; WorkingDir: "{app}"
Name: "{commondesktop}\SentriFace Edge"; Filename: "{app}\{#MyExeName}"; WorkingDir: "{app}"

[Run]
Filename: "{app}\{#MyExeName}"; Description: "Launch SentriFace Edge"; WorkingDir: "{app}"; Flags: nowait postinstall skipifsilent runasoriginaluser

[UninstallRun]
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -NonInteractive -ExecutionPolicy Bypass -File ""{app}\support\Remove-OfflinePolicy.ps1"""; Flags: runhidden waituntilterminated; RunOnceId: "RemoveSentriFaceFirewall"

[Code]
var
  PreviousInstallation: Boolean;
  SetupCompleted: Boolean;
  OfflinePolicyLog: String;
  HiddenResearchPayload: Boolean;
  FirewallTouched: Boolean;

function NextVersionPart(var Version: String): Integer;
var
  Separator: Integer;
  Part: String;
begin
  Separator := Pos('.', Version);
  if Separator = 0 then begin
    Part := Version;
    Version := '';
  end else begin
    Part := Copy(Version, 1, Separator - 1);
    Delete(Version, 1, Separator);
  end;
  Result := StrToIntDef(Part, 0);
end;

function CompareVersions(Left, Right: String): Integer;
var
  Index, LeftPart, RightPart: Integer;
begin
  Result := 0;
  for Index := 1 to 4 do begin
    LeftPart := NextVersionPart(Left);
    RightPart := NextVersionPart(Right);
    if LeftPart < RightPart then begin Result := -1; exit; end;
    if LeftPart > RightPart then begin Result := 1; exit; end;
  end;
end;

function InitializeSetup(): Boolean;
var
  InstalledVersion, UninstallKey: String;
  Answer: Integer;
begin
  Result := True;
  UninstallKey := 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{#MyAppId}_is1';
  PreviousInstallation := RegQueryStringValue(HKLM64, UninstallKey, 'DisplayVersion', InstalledVersion);
  if PreviousInstallation then begin
    if CompareVersions('{#MyAppVersion}', InstalledVersion) < 0 then begin
      Answer := SuppressibleMsgBox('A newer SentriFace Edge version is already installed. Downgrades are not supported.', mbError, MB_OK, IDOK);
      Result := False;
    end;
  end;
end;

function QueryApplicationRunning(var Running: Boolean): Boolean;
var
  ResultCode: Integer;
begin
  Running := False;
  Result := Exec(
    ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
    '-NoProfile -NonInteractive -Command "try { if (Get-Process -Name ''SentriFaceEdge'' -ErrorAction SilentlyContinue) { exit 10 } else { exit 0 } } catch { exit 20 }"',
    '', SW_HIDE, ewWaitUntilTerminated, ResultCode
  ) and ((ResultCode = 0) or (ResultCode = 10));
  if Result then
    Running := (ResultCode = 10);
end;

function WaitForApplicationExit(TimeoutSeconds: Integer; var Exited: Boolean): Boolean;
var
  ResultCode: Integer;
begin
  Exited := False;
  Result := Exec(
    ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
    '-NoProfile -NonInteractive -Command "try { $sw = [Diagnostics.Stopwatch]::StartNew(); while ($true) { if (-not (Get-Process -Name ''SentriFaceEdge'' -ErrorAction SilentlyContinue)) { exit 0 }; if ($sw.Elapsed.TotalSeconds -ge ' + IntToStr(TimeoutSeconds) + ') { exit 10 }; Start-Sleep -Milliseconds 250 } } catch { exit 20 }"',
    '', SW_HIDE, ewWaitUntilTerminated, ResultCode
  ) and ((ResultCode = 0) or (ResultCode = 10));
  if Result then
    Exited := (ResultCode = 0);
end;

function PsSingleQuoted(Value: String): String;
begin
  StringChangeEx(Value, '''', '''''', True);
  StringChangeEx(Value, #$2018, #$2018 + #$2018, True);
  StringChangeEx(Value, #$2019, #$2019 + #$2019, True);
  StringChangeEx(Value, #$201A, #$201A + #$201A, True);
  StringChangeEx(Value, #$201B, #$201B + #$201B, True);
  Result := '''' + Value + '''';
end;

function InvokeShutdownHelper(TimeoutSeconds: Integer; var HelperExitCode: Integer): Boolean;
var
  ExePath, AppDir, Script: String;
  ResultCode: Integer;
begin
  HelperExitCode := -1;
  ExePath := ExpandConstant('{app}\{#MyExeName}');
  AppDir := ExpandConstant('{app}');
  Script :=
    '-NoProfile -NonInteractive -Command "try { ' +
    '$psi = New-Object Diagnostics.ProcessStartInfo; ' +
    '$psi.FileName = ' + PsSingleQuoted(ExePath) + '; ' +
    '$psi.Arguments = ''--request-shutdown''; ' +
    '$psi.WorkingDirectory = ' + PsSingleQuoted(AppDir) + '; ' +
    '$psi.UseShellExecute = $false; ' +
    '$psi.CreateNoWindow = $true; ' +
    '$p = [Diagnostics.Process]::Start($psi); ' +
    'if ($null -eq $p) { exit 125 }; ' +
    'if (-not $p.WaitForExit(' + IntToStr(TimeoutSeconds * 1000) + ')) { try { $p.Kill() } catch {}; exit 124 }; ' +
    'exit $p.ExitCode ' +
    '} catch { exit 125 }"';
  Result := ExecAsOriginalUser(
    ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
    Script,
    '',
    SW_HIDE,
    ewWaitUntilTerminated,
    ResultCode
  );
  if Result then
    HelperExitCode := ResultCode;
end;

function RequestGracefulShutdown(var FailureReason: String): Boolean;
var
  Executed: Boolean;
  Running: Boolean;
  Exited: Boolean;
  ResultCode: Integer;
begin
  FailureReason := '';
  if not QueryApplicationRunning(Running) then begin
    FailureReason :=
      'SentriFace Edge could not verify whether the application is running. Close SentriFace Edge and retry installation.';
    Result := False;
    exit;
  end;
  if not Running then begin
    Result := True;
    exit;
  end;
  if not FileExists(ExpandConstant('{app}\{#MyExeName}')) then begin
    FailureReason :=
      'SentriFace Edge is running, but the installed executable is missing so graceful shutdown cannot be requested. Close SentriFace Edge and retry installation.';
    Result := False;
    exit;
  end;
  Executed := InvokeShutdownHelper(10, ResultCode);
  if not Executed then begin
    FailureReason :=
      'SentriFace Edge is running and the installer could not start the graceful shutdown helper. Close SentriFace Edge and retry installation.';
    Result := False;
    exit;
  end;
  if ResultCode = 124 then begin
    FailureReason :=
      'SentriFace Edge graceful shutdown helper timed out after 10 seconds. Close SentriFace Edge and retry installation.';
    Result := False;
    exit;
  end;
  if ResultCode = 3 then begin
    if QueryApplicationRunning(Running) and (not Running) then begin
      Result := True;
      exit;
    end;
    FailureReason :=
      'SentriFace Edge is running but did not accept the graceful shutdown signal (exit code 3). Close SentriFace Edge and retry installation.';
    Result := False;
    exit;
  end;
  if ResultCode <> 0 then begin
    FailureReason :=
      'SentriFace Edge graceful shutdown helper failed with exit code ' + IntToStr(ResultCode) + '. Close SentriFace Edge and retry installation.';
    Result := False;
    exit;
  end;
  if not WaitForApplicationExit(15, Exited) then begin
    FailureReason :=
      'SentriFace Edge could not verify whether the application exited after requesting graceful shutdown. Close SentriFace Edge and retry installation.';
    Result := False;
    exit;
  end;
  if Exited then begin
    Result := True;
    exit;
  end;
  FailureReason :=
    'SentriFace Edge did not exit within 15 seconds after requesting graceful shutdown. Close SentriFace Edge and retry installation.';
  Result := False;
end;

function IsCommercialVariant(): Boolean;
begin
  Result := '{#MyVariant}' = 'Commercial';
end;

function RunCommandLine(Command: String): Boolean;
var
  ResultCode: Integer;
begin
  Result := Exec(
    ExpandConstant('{sys}\cmd.exe'),
    '/D /C ' + Command,
    '', SW_HIDE, ewWaitUntilTerminated, ResultCode
  ) and (ResultCode = 0);
end;

function Quoted(Path: String): String;
begin
  Result := '"' + Path + '"';
end;

function HideResearchPayloadForCommercialInstall(): Boolean;
var
  Source, Target: String;
begin
  Result := True;
  if not IsCommercialVariant() then exit;
  Source := ExpandConstant('{app}\bundled-models');
  Target := ExpandConstant('{app}\bundled-models.previous-setup');
  if HiddenResearchPayload then begin
    Result := DirExists(Target) and not DirExists(Source);
    exit;
  end;
  if DirExists(Target) and not DirExists(Source) then begin
    Result := RenameFile(Target, Source);
    if not Result then exit;
  end;
  HiddenResearchPayload := False;
  if not DirExists(Source) then exit;
  if DirExists(Target) and not RunCommandLine('rd /s /q ' + Quoted(Target)) then begin
    Result := False;
    exit;
  end;
  Result := RenameFile(Source, Target);
  HiddenResearchPayload := Result and DirExists(Target) and not DirExists(Source);
end;

procedure RemoveHiddenResearchPayload();
var
  Target: String;
begin
  if not HiddenResearchPayload then exit;
  Target := ExpandConstant('{app}\bundled-models.previous-setup');
  if RunCommandLine('if exist ' + Quoted(Target) + ' rd /s /q ' + Quoted(Target)) then
    HiddenResearchPayload := False;
end;

procedure RestoreHiddenResearchPayload();
var
  Source, Target: String;
begin
  if not HiddenResearchPayload then exit;
  Source := ExpandConstant('{app}\bundled-models');
  Target := ExpandConstant('{app}\bundled-models.previous-setup');
  if DirExists(Target) and not DirExists(Source) then
    RenameFile(Target, Source);
end;

function InstallOfflinePolicy(): Boolean;
var
  ResultCode: Integer;
begin
  FirewallTouched := True;
  ExtractTemporaryFile('Install-OfflinePolicy.ps1');
  OfflinePolicyLog := ExpandConstant('{tmp}\SentriFaceEdge-OfflinePolicy.log');
  Result := Exec(
    ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
    '-NoProfile -NonInteractive -ExecutionPolicy Bypass -File "' +
      ExpandConstant('{tmp}\Install-OfflinePolicy.ps1') + '" -ExecutablePath "' +
      ExpandConstant('{app}\{#MyExeName}') + '" -DiagnosticLogPath "' +
      OfflinePolicyLog + '"',
    '', SW_HIDE, ewWaitUntilTerminated, ResultCode
  ) and (ResultCode = 0);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ShutdownError: String;
begin
  if not RequestGracefulShutdown(ShutdownError) then begin
    Result := ShutdownError;
    exit;
  end;
  if not HideResearchPayloadForCommercialInstall() then begin
    Result := 'Commercial installation could not safely quarantine the prior Research model payload.';
    exit;
  end;
  if InstallOfflinePolicy() then
    Result := ''
  else
    Result := 'SentriFace offline firewall setup or verification failed. Diagnostic log: ' +
      OfflinePolicyLog;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssDone then begin
    RemoveHiddenResearchPayload();
    SetupCompleted := True;
  end;
end;

procedure DeinitializeSetup();
var
  ResultCode: Integer;
begin
  if SetupCompleted then exit;
  RestoreHiddenResearchPayload();
  if not FirewallTouched then exit;
  if PreviousInstallation and FileExists(ExpandConstant('{app}\{#MyExeName}')) then begin
    ExtractTemporaryFile('Install-OfflinePolicy.ps1');
    Exec(
      ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
      '-NoProfile -NonInteractive -ExecutionPolicy Bypass -File "' +
        ExpandConstant('{tmp}\Install-OfflinePolicy.ps1') + '" -ExecutablePath "' +
        ExpandConstant('{app}\{#MyExeName}') + '"',
      '', SW_HIDE, ewWaitUntilTerminated, ResultCode
    );
  end else begin
    Exec(
      ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
      '-NoProfile -NonInteractive -ExecutionPolicy Bypass -Command "' +
        'Get-NetFirewallRule -Name ''SentriFaceEdge-BlockOutbound'' -ErrorAction SilentlyContinue | Remove-NetFirewallRule"',
      '', SW_HIDE, ewWaitUntilTerminated, ResultCode
    );
  end;
end;
