[CmdletBinding()]
param(
    [switch]$DevelopmentBuild,
    [string]$ReferenceRuntimeDirectory,
    [switch]$ProductionRelease,
    [switch]$UseExistingEnvironment,
    [string]$PythonExecutable = "python",
    [string]$DetectorTestModel = $env:SENTRIFACE_RELEASE_TEST_DETECTOR,
    [string]$RecognizerTestModel = $env:SENTRIFACE_RELEASE_TEST_RECOGNIZER,
    [string]$SignToolPath = $env:SENTRIFACE_SIGNTOOL,
    [string]$CertificateThumbprint = $env:SENTRIFACE_SIGNING_THUMBPRINT,
    [string]$CertificateSubject = $env:SENTRIFACE_SIGNING_SUBJECT,
    [ValidateSet("CurrentUser", "LocalMachine")]
    [string]$CertificateStoreLocation = $(
        if ($env:SENTRIFACE_SIGNING_STORE) { $env:SENTRIFACE_SIGNING_STORE } else { "CurrentUser" }
    ),
    [string]$TimestampUrl = $env:SENTRIFACE_TIMESTAMP_URL,
    [string]$InnoCompiler = $env:SENTRIFACE_ISCC,
    [ValidateSet("Commercial")]
    [string]$InstallerVariants = "Commercial",
    [ValidateSet("edge", "flex")]
    [string]$Edition = "edge",
    [switch]$RecordPayload,
    # Experimental Electron desktop installer (#236 W3). Unsigned engineering build only.
    [switch]$DesktopExperimental
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root
if ($DevelopmentBuild -and $ProductionRelease) {
    throw "-DevelopmentBuild and -ProductionRelease cannot be combined."
}
$CandidateBuild = -not $ProductionRelease
$Edition = $Edition.ToLowerInvariant()
$Product = if ($Edition -eq "flex") { "SentriFace Edge Flex" } else { "SentriFace Edge" }
$Stem = $Product.Replace(" ", "")
if ($DesktopExperimental -and $ProductionRelease) {
    throw "The experimental desktop build is never a production release."
}
if ($ReferenceRuntimeDirectory) {
    if (-not $DevelopmentBuild -or $ProductionRelease) {
        throw "Reference runtime matching is restricted to development qualification."
    }
    # Pin only the two x64 dependencies that differed from the sealed pilot.
    $ReferenceRuntime = @{
        "msvcp140.dll" = "59d325227321d52b9a523ea401ce6787a5d59f78229a0ff3a6f124e5d3445685"
        "msvcp140_1.dll" = "1c6522f4d005539109aa040f063659704bfda94a224142f50942573cfbcf7ec9"
    }
    foreach ($Name in $ReferenceRuntime.Keys) {
        $SourceDll = Join-Path $ReferenceRuntimeDirectory $Name
        if ((Get-FileHash -LiteralPath $SourceDll -Algorithm SHA256).Hash -ne $ReferenceRuntime[$Name] -or
            (Get-AuthenticodeSignature -LiteralPath $SourceDll).Status -ne 'Valid') {
            throw "Invalid reference runtime input: $Name"
        }
    }
}
$AnySigningInput = [bool]($SignToolPath -or $CertificateThumbprint -or $CertificateSubject)
$SigningAvailable = [bool]($SignToolPath -and $CertificateThumbprint -and $CertificateSubject)
if ($AnySigningInput -and -not $SigningAvailable) {
    throw "Signing requires SignTool, an exact certificate thumbprint, and the expected signer subject."
}

function Remove-ControlledDirectory([string]$Path) {
    $resolvedRoot = [IO.Path]::GetFullPath($Root).TrimEnd(
        [IO.Path]::DirectorySeparatorChar,
        [IO.Path]::AltDirectorySeparatorChar
    )
    $resolvedTarget = [IO.Path]::GetFullPath($Path).TrimEnd(
        [IO.Path]::DirectorySeparatorChar,
        [IO.Path]::AltDirectorySeparatorChar
    )
    $prefix = $resolvedRoot + [IO.Path]::DirectorySeparatorChar
    if (
        $resolvedTarget -eq $resolvedRoot -or
        -not $resolvedTarget.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)
    ) {
        throw "Refusing to remove a directory outside the repository: $resolvedTarget"
    }
    if (Test-Path -LiteralPath $resolvedTarget) {
        Remove-Item -LiteralPath $resolvedTarget -Recurse -Force
    }
}

