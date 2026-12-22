[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$CommercialInstaller,
    [string]$PreviousInstaller,
    [string]$PythonExecutable = "python",
    [string]$DataDir = (Join-Path $env:LOCALAPPDATA "SentriFace"),
    [string]$InstallDir = (Join-Path $env:ProgramFiles "SentriFace Edge"),
    [string]$Workspace = (Join-Path $env:TEMP "sentriface-installer-rehearsal"),
    [string]$OwnerUsername = "fixture-owner",
    [string]$OwnerPassword = "fixture-owner-passphrase-1",
    [switch]$SkipInitialInstall,
    [ValidateSet("edge", "flex")][string]$Edition = "edge",
    [switch]$CleanAfter,
    [switch]$CreateSyntheticFixture
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$CommercialDigest = (Get-FileHash -LiteralPath $CommercialInstaller -Algorithm SHA256).Hash.ToLowerInvariant()
New-Item -ItemType Directory -Force -Path $Workspace | Out-Null

function Invoke-Setup([string]$Installer, [string]$Name, [switch]$ExpectFailure) {
    $log = Join-Path $Workspace "$Name-setup.log"
    $args = @("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/LOG=`"$log`"", "/DIR=`"$InstallDir`"")
    $process = Start-Process -FilePath (Resolve-Path $Installer) -ArgumentList $args -Wait -PassThru
    if ($ExpectFailure) {
        if ($process.ExitCode -eq 0) { throw "$Name unexpectedly succeeded; downgrade refusal failed" }
        return
    }
    if ($process.ExitCode -ne 0) { throw "$Name failed with exit code $($process.ExitCode); see $log" }
}

function Invoke-Uninstall([string]$Name) {
    $uninstaller = Get-ChildItem -LiteralPath $InstallDir -Filter "unins*.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $uninstaller) { throw "Uninstaller not found in $InstallDir" }
    $log = Join-Path $Workspace "$Name-uninstall.log"
    $args = @("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/LOG=`"$log`"")
    $process = Start-Process -FilePath $uninstaller.FullName -ArgumentList $args -Wait -PassThru
    if ($process.ExitCode -ne 0) { throw "Uninstall failed with exit code $($process.ExitCode); see $log" }
}

function Save-State([string]$Name) {
    $output = Join-Path $Workspace "$Name.json"
    & $PythonExecutable (Join-Path $Root "scripts\capture_installation_state.py") --data-dir $DataDir --output $output | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Could not capture installation state $Name" }
    return $output
}

function Compare-State([string]$Before, [string]$After, [string]$Name) {
    $report = Join-Path $Workspace "$Name-comparison.json"
    & $PythonExecutable (Join-Path $Root "scripts\compare_installation_snapshots.py") $Before $After --report $report
    if ($LASTEXITCODE -ne 0) { throw "Data preservation comparison failed for $Name; see $report" }
}

function Assert-Populated([string]$Snapshot) {
    $state = Get-Content -Raw -LiteralPath $Snapshot | ConvertFrom-Json
    if (-not $state.tables.persons -or $state.tables.persons.row_count -lt 3) {
        throw "The installation is not a populated synthetic library. Populate disposable people/events/notes/relationships/media first, then rerun with -SkipInitialInstall. Never use real operator data."
    }
}


function Assert-OfflinePolicy([string]$Executable) {
    $rule = Get-NetFirewallRule -Name "SentriFaceEdge-BlockOutbound" -PolicyStore ActiveStore -ErrorAction SilentlyContinue
    if (-not $rule) { throw "SentriFace outbound firewall rule is missing while the application is installed" }
    $program = [Environment]::ExpandEnvironmentVariables(($rule | Get-NetFirewallApplicationFilter).Program)
    if ([IO.Path]::GetFullPath($program) -ine [IO.Path]::GetFullPath($Executable)) {
        throw "SentriFace outbound firewall rule is not bound to the exact installed executable"
    }
}

function Assert-LicenseEnforcement() {
    $base = "http://127.0.0.1:8765"
    $page = Invoke-WebRequest -UseBasicParsing -Uri "$base/" -TimeoutSec 10
    $match = [regex]::Match($page.Content, 'name="sentriface-session-token" content="([^"]+)"')
    if (-not $match.Success) { throw "Could not establish a local UI session for licensing verification" }
    $headers = @{ "X-SentriFace-Session" = $match.Groups[1].Value }
    $webSession = New-Object Microsoft.PowerShell.Commands.WebRequestSession
    $loginBody = [Text.Encoding]::UTF8.GetBytes((@{ username = $OwnerUsername; password = $OwnerPassword } | ConvertTo-Json))
    Invoke-RestMethod -Uri "$base/api/auth/login" -Method Post -Headers $headers -WebSession $webSession -ContentType "application/json" -Body $loginBody -TimeoutSec 10 | Out-Null
    $license = Invoke-RestMethod -Uri "$base/api/license/status" -Headers $headers -WebSession $webSession -TimeoutSec 10
    if (-not $license.enforced -or $license.licensed) { throw "Packaged licensing is not enforced for an unlicensed installation" }
    $model = Invoke-RestMethod -Uri "$base/api/models/status" -Headers $headers -WebSession $webSession -TimeoutSec 10
    if ($model.ready -or $model.active_bundle) { throw "Commercial BYOM unexpectedly activated a model" }
    if ($CreateSyntheticFixture -and $model.error_code -ne "model_file_missing") {
        throw "The untouched legacy payload must leave the installed app in ordinary BYOM setup"
    }
    try {
        Invoke-RestMethod -Uri "$base/api/persons" -Headers $headers -WebSession $webSession -TimeoutSec 10 | Out-Null
        throw "Unlicensed ordinary person read unexpectedly succeeded"
    } catch {
        $response = $_.Exception.Response
        if (-not $response -or [int]$response.StatusCode -ne 402) { throw }
    }
}

function Invoke-AppBriefly([int]$Seconds = 25) {
    $exe = Join-Path $InstallDir "SentriFaceEdge.exe"
    if (-not (Test-Path -LiteralPath $exe)) { throw "Installed executable is missing: $exe" }
    $previousDataDir = $env:SENTRIFACE_DATA_DIR
    $env:SENTRIFACE_DATA_DIR = $DataDir
    try {
        $process = Start-Process -FilePath $exe -WorkingDirectory $InstallDir -PassThru
        Start-Sleep -Seconds $Seconds
        if (-not $process -or $process.HasExited) { throw "Installed application exited before the rehearsal could verify operation" }
        Assert-OfflinePolicy $exe
        Assert-LicenseEnforcement
        & $exe --request-shutdown | Out-Null
        $deadline = (Get-Date).AddSeconds(15)
        while (-not $process.HasExited -and (Get-Date) -lt $deadline) { Start-Sleep -Milliseconds 500 }
        $process.Refresh()
        if (-not $process.HasExited) { throw "Installed application did not shut down gracefully after --request-shutdown" }
    } finally {
        if ($null -eq $previousDataDir) { Remove-Item Env:SENTRIFACE_DATA_DIR -ErrorAction SilentlyContinue } else { $env:SENTRIFACE_DATA_DIR = $previousDataDir }
    }
}

if (-not $SkipInitialInstall) {
    Invoke-Setup $CommercialInstaller "01-fresh-commercial"
}
if ($CreateSyntheticFixture) {
    & $PythonExecutable (Join-Path $Root "scripts\create_synthetic_installation_fixture.py") --data-dir $DataDir --edition $Edition | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Could not create the disposable synthetic fixture" }
}
if ($CreateSyntheticFixture) {
    $legacyDirectory = Join-Path $InstallDir "bundled-models"
    $legacyFile = Join-Path $legacyDirectory "det_500m.onnx"
    New-Item -ItemType Directory -Path $legacyDirectory -ErrorAction Stop | Out-Null
    [IO.File]::WriteAllText($legacyFile, "Inert local fixture. This file is not a recognition model.")
    $legacyDigest = (Get-FileHash -LiteralPath $legacyFile -Algorithm SHA256).Hash
}
$baseline = Save-State "01-baseline"
Assert-Populated $baseline

Invoke-Setup $CommercialInstaller "02-repair-commercial"
$repair = Save-State "02-after-repair"
Compare-State $baseline $repair "repair"

Invoke-Uninstall "07-uninstall"
if (-not (Test-Path -LiteralPath (Join-Path $DataDir "sentriface.db"))) { throw "Uninstall removed the encrypted user database" }
Invoke-Setup $CommercialInstaller "08-reinstall-commercial"
Invoke-AppBriefly
$reinstalled = Save-State "08-after-reinstall"
Compare-State $repair $reinstalled "reinstall-reconnect"
if ($CreateSyntheticFixture -and (Get-FileHash -LiteralPath $legacyFile -Algorithm SHA256).Hash -ne $legacyDigest) {
    throw "Legacy sibling payload changed during BYOM repair, uninstall or reinstall"
}

if ($PreviousInstaller) {
    Invoke-Setup $PreviousInstaller "09-downgrade" -ExpectFailure
} else {
    $uninstallKeyPath = "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\{9B86BE35-3E8F-47F0-A9C2-A4CF4933B985}_is1"
    if (-not (Test-Path -LiteralPath $uninstallKeyPath)) { throw "Installed-version registry key is missing for downgrade rehearsal" }
    $originalVersion = (Get-ItemProperty -LiteralPath $uninstallKeyPath -Name DisplayVersion).DisplayVersion
    Set-ItemProperty -LiteralPath $uninstallKeyPath -Name DisplayVersion -Value "9999.0.0"
    try {
        Invoke-Setup $CommercialInstaller "09-downgrade" -ExpectFailure
    } finally {
        Set-ItemProperty -LiteralPath $uninstallKeyPath -Name DisplayVersion -Value $originalVersion
    }
}

$scenarios = @()
if ($SkipInitialInstall) {
    $scenarios += "prepopulated-installation-reused"
} else {
    $scenarios += "fresh-commercial-install"
}
foreach ($scenario in @(
    "same-version-commercial-repair-before-model-activation",
    "uninstall-preserving-user-data",
    "reinstall-reconnection",
    "licensing-enforcement",
    "offline-firewall-policy",
    "incompatible-downgrade-refusal"
)) { $scenarios += $scenario }

if ($CreateSyntheticFixture) {
    $scenarios += "legacy-sibling-payload-preserved-and-ignored"
    & $PythonExecutable (Join-Path $Root "scripts\check_installed_recovery.py") (Join-Path $InstallDir "SentriFaceEdge.exe") $Edition
    if ($LASTEXITCODE -ne 0) { throw "Installed same-machine recovery failed" }
    $scenarios += "same-machine-safety-copy-and-kit"
}

$summary = [ordered]@{
    contract = "sentriface.installer-lifecycle-rehearsal"
    contract_version = 1
    status = "PASS"
    commercial_installer_sha256 = $CommercialDigest
    application_sha256 = (Get-FileHash -LiteralPath (Join-Path $InstallDir "SentriFaceEdge.exe") -Algorithm SHA256).Hash.ToLowerInvariant()
    scenarios = @($scenarios)
    not_automated = @(
        "interrupted-or-failed-installation",
        "deliberately-failed-database-migration",
        "upgrade-from-a-supported-earlier-release"
    )
}
$summaryPath = Join-Path $Workspace "installer-lifecycle-rehearsal.json"
[IO.File]::WriteAllText($summaryPath, ($summary | ConvertTo-Json -Depth 5) + "`n", [Text.Encoding]::ASCII)

if ($CleanAfter) { Invoke-Uninstall "10-cleanup" }
Write-Host "Installer lifecycle rehearsal passed. Evidence: $Workspace"
Write-Host "Not automated here: interrupted installation, deliberately failed migration, and supported-earlier-release upgrade rehearsal; record those separately before release acceptance."
