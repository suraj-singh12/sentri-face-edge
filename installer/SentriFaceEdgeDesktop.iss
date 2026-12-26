; Experimental desktop installer for SentriFace Edge and Edge Flex (#236 W3).
; Built only by build_release.ps1 -DesktopExperimental. Unsigned engineering builds;
; never a release asset. The browser installer (SentriFaceEdge.iss) is unchanged and
; this installer never touches its folder, registration or firewall rule.
#ifndef MyAppVersion
  #error MyAppVersion must be supplied by build_release.ps1
#endif
#ifndef MyAppVersionQuad
  #error MyAppVersionQuad must be supplied by build_release.ps1
#endif
#ifndef MyCommit
  #error MyCommit must be supplied by build_release.ps1
#endif
#ifndef MySourceDir
  #error MySourceDir must be supplied by build_release.ps1
#endif
#ifndef MyEdition
  #error MyEdition must be supplied by build_release.ps1
#endif
#if MyEdition == "flex"
  #define MyAppName "SentriFace Edge Flex Desktop (Experimental)"
  #define MyModelId "SentriFace.EdgeFlex.Desktop.Experimental"
#elif MyEdition == "edge"
  #define MyAppName "SentriFace Edge Desktop (Experimental)"
  #define MyModelId "SentriFace.Edge.Desktop.Experimental"
#else
  #error Unsupported edition
#endif
#ifdef ResearchModels
  #error Bundled models are not supported
#endif
#define MyPublisher "Suraj Singh"
#define MyCopyright "Copyright (c) 2026 Suraj Singh. All rights reserved."
#define MyHostExe "SentriFaceEdgeDesktop.exe"
#define MyBackendExe "backend\SentriFaceEdge.exe"
; One registration for both editions, as for the browser installer. Different from it.
#define MyAppId "{D3CB9A37-9965-46F6-AD8B-CEA056D940E4}"
#define MyRegistryKey "Software\SentriFace\EdgeDesktopExperimental"
#define MyBackendRule "SentriFaceEdgeDesktop-BlockOutbound-Backend"
#define MyHostRule "SentriFaceEdgeDesktop-BlockOutbound-Host"

[Setup]
AppId={{#MyAppId}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion} (build {#MyCommit})
AppPublisher={#MyPublisher}
AppCopyright={#MyCopyright}
DefaultDirName={autopf}\SentriFace Edge Desktop Experimental
DisableDirPage=yes
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
SetupIconFile=..\packaging\windows\SentriFace.ico
LicenseFile=..\EULA.txt
UninstallDisplayName={#MyAppName}
UninstallDisplayIcon={app}\{#MyHostExe}
PrivilegesRequired=admin
SetupArchitecture=x64
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
OutputDir=..\installer_output
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
CloseApplicationsFilter={#MyHostExe},SentriFaceEdge.exe
RestartApplications=no
VersionInfoVersion={#MyAppVersionQuad}
VersionInfoCompany={#MyPublisher}
VersionInfoCopyright={#MyCopyright}
VersionInfoProductName={#MyAppName}
VersionInfoProductVersion={#MyAppVersion}
VersionInfoDescription={#MyAppName} setup, build {#MyCommit}
MinVersion=10.0.17763

[Messages]
WelcomeLabel2=This installs [name/ver].%n%nThis is an unsigned experimental build for engineering evaluation. It is not a SentriFace release. It uses the same local library as the installed browser edition.

[Files]
Source: "{#MySourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\EULA.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\packaging\windows\Install-OfflinePolicy.ps1"; Flags: dontcopy

[InstallDelete]
; A reinstall replaces the backend completely, so no stale module from another build remains.
Type: filesandordirs; Name: "{app}\backend"

[Registry]
Root: HKLM64; Subkey: "{#MyRegistryKey}"; ValueType: string; ValueName: "Edition"; ValueData: "{#MyEdition}"; Flags: uninsdeletevalue uninsdeletekeyifempty
Root: HKLM64; Subkey: "{#MyRegistryKey}"; ValueType: string; ValueName: "Build"; ValueData: "{#MyCommit}"; Flags: uninsdeletevalue uninsdeletekeyifempty

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyHostExe}"; WorkingDir: "{app}"; AppUserModelID: "{#MyModelId}"

[Run]
Filename: "{app}\{#MyHostExe}"; Description: "Open {#MyAppName}"; WorkingDir: "{app}"; Flags: nowait postinstall skipifsilent runasoriginaluser

[UninstallRun]
; Inline and by exact name: no removal script that defaults to the browser rule is left installed.
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -NonInteractive -Command ""Get-NetFirewallRule -Name '{#MyHostRule}','{#MyBackendRule}' -ErrorAction SilentlyContinue | Remove-NetFirewallRule"""; Flags: runhidden waituntilterminated; RunOnceId: "RemoveDesktopFirewallRules"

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
  InstalledVersion, InstalledEdition, BrowserEdition: String;
  Answer: Integer;
begin
  Result := True;
  PreviousInstallation := RegQueryStringValue(HKLM64,
    'Software\Microsoft\Windows\CurrentVersion\Uninstall\{#MyAppId}_is1', 'DisplayVersion', InstalledVersion);
  if PreviousInstallation then begin
    if RegQueryStringValue(HKLM64, '{#MyRegistryKey}', 'Edition', InstalledEdition) and
       (InstalledEdition <> '{#MyEdition}') then begin
      Answer := SuppressibleMsgBox('A different edition of the experimental desktop app is installed. Uninstall it first.', mbError, MB_OK, IDOK);
      Result := False;
      exit;
    end;
    if CompareVersions('{#MyAppVersion}', InstalledVersion) < 0 then begin
      Answer := SuppressibleMsgBox('A newer experimental desktop build is already installed. Downgrades are not supported.', mbError, MB_OK, IDOK);
      Result := False;
      exit;
    end;
  end;
  // Both apps open the same library. Its edition must not change underneath the browser edition.
  if RegQueryStringValue(HKLM64, 'Software\SentriFace\Edge', 'Edition', BrowserEdition) and
     (BrowserEdition <> '{#MyEdition}') then begin
    Answer := SuppressibleMsgBox('The installed SentriFace browser edition is a different edition. Install the matching experimental desktop app.', mbError, MB_OK, IDOK);
    Result := False;
  end;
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

function PowerShell(): String;
begin
  Result := ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe');
end;

// Only processes started from this installation. The browser edition is left alone.
function OwnProcessesFilter(): String;
begin
  Result := '@(Get-Process -Name ''SentriFaceEdgeDesktop'',''SentriFaceEdge'' -ErrorAction SilentlyContinue | ' +
    'Where-Object { $_.Path -and $_.Path.StartsWith(' + PsSingleQuoted(ExpandConstant('{app}\')) +
    ', [StringComparison]::OrdinalIgnoreCase) })';
end;

function QueryApplicationRunning(var Running: Boolean): Boolean;
var
  ResultCode: Integer;
begin
  Running := False;
  Result := Exec(PowerShell(),
    '-NoProfile -NonInteractive -Command "try { if (' + OwnProcessesFilter() + '.Count) { exit 10 } else { exit 0 } } catch { exit 20 }"',
    '', SW_HIDE, ewWaitUntilTerminated, ResultCode) and ((ResultCode = 0) or (ResultCode = 10));
  if Result then
    Running := (ResultCode = 10);
end;

function WaitForApplicationExit(TimeoutSeconds: Integer; var Exited: Boolean): Boolean;
var
  ResultCode: Integer;
begin
  Exited := False;
  Result := Exec(PowerShell(),
    '-NoProfile -NonInteractive -Command "try { $sw = [Diagnostics.Stopwatch]::StartNew(); while ($true) { ' +
    'if (-not ' + OwnProcessesFilter() + '.Count) { exit 0 }; if ($sw.Elapsed.TotalSeconds -ge ' + IntToStr(TimeoutSeconds) +
    ') { exit 10 }; Start-Sleep -Milliseconds 250 } } catch { exit 20 }"',
    '', SW_HIDE, ewWaitUntilTerminated, ResultCode) and ((ResultCode = 0) or (ResultCode = 10));
  if Result then
    Exited := (ResultCode = 0);
end;

// The backend's --request-shutdown helper signals the running backend of the user's
// library. It finishes admitted work, tells the desktop window and both exit.
function InvokeShutdownHelper(TimeoutSeconds: Integer; var HelperExitCode: Integer): Boolean;
var
  Script: String;
  ResultCode: Integer;
begin
  HelperExitCode := -1;
  Script :=
    '-NoProfile -NonInteractive -Command "try { ' +
    '$psi = New-Object Diagnostics.ProcessStartInfo; ' +
    '$psi.FileName = ' + PsSingleQuoted(ExpandConstant('{app}\{#MyBackendExe}')) + '; ' +
    '$psi.Arguments = ''--request-shutdown''; ' +
    '$psi.WorkingDirectory = ' + PsSingleQuoted(ExpandConstant('{app}\backend')) + '; ' +
    '$psi.UseShellExecute = $false; ' +
    '$psi.CreateNoWindow = $true; ' +
    '$p = [Diagnostics.Process]::Start($psi); ' +
    'if ($null -eq $p) { exit 125 }; ' +
    'if (-not $p.WaitForExit(' + IntToStr(TimeoutSeconds * 1000) + ')) { try { $p.Kill() } catch {}; exit 124 }; ' +
    'exit $p.ExitCode ' +
    '} catch { exit 125 }"';
  // The signal belongs to the signed-in user's library, so run it as that user when installing.
  if IsUninstaller() then
    Result := Exec(PowerShell(), Script, '', SW_HIDE, ewWaitUntilTerminated, ResultCode)
  else
    Result := ExecAsOriginalUser(PowerShell(), Script, '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  if Result then
    HelperExitCode := ResultCode;
end;

function RequestGracefulShutdown(var FailureReason: String): Boolean;
var
  Running, Exited: Boolean;
  ResultCode: Integer;
begin
  FailureReason := '';
  Result := False;
  if not QueryApplicationRunning(Running) then begin
    FailureReason := 'Setup could not check whether the SentriFace desktop app is running. Close it and try again.';
    exit;
  end;
  if not Running then begin
    Result := True;
    exit;
  end;
  if not FileExists(ExpandConstant('{app}\{#MyBackendExe}')) then begin
    FailureReason := 'The SentriFace desktop app is running but cannot be asked to close. Close it and try again.';
    exit;
  end;
  if not InvokeShutdownHelper(10, ResultCode) then begin
    FailureReason := 'Setup could not ask the SentriFace desktop app to close. Close it and try again.';
    exit;
  end;
  // 3: no service of this user's library accepted the signal (for example, the app runs for another account).
  if ResultCode = 3 then begin
    if WaitForApplicationExit(5, Exited) and Exited then begin
      Result := True;
      exit;
    end;
    FailureReason := 'The SentriFace desktop app is open for another Windows account or did not accept the request to close. Close it there and try again.';
    exit;
  end;
  if ResultCode <> 0 then begin
    FailureReason := 'The SentriFace desktop app did not accept the request to close (code ' + IntToStr(ResultCode) + '). Close it and try again.';
    exit;
  end;
  // Admitted work finishes first. Allow longer than the browser edition for the window to close.
  if not WaitForApplicationExit(30, Exited) then begin
    FailureReason := 'Setup could not confirm that the SentriFace desktop app closed. Close it and try again.';
    exit;
  end;
  if not Exited then begin
    FailureReason := 'The SentriFace desktop app is still finishing work after 30 seconds. Wait for it to close and try again.';
    exit;
  end;
  Result := True;
end;

function InstallRule(Executable, RuleName, DisplayName: String): Boolean;
var
  ResultCode: Integer;
begin
  Result := Exec(PowerShell(),
    '-NoProfile -NonInteractive -ExecutionPolicy Bypass -File "' + ExpandConstant('{tmp}\Install-OfflinePolicy.ps1') +
    '" -ExecutablePath "' + Executable + '" -RuleName ' + RuleName + ' -DisplayName "' + DisplayName +
    '" -DiagnosticLogPath "' + OfflinePolicyLog + '"',
    '', SW_HIDE, ewWaitUntilTerminated, ResultCode) and (ResultCode = 0);
end;

// One exact-program outbound block for the backend and one for the host. The host
// rule also covers every Chromium child process, which run from the same executable.
function InstallOfflinePolicy(): Boolean;
begin
  FirewallTouched := True;
  ExtractTemporaryFile('Install-OfflinePolicy.ps1');
  OfflinePolicyLog := ExpandConstant('{tmp}\SentriFaceEdgeDesktop-OfflinePolicy.log');
  Result := InstallRule(ExpandConstant('{app}\{#MyBackendExe}'), '{#MyBackendRule}',
      'SentriFace Edge Desktop (Experimental) service - deny outbound connections') and
    InstallRule(ExpandConstant('{app}\{#MyHostExe}'), '{#MyHostRule}',
      'SentriFace Edge Desktop (Experimental) window - deny outbound connections');
end;

procedure RemoveRules();
var
  ResultCode: Integer;
begin
  Exec(PowerShell(),
    '-NoProfile -NonInteractive -ExecutionPolicy Bypass -Command "' +
    'Get-NetFirewallRule -Name ''{#MyBackendRule}'',''{#MyHostRule}'' -ErrorAction SilentlyContinue | Remove-NetFirewallRule"',
    '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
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
    Result := 'SentriFace offline firewall setup or verification failed. Diagnostic log: ' + OfflinePolicyLog;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssDone then
    SetupCompleted := True;
end;

procedure DeinitializeSetup();
var
  Restored: Boolean;
begin
  if SetupCompleted or not FirewallTouched then exit;
  // Failed or cancelled: a previous installation keeps working rules, a new one leaves none.
  if PreviousInstallation and FileExists(ExpandConstant('{app}\{#MyHostExe}')) then
    Restored := InstallOfflinePolicy()
  else
    RemoveRules();
end;

function InitializeUninstall(): Boolean;
var
  ShutdownError: String;
  Answer: Integer;
begin
  Result := RequestGracefulShutdown(ShutdownError);
  if not Result then
    Answer := SuppressibleMsgBox(ShutdownError, mbError, MB_OK, IDOK);
end;