function Invoke-Checked([string]$Stage, [scriptblock]$Action) {
    Write-Host ""
    Write-Host "==> $Stage"
    & $Action
    if ($LASTEXITCODE -ne 0) {
        throw "$Stage failed with exit code $LASTEXITCODE."
    }
}

function Invoke-Sign([string]$Path) {
    if (-not $SigningAvailable) {
        if ($ProductionRelease) {
            throw "Production release signing inputs are required."
        }
        return
    }
    $signArguments = @("sign", "/s", "My", "/sha1", $CertificateThumbprint, "/fd", "SHA256")
    if ($CertificateStoreLocation -eq "LocalMachine") {
        $signArguments += "/sm"
    }
    if ($TimestampUrl) {
        $signArguments += @("/tr", $TimestampUrl, "/td", "SHA256")
    }
    $signArguments += $Path
    & $SignToolPath @signArguments
    if ($LASTEXITCODE -ne 0) {
        throw "Authenticode signing failed for $(Split-Path -Leaf $Path)."
    }
    & $SignToolPath verify /pa /all $Path
    if ($LASTEXITCODE -ne 0) {
        throw "Authenticode verification failed for $(Split-Path -Leaf $Path)."
    }
    $signature = Get-AuthenticodeSignature -LiteralPath $Path
    if (
        $signature.Status -ne [System.Management.Automation.SignatureStatus]::Valid -or
        -not $signature.SignerCertificate -or
        $signature.SignerCertificate.Thumbprint -ne $CertificateThumbprint -or
        $signature.SignerCertificate.Subject -ne $CertificateSubject
    ) {
        throw "Authenticode signer or trust verification failed for $(Split-Path -Leaf $Path)."
    }
}

function Assert-SigningCertificate {
    if (-not $SigningAvailable) {
        return
    }
    $normalizedThumbprint = $CertificateThumbprint.Replace(" ", "").ToUpperInvariant()
    if ($normalizedThumbprint -notmatch '^[0-9A-F]{40,64}$') {
        throw "The configured signing certificate thumbprint is invalid."
    }
    $script:CertificateThumbprint = $normalizedThumbprint
    $certificatePath = "Cert:\$CertificateStoreLocation\My\$normalizedThumbprint"
    $certificate = Get-Item -LiteralPath $certificatePath -ErrorAction Stop
    $codeSigningOid = "1.3.6.1.5.5.7.3.3"
    $hasCodeSigningEku = @($certificate.EnhancedKeyUsageList) |
        Where-Object { [string]$_.ObjectId -eq $codeSigningOid }
    if (
        -not $certificate.HasPrivateKey -or
        $certificate.Subject -ne $CertificateSubject -or
        -not $hasCodeSigningEku -or
        $certificate.NotBefore -gt (Get-Date) -or
        $certificate.NotAfter -le (Get-Date)
    ) {
        throw "The configured signing identity does not satisfy the exact subject, private-key, Code Signing EKU, and validity requirements."
    }
    if (-not ($certificate.PublicKey.Oid.Value -in @("1.2.840.113549.1.1.1", "1.2.840.113549.1.1.11"))) {
        throw "The configured signing certificate must use RSA."
    }
    $rsa = [Security.Cryptography.X509Certificates.RSACertificateExtensions]::GetRSAPrivateKey(
        $certificate
    )
    try {
        if (-not ($rsa -is [Security.Cryptography.RSACng]) -or $rsa.KeySize -lt 2048) {
            throw "The configured signing identity must use an RSA CNG key of at least 2048 bits."
        }
        if (
            ($rsa.Key.ExportPolicy -band [Security.Cryptography.CngExportPolicies]::AllowExport) -ne 0 -or
            ($rsa.Key.ExportPolicy -band [Security.Cryptography.CngExportPolicies]::AllowPlaintextExport) -ne 0
        ) {
            throw "The configured signing identity private key must be non-exportable."
        }
    } finally {
        if ($rsa) { $rsa.Dispose() }
    }
}

