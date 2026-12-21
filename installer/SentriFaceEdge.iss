#ifndef MyAppVersion
  #error MyAppVersion must be supplied by build_release.ps1
#endif
#ifndef MyAppVersionQuad
  #error MyAppVersionQuad must be supplied by build_release.ps1
#endif

#ifndef MyEdition
  #define MyEdition "edge"
#endif
#if MyEdition == "flex"
  #define MyAppName "SentriFace Edge Flex"
  #define MyStem "SentriFaceEdgeFlex"
#elif MyEdition == "edge"
  #define MyAppName "SentriFace Edge"
  #define MyStem "SentriFaceEdge"
#else
  #error Unsupported edition
#endif
#define MyPublisher "Suraj Singh"
#define MyCopyright "Copyright (c) 2026 Suraj Singh. All rights reserved."
#define MyExeName "SentriFaceEdge.exe"
#define MyAppId "{9B86BE35-3E8F-47F0-A9C2-A4CF4933B985}"
#ifndef MyVariant
  #define MyVariant "Commercial"
#endif

#ifdef ResearchModels
  #error Bundled models are not supported
#endif
#if MyVariant != "Commercial"
  #error Only the model-free BYOM installer is supported
#endif

#ifdef PrivateResearch
  #if MyEdition != "flex"
    #error Private research requires Flex
  #endif
#endif

[Setup]
#ifdef PrivateResearch
AppVerName=SentriFace Edge Flex {#MyAppVersion} - Private Research Only
#endif
AppId={{#MyAppId}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyPublisher}
AppPublisherURL=https://sentriface.in
AppSupportURL=https://sentriface.in
AppUpdatesURL=https://downloads.sentriface.in
AppCopyright={#MyCopyright}
DefaultDirName={autopf}\SentriFace Edge
DefaultGroupName=SentriFace Edge
SetupIconFile=..\packaging\windows\SentriFace.ico
LicenseFile=..\EULA.txt
UninstallDisplayIcon={app}\{#MyExeName}
PrivilegesRequired=admin
SetupArchitecture=x64
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
OutputDir=..\installer_output
OutputBaseFilename={#MyStem}-{#MyAppVersion}-x64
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
Source: "..\EULA.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\packaging\windows\Install-OfflinePolicy.ps1"; Flags: dontcopy
Source: "..\packaging\windows\Remove-OfflinePolicy.ps1"; DestDir: "{app}\support"; Flags: ignoreversion

[Registry]
Root: HKLM64; Subkey: "Software\SentriFace\Edge"; ValueType: string; ValueName: "Edition"; ValueData: "{#MyEdition}"; Flags: uninsdeletevalue uninsdeletekeyifempty

[Icons]
Name: "{autoprograms}\SentriFace Edge"; Filename: "{app}\{#MyExeName}"; WorkingDir: "{app}"
Name: "{commondesktop}\SentriFace Edge"; Filename: "{app}\{#MyExeName}"; WorkingDir: "{app}"

[Run]
Filename: "{app}\{#MyExeName}"; Description: "Launch {#MyAppName}"; WorkingDir: "{app}"; Flags: nowait postinstall skipifsilent runasoriginaluser

[UninstallRun]
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -NonInteractive -ExecutionPolicy Bypass -File ""{app}\support\Remove-OfflinePolicy.ps1"""; Flags: runhidden waituntilterminated; RunOnceId: "RemoveSentriFaceFirewall"

[Code]
var
  PreviousInstallation: Boolean;
  SetupCompleted: Boolean;
  OfflinePolicyLog: String;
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
  InstalledVersion, UninstallKey, InstalledEdition: String;
  Answer: Integer;
begin
#ifdef PrivateResearch
  Result := False;
  if WizardSilent then Exit;
  if MsgBox('Private non-commercial research only. This installs Edge Flex and shares its installation and library. Use only authorized local models. Continue?', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) <> IDYES then Exit;
#endif
  Result := True;
  UninstallKey := 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{#MyAppId}_is1';
  PreviousInstallation := RegQueryStringValue(HKLM64, UninstallKey, 'DisplayVersion', InstalledVersion);
  if PreviousInstallation then begin
    if not RegQueryStringValue(HKLM64, 'Software\SentriFace\Edge', 'Edition', InstalledEdition) then begin
      // Historically configurable versions were installed without an edition value.
      InstalledEdition := 'flex';
    end;
    if InstalledEdition <> '{#MyEdition}' then begin
      Answer := SuppressibleMsgBox('This installation needs its original edition. For an earlier configurable installation, use SentriFace Edge Flex.', mbError, MB_OK, IDOK);
      Result := False;
      exit;
    end;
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
  if InstallOfflinePolicy() then
    Result := ''
  else
    Result := 'SentriFace offline firewall setup or verification failed. Diagnostic log: ' +
      OfflinePolicyLog;
end;

// Remove only verified, superseded 3.0.0 bundles after a successful upgrade.
procedure RetirePilotAsset(Name, ExpectedHash: String);
var
  Asset: String;
begin
  Asset := ExpandConstant('{app}\sentriface\ui_static\assets\') + Name;
  try
    if FileExists(Asset) and (CompareText(GetSHA256OfFile(Asset), ExpectedHash) = 0) then
      if not DeleteFile(Asset) then Log('Could not retire pilot asset ' + Name);
  except
    Log('Could not verify pilot asset ' + Name);
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssDone then begin
    SetupCompleted := True;
    if PreviousInstallation then begin
      RetirePilotAsset('index-DoDpX1ty.js', 'f40b484c37c1b0102e04b66c5dc6fdb698eab18017a14d9651c8ca95c64ef617');
      RetirePilotAsset('world-hZFPWXo9.js', 'a71b7efbdfc903e21bf76a36591e560fd1d4fffbef0fc39d919b8166945c5ddf');
    end;
  end;
end;

procedure DeinitializeSetup();
var
  ResultCode: Integer;
begin
  if SetupCompleted then exit;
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
