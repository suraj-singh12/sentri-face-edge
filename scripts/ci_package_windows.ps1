[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)]
    [ValidateSet("commercial", "research", "dual")]
    [string]$Scope,
    [switch]$FormalCommercial,
    [string]$CommercialReference
)

$ErrorActionPreference = "Stop"
if (($FormalCommercial -and $Scope -ne "commercial") -or ($CommercialReference -and $Scope -ne "dual")) {
    throw "Invalid edition acceptance mode."
}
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
$scratch = Join-Path $env:RUNNER_TEMP ("sentriface-acceptance-" + [guid]::NewGuid())
[string[]]$variants = switch ($Scope) {
    "commercial" { "Commercial" }
    "research" { "Research" }
    "dual" {
        "Commercial"
        "Research"
    }
}
$build = @("-NoProfile", "-File", ".\build_release.ps1", "-InstallerVariants")
$build += $(if ($CommercialReference) { "Research" } elseif ($Scope -eq "dual") { "Both" } else { $variants[0] })
if ($CommercialReference) { $build += @("-CommercialReference", $CommercialReference) }
if ($FormalCommercial) { $build += "-RecordPayload" }

try {
    if ($Scope -eq "dual" -or $Scope -eq "commercial") {
        # The lifecycle harness needs product dependencies after the build.
        # Provision one isolated, locked environment for both operations.
        $releaseEnvironment = Join-Path $scratch "release-venv"
        $releasePython = Join-Path $releaseEnvironment "Scripts\python.exe"
        Invoke-Stage "Create isolated release environment" "python" @("-m", "venv", $releaseEnvironment)
        Invoke-Stage "Install exact release dependency lock" $releasePython @(
            "-m", "pip", "install", "--disable-pip-version-check", "--retries", "5",
            "--timeout", "120", "--requirement", "requirements-release.lock"
        )
        $build += @("-UseExistingEnvironment", "-PythonExecutable", $releasePython)
    }
    Invoke-Stage "Build unsigned acceptance installer" "powershell" $build

    foreach ($variant in $variants) {
        $key = $variant.ToLowerInvariant()
        $installer = Join-Path $dist "SentriFaceEdge-$version-$variant-x64.exe"
        $report = "installed-inspection-$key.json"
        $inspection = @(
            "-NoProfile", "-File", ".\scripts\inspect_installed_variant.ps1",
            "-Variant", $variant, "-Installer", $installer,
            "-InstallDir", (Join-Path $scratch "inspect-$key"),
            "-ReportPath", (Join-Path $public $report)
        )
        if ($Scope -eq "commercial") {
            $inspection += @("-PayloadManifest", (Join-Path $dist "commercial-payload.json"), "-ExactCleanCommercial")
        } elseif ($CommercialReference) {
            $inspection += @("-PayloadManifest", (Join-Path $CommercialReference "commercial-payload.json"))
        }
        Invoke-Stage "Inspect installed $variant artifact" "powershell" $inspection
        $env:SENTRIFACE_CI_VARIANT = $variant
        Invoke-Stage "Verify $variant installer publication inputs" "python" @("scripts\prepare_ci_installer.py")
        Copy-Item -LiteralPath (Join-Path $public $report) -Destination $dist
    }

    if ($Scope -in @("dual", "commercial")) {
        $rehearsal = Join-Path $scratch "lifecycle"
        try {
            $lifecycle = @(
                "-NoProfile", "-ExecutionPolicy", "Bypass",
                "-File", ".\scripts\rehearse_windows_installer_lifecycle.ps1",
                "-CommercialInstaller", (Join-Path $dist "SentriFaceEdge-$version-Commercial-x64.exe"),
                "-PythonExecutable", $releasePython, "-Workspace", $rehearsal, "-CreateSyntheticFixture"
            )
            if ($Scope -eq "dual") {
                $lifecycle += @("-ResearchInstaller", (Join-Path $dist "SentriFaceEdge-$version-Research-x64.exe"))
            }
            Invoke-Stage "Run populated installer lifecycle rehearsal" "powershell" $lifecycle
        } finally {
            if (Test-Path -LiteralPath $rehearsal) {
                foreach ($pattern in @("*-comparison.json", "installer-lifecycle-rehearsal.json")) {
                    Get-ChildItem -LiteralPath $rehearsal -File -Filter $pattern | Copy-Item -Destination $public
                }
            }
        }
    }
} finally {
    if (Test-Path -LiteralPath $scratch) {
        Remove-Item -LiteralPath $scratch -Recurse -Force
    }
}