if (
    -not [Environment]::Is64BitOperatingSystem -or
    [Runtime.InteropServices.RuntimeInformation]::OSArchitecture -ne
        [Runtime.InteropServices.Architecture]::X64
) {
    throw "The supported release target is Windows x86-64 / AMD64 only."
}

$VersionSource = Get-Content -LiteralPath "src\sentriface\_version.py" -Raw
if ($VersionSource -notmatch 'APP_VERSION\s*=\s*"([0-9]+\.[0-9]+\.[0-9]+)"') {
    throw "The authoritative application version is invalid."
}
$Version = $Matches[1]
$VersionQuad = "$Version.0"
$ExpectedTags = @("rc-v$Version", "release-v$Version")
# GitHub Actions checks out a detached HEAD. PowerShell returns $null for
# a native command with no output; never call .Trim() on that result.
# Candidate builds can run detached, but production tags/signatures remain strict.
$BranchOutput = @(git branch --show-current)
if ($LASTEXITCODE -ne 0) {
    throw "Git branch inspection failed."
}
$Branch = ""
if ($BranchOutput.Count -gt 0 -and $null -ne $BranchOutput[0]) {
    $Branch = ([string]$BranchOutput[0]).Trim()
}

if ($ProductionRelease) {
    if (git status --porcelain) {
        throw "Production release builds require a clean working tree."
    }
    $TagsAtHead = @(git tag --points-at HEAD)
    $AcceptedTagsAtHead = @($TagsAtHead | Where-Object { $_ -in $ExpectedTags })
    if ($LASTEXITCODE -ne 0 -or $AcceptedTagsAtHead.Count -ne 1) {
        throw "Production release builds require exactly one accepted tag: $($ExpectedTags -join ' or ')."
    }
    if (-not $SigningAvailable) {
        throw "Production release builds require SignTool, certificate thumbprint, and expected signer subject."
    }
} elseif ($Branch -notlike "release-*") {
    Write-Warning "Candidate builds are intended for a release-* branch; current branch is '$Branch'."
}

if (-not (Test-Path -LiteralPath "requirements-release.lock" -PathType Leaf)) {
    throw "requirements-release.lock is missing."
}
if (-not (Test-Path -LiteralPath "frontend\package-lock.json" -PathType Leaf)) {
    throw "frontend/package-lock.json is missing; npm ci cannot reproduce the UI."
}
if (-not $InnoCompiler) {
    $InnoCompiler = "C:\Program Files\Inno Setup 7\ISCC.exe"
}
if (-not (Test-Path -LiteralPath $InnoCompiler -PathType Leaf)) {
    throw "The Inno Setup 7 compiler was not found. Install the x64 edition or set SENTRIFACE_ISCC."
}
# ISCC's executable resource is 0.0.0.0 even in Inno Setup 7.1.0.
# The supported /? command reports the compiler's major version in its banner
# (including Inno Setup 7.0, which does not support --version).
# Help is written to stderr; only the identifying banner on stdout is needed.
$InnoQueryErrorPreference = $ErrorActionPreference
try {
    # Windows PowerShell 5.1 turns native stderr into ErrorRecords even when
    # redirected. Judge this query by its exit code and banner, not help text.
    $ErrorActionPreference = "Continue"
    $InnoBannerOutput = @(& $InnoCompiler /? 2>$null)
    $InnoHelpExitCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $InnoQueryErrorPreference
}
$InnoBanners = @($InnoBannerOutput | Where-Object {
    [string]$_ -match '^Inno Setup [0-9]+(?:\.[0-9]+)*(?: \(32-bit\))? Command-Line Compiler$'
})
if ($InnoHelpExitCode -ne 0 -or $InnoBanners.Count -ne 1) {
    throw "The configured Inno compiler did not report a valid compiler banner."
}
$InnoBanner = [string]$InnoBanners[0]
if ($InnoBanner -notmatch '^Inno Setup (?<Major>[0-9]+)' -or [int]$Matches.Major -lt 7) {
    throw "Inno Setup 7 or later is required for a native AMD64 setup executable."
}
Write-Host "Validated compiler: $InnoBanner"
if ($SigningAvailable -and -not (Test-Path -LiteralPath $SignToolPath -PathType Leaf)) {
    throw "Configured SignTool was not found."
}
Assert-SigningCertificate
if ([bool]$DetectorTestModel -ne [bool]$RecognizerTestModel) {
    throw "Both detector and recognizer release-test models must be supplied together."
}
if ($DetectorTestModel) {
    $DetectorTestModel = (Resolve-Path -LiteralPath $DetectorTestModel).Path
    $RecognizerTestModel = (Resolve-Path -LiteralPath $RecognizerTestModel).Path
}

