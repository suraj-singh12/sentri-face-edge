<#
.SYNOPSIS
    Reusable Windows entry point for authorized Phase 2 independent cohort
    acquisition and preparation (#211 / #213).

.DESCRIPTION
    Creates or reuses an isolated Python virtual environment outside the
    repository, enforces owner-only NTFS permissions on an approved private
    data directory outside Git, and runs scripts/prepare_independent.py.
    Restarting reuses verified archives, extracted files, and venv packages
    without re-downloading or reprocessing completed inputs.

    Requires a custodian-reviewed plan.json in -PrivateDir. Never fabricates
    authorization, custody declarations, participant labels, or exclusion
    receipts, and never fetches restricted InsightFace baseline weights.

.EXAMPLE
    .\scripts\prepare_independent.ps1 -PrivateDir C:\sfe-private\cohort-01

.EXAMPLE
    .\scripts\prepare_independent.ps1 -PrivateDir C:\sfe-private\cohort-01 -PrepareModels
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$PrivateDir,

    [string]$VenvDir = "C:\sfe-trial-venv",

    [string]$Python = "py -3.12",

    [switch]$SkipInstall,

    [switch]$PrepareModels
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$PrivatePath = [System.IO.Path]::GetFullPath($PrivateDir)
$VenvPath = [System.IO.Path]::GetFullPath($VenvDir)

function Test-InsideRepo {
    param([string]$Candidate, [string]$Root)
    $normCand = $Candidate.TrimEnd('\') + '\'
    $normRoot = $Root.TrimEnd('\') + '\'
    return $normCand.StartsWith($normRoot, [System.StringComparison]::OrdinalIgnoreCase)
}

if (Test-InsideRepo -Candidate $PrivatePath -Root $RepoRoot) {
    throw "PrivateDir must be outside the Git repository: $PrivatePath"
}
if (Test-InsideRepo -Candidate $VenvPath -Root $RepoRoot) {
    throw "VenvDir must be outside the Git repository: $VenvPath"
}

$probe = $PrivatePath
while ($probe) {
    if (Test-Path (Join-Path $probe ".git")) {
        throw "PrivateDir cannot reside inside any Git repository: $PrivatePath"
    }
    $parent = Split-Path -Parent $probe
    if ($parent -eq $probe) { break }
    $probe = $parent
}

if (-not (Test-Path $PrivatePath)) {
    New-Item -ItemType Directory -Path $PrivatePath -Force | Out-Null
}
$privateItem = Get-Item -LiteralPath $PrivatePath -Force
if ($privateItem.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
    throw "PrivateDir cannot be a symlink or junction: $PrivatePath"
}

# Restrict PrivateDir to the current user (owner-only NTFS ACL).
$owner = "$env:USERDOMAIN\$env:USERNAME"
& icacls $PrivatePath /inheritance:r /grant:r "${owner}:(OI)(CI)F" | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "Failed to apply owner-only ACL to $PrivatePath"
}

$planPath = Join-Path $PrivatePath "plan.json"
if (-not (Test-Path -LiteralPath $planPath)) {
    throw "Missing custodian-reviewed plan.json at $planPath. See docs/model-neutrality/INDEPENDENT.md (Section I4)."
}

# Resolve Python launcher command (supports "py -3.12" or a direct exe path).
$pyParts = $Python -split '\s+'
$pyExe = $pyParts[0]
$pyArgs = @()
if ($pyParts.Length -gt 1) {
    $pyArgs = $pyParts[1..($pyParts.Length - 1)]
}

$venvPython = Join-Path $VenvPath "Scripts\python.exe"
if (-not (Test-Path -LiteralPath $venvPython)) {
    Write-Host "Creating isolated virtual environment at $VenvPath ..."
    & $pyExe @pyArgs -m venv $VenvPath
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to create virtual environment using '$Python'. Ensure Python 3.12 is installed."
    }
}

$stampFile = Join-Path $VenvPath ".sfe-phase2-installed"
if (-not $SkipInstall -and -not (Test-Path -LiteralPath $stampFile)) {
    Write-Host "Installing Phase 2 intake and evaluation dependencies ..."
    $reqTest = Join-Path $RepoRoot "requirements-test.txt"
    & $venvPython -m pip install -r $reqTest onnxruntime requests pynacl argon2-cffi keyring psutil
    if ($LASTEXITCODE -ne 0) {
        throw "Dependency installation failed."
    }
    Set-Content -LiteralPath $stampFile -Value (Get-Date).ToUniversalTime().ToString("o") -Encoding ASCII
}

$env:PYTHONPATH = Join-Path $RepoRoot "src"
$env:OPENBLAS_NUM_THREADS = "1"
$env:OMP_NUM_THREADS = "1"

if ($PrepareModels) {
    $weightsDir = Join-Path $PrivatePath "weights"
    Write-Host "Verifying/preparing pinned YuNet + AuraFace candidate weights in $weightsDir ..."
    & $venvPython (Join-Path $RepoRoot "scripts\prepare_phase2_models.py") $weightsDir
    if ($LASTEXITCODE -ne 0) {
        throw "Candidate model preparation failed."
    }
}

Write-Host "Running resumable private cohort intake for $PrivatePath ..."
& $venvPython (Join-Path $RepoRoot "scripts\prepare_independent.py") $PrivatePath
if ($LASTEXITCODE -ne 0) {
    throw "prepare_independent.py failed with exit code $LASTEXITCODE"
}

Write-Host ""
Write-Host "Intake complete. Next steps (Section I2 of docs/model-neutrality/INDEPENDENT.md):"
Write-Host "  1. Review exclusions.json, inventory.json, and screening.json privately."
Write-Host "  2. Freeze protocol lock before any inference:"
Write-Host "     & `"$venvPython`" `"$RepoRoot\qa-evidence\phase2\validate.py`" `"$PrivatePath\manifest.json`" `"$PrivatePath\protocol.lock`" --freeze"
Write-Host "  3. Run candidate-only (candidate_090 exploratory_080) or full (+ baseline if #212 cleared) arms per split and locked gallery size."
