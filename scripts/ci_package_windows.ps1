[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)]
    [ValidateSet("commercial")]
    [string]$Scope,
    [ValidateSet("edge", "flex")][string]$Edition = "edge",
    [switch]$FormalCommercial
)

$ErrorActionPreference = "Stop"
if ($env:RUNNER_ENVIRONMENT -ne "github-hosted" -or -not $env:RUNNER_TEMP) {
    throw "Installer acceptance requires a disposable GitHub-hosted runner."
}

function Invoke-Stage([string]$Name, [string]$Command, [string[]]$Arguments) {
    Write-Host "==> $Name"
    $elapsed = [Diagnostics.Stopwatch]::StartNew()
    try {
        & $Command @Arguments
        if ($LASTEXITCODE -ne 0) {
            throw "$Name failed with exit code $LASTEXITCODE."
        }
    } finally {
        Write-Host ("CI acceptance stage elapsed: {0:F1}s ({1})" -f $elapsed.Elapsed.TotalSeconds, $Name)
    }
}

$version = & python -c "import runpy; print(runpy.run_path('src/sentriface/_version.py')['APP_VERSION'])"
if ($LASTEXITCODE -ne 0 -or $version -notmatch '^[0-9]+\.[0-9]+\.[0-9]+$') {
    throw "Could not read the authoritative candidate version."
}
$dist = Join-Path "dist\windows-x64" $version
$public = "qa-fixtures\installer-public"
$stem = "SentriFaceEdge"
if ($Edition -eq "flex") {
    $dist = Join-Path "dist\flex\windows-x64" $version
    $public = "qa-fixtures\installer-flex"
    $stem = "SentriFaceEdgeFlex"
}
$scratch = Join-Path $env:RUNNER_TEMP ("sentriface-acceptance-" + [guid]::NewGuid())
$build = @("-NoProfile", "-File", ".\build_release.ps1", "-Edition", $Edition)
if ($FormalCommercial) { $build += "-RecordPayload" }

try {
    # Use one isolated, locked environment for the build and lifecycle.
    $releaseEnvironment = Join-Path $scratch "release-venv"
    $releasePython = Join-Path $releaseEnvironment "Scripts\python.exe"
    Invoke-Stage "Create isolated release environment" "python" @("-m", "venv", $releaseEnvironment)
    Invoke-Stage "Install exact release dependency lock" $releasePython @(
        "-m", "pip", "install", "--disable-pip-version-check", "--retries", "5",
        "--timeout", "120", "--requirement", "requirements-release.lock"
    )
    $build += @("-UseExistingEnvironment", "-PythonExecutable", $releasePython)
    Invoke-Stage "Build unsigned acceptance installer" "powershell" $build

    $installer = Join-Path $dist "$stem-$version-x64.exe"
    $report = "installed-inspection-commercial.json"
    $inspection = @(
        "-NoProfile", "-File", ".\scripts\inspect_installed_variant.ps1",
        "-Variant", "Commercial", "-Installer", $installer,
        "-InstallDir", (Join-Path $scratch "inspect-commercial"),
        "-ReportPath", (Join-Path $public $report),
        "-PayloadManifest", (Join-Path $dist "commercial-payload.json"), "-ExactCleanCommercial"
    )
    Invoke-Stage "Inspect installed Commercial BYOM artifact" "powershell" $inspection
    $env:SENTRIFACE_CI_VARIANT = "Commercial"
    Invoke-Stage "Verify Commercial installer publication inputs" "python" @("scripts\prepare_ci_installer.py", "--edition", $Edition)
    Copy-Item -LiteralPath (Join-Path $public $report) -Destination $dist

    $rehearsal = Join-Path $scratch "lifecycle"
    try {
        $lifecycle = @(
            "-NoProfile", "-ExecutionPolicy", "Bypass",
            "-File", ".\scripts\rehearse_windows_installer_lifecycle.ps1",
            "-CommercialInstaller", (Join-Path $dist "$stem-$version-x64.exe"),
            "-PythonExecutable", $releasePython, "-Workspace", $rehearsal, "-CreateSyntheticFixture",
            "-InstallDir", (Join-Path $scratch "lifecycle-app"),
            "-Edition", $Edition, "-DataDir", (Join-Path $scratch "data"), "-CleanAfter"
        )
        Invoke-Stage "Run populated installer lifecycle rehearsal" "powershell" $lifecycle
    } finally {
        if (Test-Path -LiteralPath $rehearsal) {
            foreach ($pattern in @("*-comparison.json", "installer-lifecycle-rehearsal.json")) {
                Get-ChildItem -LiteralPath $rehearsal -File -Filter $pattern | Copy-Item -Destination $public
            }
        }
    }
} finally {
    if (Test-Path -LiteralPath $scratch) {
        Remove-Item -LiteralPath $scratch -Recurse -Force
    }
}