$BuildRoot = Join-Path $Root "build"
$OutputRoot = Join-Path $Root "dist\windows-x64\$Version"
if ($Edition -eq "flex") {
    $OutputRoot = Join-Path $Root "dist\flex\windows-x64\$Version"
}
$EntryName = "ui"
if ($DesktopExperimental) {
    # Its own output folder and backend entry. The build identity is the exact commit.
    if (git status --porcelain) {
        throw "Experimental desktop builds require a clean working tree so the recorded commit is exact."
    }
    $Commit = ([string](git rev-parse HEAD)).Trim()
    if ($LASTEXITCODE -ne 0 -or $Commit -notmatch '^[0-9a-f]{40}$') {
        throw "The build commit could not be identified."
    }
    $ShortCommit = $Commit.Substring(0, 12)
    $EntryName = "desktop_entry"
    $OutputRoot = Join-Path $Root "dist\desktop-experimental\$Edition\windows-x64\$Version"
}
Remove-ControlledDirectory $BuildRoot
Remove-ControlledDirectory $OutputRoot
New-Item -ItemType Directory -Path $BuildRoot, $OutputRoot -Force | Out-Null
$ReleasePipCache = Join-Path $BuildRoot "pip-cache"
$BuildLog = Join-Path $OutputRoot "build.log"
$ReleaseEnvironment = ""
$Succeeded = $false
Start-Transcript -LiteralPath $BuildLog -Force | Out-Null

try {
    if ($UseExistingEnvironment) {
        $ReleasePython = (Get-Command $PythonExecutable -ErrorAction Stop).Source
    } else {
        $ReleaseEnvironment = Join-Path $BuildRoot "release-venv"
        Invoke-Checked "Create isolated release environment" {
            & $PythonExecutable -m venv $ReleaseEnvironment
        }
        $ReleasePython = Join-Path $ReleaseEnvironment "Scripts\python.exe"
        Invoke-Checked "Install exact release dependency lock" {
            & $ReleasePython -m pip install --disable-pip-version-check --retries 5 --timeout 120 --cache-dir $ReleasePipCache --requirement requirements-release.lock
        }
    }

    Invoke-Checked "Install current SentriFace source without dependency re-resolution" {
        & $ReleasePython -m pip install --disable-pip-version-check --cache-dir $ReleasePipCache --no-build-isolation --no-deps .
    }

    Invoke-Checked "Verify locked AMD64 release environment" {
        & $ReleasePython scripts\verify_release_lock.py --lock requirements-release.lock
    }
    Invoke-Checked "Verify installed Python dependency consistency" {
        & $ReleasePython -m pip check
    }
    $Distribution = Join-Path $BuildRoot "$EntryName.dist"
    $Application = Join-Path $Distribution "SentriFaceEdge.exe"
    $RuntimeReport = Join-Path $OutputRoot "packaged-runtime.json"
    $DependencyReport = Join-Path $OutputRoot "dependency-inventory.json"
    Invoke-Checked "Run backend regression suite" {
        & $ReleasePython -m pytest -q -p no:cacheprovider
    }
    Invoke-Checked "Install exact frontend dependency lock" {
        npm --prefix frontend ci --ignore-scripts
    }
    Invoke-Checked "Run frontend regression suite" {
        npm --prefix frontend test
    }
    Invoke-Checked "Build production frontend" {
        npm --prefix frontend run build
    }
    Invoke-Checked "Validate source whitespace" {
        git diff --check
    }
    if ($ProductionRelease) {
        Invoke-Checked "Verify tagged frontend assets" {
            git diff --exit-code -- src\sentriface\ui_static
        }
    }

    # Compile a separate input tree. Never rewrite the checkout or installed package.
    $CompilerRoot = Join-Path $BuildRoot "compiler"
    New-Item -ItemType Directory -Path $CompilerRoot | Out-Null
    Copy-Item -LiteralPath "src\sentriface" -Destination $CompilerRoot -Recurse
    $PolicyPath = Join-Path $CompilerRoot "sentriface\recognition_policy.py"
    $PolicySource = [IO.File]::ReadAllText($PolicyPath)
    $Marker = 'BUILD_EDITION = "source"'
    if ($PolicySource.IndexOf($Marker) -lt 0 -or $PolicySource.IndexOf($Marker) -ne $PolicySource.LastIndexOf($Marker)) {
        throw "Missing or ambiguous edition marker."
    }
    [IO.File]::WriteAllText($PolicyPath, $PolicySource.Replace($Marker, ('BUILD_EDITION = "' + $Edition + '"')))
    $FileDescription = "$Product offline recognition"
    if ($DesktopExperimental) {
        $ShellPath = Join-Path $CompilerRoot "sentriface\build_shell.py"
        $ShellSource = [IO.File]::ReadAllText($ShellPath)
        $ShellMarker = 'BUILD_SHELL = "browser"'
        if ($ShellSource.IndexOf($ShellMarker) -lt 0 -or $ShellSource.IndexOf($ShellMarker) -ne $ShellSource.LastIndexOf($ShellMarker)) {
            throw "Missing or ambiguous build shell marker."
        }
        [IO.File]::WriteAllText($ShellPath, $ShellSource.Replace($ShellMarker, 'BUILD_SHELL = "desktop"'))
        $FileDescription = "$Product desktop service (experimental)"
    }
    $NuitkaArgs = @(
        "--mode=standalone",
        "--assume-yes-for-downloads",
        "--output-dir=$BuildRoot",
        "--output-filename=SentriFaceEdge.exe",
        "--windows-console-mode=disable",
        "--windows-icon-from-ico=packaging\windows\SentriFace.ico",
        "--company-name=Suraj Singh",
        "--product-name=$Product",
        "--file-description=$FileDescription",
        "--file-version=$VersionQuad",
        "--product-version=$VersionQuad",
        "--include-package=sentriface",
        "--include-package=sqlcipher3",
        "--include-package=onnxruntime",
        "--include-package=cv2",
        "--include-package=keyring.backends.Windows",
        "--include-data-dir=src\sentriface\ui_static=sentriface\ui_static",
        "--nofollow-import-to=tkinter,hnswlib,qhnswlib",
        "--report=$BuildRoot\nuitka-report.xml",
        "$CompilerRoot\sentriface\$EntryName.py"
    )
    Invoke-Checked "Build Windows AMD64 standalone application" {
        $OldPythonPath = $env:PYTHONPATH
        try {
            $env:PYTHONPATH = $CompilerRoot
            & $ReleasePython -m nuitka @NuitkaArgs
        } finally {
            $env:PYTHONPATH = $OldPythonPath
        }
    }

    if ($ReferenceRuntimeDirectory) {
        foreach ($Name in $ReferenceRuntime.Keys) {
            $TargetDll = Join-Path $Distribution $Name
            if (-not (Test-Path -LiteralPath $TargetDll -PathType Leaf)) {
                throw "Unexpected runtime layout for $Name"
            }
            Copy-Item -LiteralPath (Join-Path $ReferenceRuntimeDirectory $Name) -Destination $TargetDll -Force
            if ((Get-FileHash -LiteralPath $TargetDll -Algorithm SHA256).Hash -ne $ReferenceRuntime[$Name]) {
                throw "Reference runtime copy mismatch: $Name"
            }
        }
    }
    $NuitkaBuild = Join-Path $BuildRoot "$EntryName.build"
    $UnusedCv2Data = Join-Path $Distribution "cv2\data"
    if (Test-Path -LiteralPath $UnusedCv2Data) {
        Remove-Item -LiteralPath $UnusedCv2Data -Recurse -Force
    }
    Get-ChildItem -LiteralPath $Distribution -Recurse -File -Filter "haarcascade*.xml" -ErrorAction SilentlyContinue |
        Remove-Item -Force
    Invoke-Checked "Authorize clean Commercial build inputs before native smoke" {
        & $ReleasePython scripts\release_payload.py authorize-commercial --input "$Distribution"
    }
    Invoke-Sign $Application

    $InspectionReport = Join-Path $OutputRoot "artifact-inspection.json"

    $SmokeArgs = @(
        "scripts\windows_packaged_smoke.py",
        "--distribution", $Distribution,
        "--version", $Version,
        "--report", $RuntimeReport
    )
    if ($DetectorTestModel) {
        $SmokeArgs += @(
            "--detector-model", $DetectorTestModel,
            "--recognizer-model", $RecognizerTestModel
        )
    }
    Invoke-Checked "Exercise packaged native runtime and owned cleanup" {
        & $ReleasePython @SmokeArgs
    }
    if ((Get-Content -Raw $RuntimeReport | ConvertFrom-Json).edition -cne $Edition) {
        throw "Packaged runtime edition mismatch."
    }

    Invoke-Checked "Derive bundled dependency and license inventory" {
        & $ReleasePython scripts\write_dependency_inventory.py --output $DependencyReport --build-dir $NuitkaBuild --distribution $Distribution --lockfile requirements-release.lock --frontend-lockfile frontend\package-lock.json
    }

    $ComplianceManifest = Join-Path $OutputRoot "compliance-manifest.json"
    $LicenseBundleDir = Join-Path $Distribution "third_party_licenses"
    $InnoLicensePath = Join-Path (Split-Path -Parent $InnoCompiler) "license.txt"
    $CollectArgs = @(
        "scripts\collect_third_party_licenses.py",
        "--inventory", $DependencyReport,
        "--distribution", $Distribution,
        "--frontend-dir", "frontend",
        "--output-dir", $LicenseBundleDir,
        "--manifest-output", $ComplianceManifest
    )
    if (Test-Path -LiteralPath $InnoLicensePath -PathType Leaf) {
        $CollectArgs += @("--inno-license", $InnoLicensePath)
    }
    Invoke-Checked "Collect verbatim third-party license texts and LGPL compliance bundle" {
        & $ReleasePython @CollectArgs
    }

    Invoke-Checked "Authorize the model-free payload including compliance files" {
        & $ReleasePython scripts\release_payload.py authorize-commercial --input "$Distribution" --compliance "$ComplianceManifest" --manifest (Join-Path $OutputRoot "commercial-payload.json")
    }

    if ($RecordPayload) {
        Copy-Item -LiteralPath (Join-Path $LicenseBundleDir "LGPL_SOURCE_AND_REPLACEMENT.md") -Destination $OutputRoot
    }
    if ($DesktopExperimental) {
        # The verified backend goes into the Electron host's backend folder (#236 W3).
        $DesktopApp = Join-Path $BuildRoot "desktop-app"
        $DesktopManifest = Join-Path $OutputRoot "desktop-build-manifest.json"
        Invoke-Checked "Assemble the experimental desktop application" {
            & $ReleasePython scripts\package_desktop_windows.py --backend $Distribution --output $DesktopApp --manifest $DesktopManifest --edition $Edition --commit $Commit --version $Version
        }
        $DesktopProduct = [string](Get-Content -Raw $DesktopManifest | ConvertFrom-Json).product
        $ArtifactBase = "$Stem-Desktop-Experimental-$Version-$ShortCommit-x64"
        $Installer = Join-Path $OutputRoot "$ArtifactBase.exe"
        Invoke-Checked "Build Inno Setup experimental desktop installer" {
            & $InnoCompiler "/DMyAppVersion=$Version" "/DMyAppVersionQuad=$VersionQuad" "/DMyEdition=$Edition" "/DMyCommit=$ShortCommit" "/DMySourceDir=$DesktopApp" "/O$OutputRoot" "/F$ArtifactBase" "installer\SentriFaceEdgeDesktop.iss"
        }
        $Expected = @(
            @{ File = $Installer; Product = $DesktopProduct; ProductVersion = $Version },
            @{ File = (Join-Path $DesktopApp "SentriFaceEdgeDesktop.exe"); Product = $DesktopProduct; ProductVersion = "$Version experimental $ShortCommit" },
            @{ File = $Application; Product = $Product; ProductVersion = $VersionQuad }
        )
        foreach ($Item in $Expected) {
            $Info = (Get-Item -LiteralPath $Item.File).VersionInfo
            if ($Info.ProductName.TrimEnd() -cne $Item.Product -or
                $Info.FileVersion.TrimEnd() -cne $VersionQuad -or
                $Info.ProductVersion.TrimEnd() -cne $Item.ProductVersion) {
                throw "Incorrect version or product metadata for $($Item.File)"
            }
        }
        Invoke-Checked "Inspect the experimental desktop installer and backend content closure" {
            & $ReleasePython scripts\inspect_release_artifacts.py --distribution $Distribution --installer $Installer --version $Version --report (Join-Path $OutputRoot "artifact-inspection-desktop.json") --forbidden-path $Root --variant Commercial
        }
        $InstallerDigest = (Get-FileHash -LiteralPath $Installer -Algorithm SHA256).Hash.ToLowerInvariant()
        [IO.File]::WriteAllText("$Installer.sha256", "$InstallerDigest  $(Split-Path -Leaf $Installer)`n", [Text.Encoding]::ASCII)
        $ChecksumPath = Join-Path $OutputRoot "checksums.sha256"
        $ChecksumLines = @(Get-ChildItem -LiteralPath $OutputRoot -File |
            Where-Object { $_.FullName -ne $ChecksumPath -and $_.FullName -ne $BuildLog } |
            Sort-Object Name |
            ForEach-Object { "$((Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant())  $($_.Name)" })
        [IO.File]::WriteAllText($ChecksumPath, (($ChecksumLines -join "`n") + "`n"), [Text.Encoding]::ASCII)
        $Succeeded = $true
        Write-Host ""
        Write-Host "Experimental desktop installer (unsigned, not a release): $Installer"
        return
    }
    $Installers = @()
    $Variant = "Commercial"
    $ArtifactBase = "$Stem-$Version-x64"
    $VariantLower = $Variant.ToLowerInvariant()
    $InspectionReport = Join-Path $OutputRoot "artifact-inspection-$VariantLower.json"
    $InnoArguments = @(
        "/DMyAppVersion=$Version",
        "/DMyAppVersionQuad=$VersionQuad",
        "/DMyVariant=$Variant",
        "/DMyEdition=$Edition",
        "/O$OutputRoot",
        "/F$ArtifactBase"
    )
    $InnoArguments += "installer\SentriFaceEdge.iss"
    Invoke-Checked "Build Inno Setup $Variant installer" {
        & $InnoCompiler @InnoArguments
    }
    $Installer = Join-Path $OutputRoot "$ArtifactBase.exe"
    foreach ($File in @($Installer, $Application)) {
        $Info = (Get-Item -LiteralPath $File).VersionInfo
        # Inno pads version-resource strings to their fixed field widths.
        $ExpectedProductVersion = if ($File -eq $Installer) { $Version } else { $VersionQuad }
        if ($Info.ProductName.TrimEnd() -cne $Product -or
            $Info.FileVersion.TrimEnd() -cne $VersionQuad -or
            $Info.ProductVersion.TrimEnd() -cne $ExpectedProductVersion) {
            throw "Incorrect version or product metadata for $File"
        }
    }
    Invoke-Sign $Installer
    $Installers += $Installer

    $InspectArguments = @(
        "scripts\inspect_release_artifacts.py",
        "--distribution", $Distribution,
        "--installer", $Installer,
        "--version", $Version,
        "--report", $InspectionReport,
        "--forbidden-path", $Root,
        "--variant", $Variant
    )
    Invoke-Checked "Inspect AMD64 $Variant installer and release content closure" {
        & $ReleasePython @InspectArguments
    }

    $MetadataArguments = @(
        "scripts\write_release_metadata.py",
        "--version", $Version,
        "--installer", $Installer,
        "--edition", $Edition,
        "--application", $Application,
        "--inspection", $InspectionReport,
        "--runtime-report", $RuntimeReport,
        "--dependencies", $DependencyReport,
        "--lockfile", "requirements-release.lock",
        "--variant", $Variant
    )
    if ($CandidateBuild) {
        $MetadataArguments += "--development"
    }
    if ($SigningAvailable) {
        $MetadataArguments += "--signed"
    }
    Invoke-Checked "Write $Variant release provenance" {
        & $ReleasePython @MetadataArguments
    }

    $InstallerDigest = (Get-FileHash -LiteralPath $Installer -Algorithm SHA256).Hash.ToLowerInvariant()
    [IO.File]::WriteAllText(
        "$Installer.sha256",
        "$InstallerDigest  $(Split-Path -Leaf $Installer)`n",
        [Text.Encoding]::ASCII
    )

    $ChecksumPath = Join-Path $OutputRoot "checksums.sha256"
    $ChecksumLines = @(Get-ChildItem -LiteralPath $OutputRoot -File |
        Where-Object { $_.FullName -ne $ChecksumPath -and $_.FullName -ne $BuildLog } |
        Sort-Object Name |
        ForEach-Object {
            $digest = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
            "$digest  $($_.Name)"
        })
    [IO.File]::WriteAllText(
        $ChecksumPath,
        (($ChecksumLines -join "`n") + "`n"),
        [Text.Encoding]::ASCII
    )

    $Succeeded = $true
    Write-Host ""
    Write-Host "Validated Windows x64 installers: $($Installers -join ', ')"
    if ($CandidateBuild) {
        Write-Host "Acceptance class: pre-tag RC-ready candidate (not the canonical rc-v$Version artifact)"
    } else {
        Write-Host "Acceptance class: exact-tag Authenticode-signed production artifact"
    }
    if (-not $DetectorTestModel) {
        Write-Host "External model session acceptance: PENDING_NO_INPUTS"
    }
    Write-Host "Packaged model onboarding/activation/rollback: PENDING_NOT_EXERCISED"
} finally {
    Stop-Transcript | Out-Null
    if ($ReleaseEnvironment -and (Test-Path -LiteralPath $ReleaseEnvironment)) {
        Remove-ControlledDirectory $ReleaseEnvironment
    }
    if ($Succeeded -and (Test-Path -LiteralPath $BuildRoot)) {
        Remove-ControlledDirectory $BuildRoot
    }
}
