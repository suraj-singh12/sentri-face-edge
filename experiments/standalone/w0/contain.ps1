param([string]$Package, [string]$Driver, [string]$Suite, [string]$UI, [string]$OutDir)
$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted') {
    throw 'Disposable hosted runner required'
}
$base = [IO.Path]::GetFullPath($Package)
$root = [IO.Path]::GetFullPath((Join-Path $env:RUNNER_TEMP 'w0'))
if (-not $base.StartsWith("$root\Fresh É ") -or (Split-Path $base -Leaf) -ne 'SentriFace W0') {
    throw 'Unexpected application location'
}
$programs = @((Join-Path $base 'SentriLab.exe'), (Join-Path $base 'resources\python\python.exe'))
$group = 'W0-temp-' + [guid]::NewGuid().ToString()
$created = @()
$verified = $false
try {
    try {
        $ranges = @('0.0.0.0-126.255.255.255','128.0.0.0-255.255.255.255','::2-ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff')
        foreach ($program in $programs) {
            if (-not (Test-Path -LiteralPath $program -PathType Leaf)) { throw 'Missing staged application' }
            $name = $group + '-' + $created.Count
            $rule = New-NetFirewallRule -Name $name -DisplayName $name -Group $group -Direction Outbound -Action Block -Program $program -RemoteAddress $ranges -Profile Any -Enabled True
            $created += $rule
            $active = Get-NetFirewallRule -Name $name -PolicyStore ActiveStore
            if ($active.Action -ne 'Block' -or $active.Enabled -ne 'True' -or ($active | Get-NetFirewallApplicationFilter).Program -ne $program) { throw 'Policy not effective' }
        }
        $verified = (@(Get-NetFirewallProfile -PolicyStore ActiveStore | Where-Object { $_.Enabled -ne 'True' }).Count -eq 0)
    } catch {
        Write-Output ('W0 containment unavailable ' + $_.Exception.GetType().Name)
    }
    Write-Output "W0 policy active=$verified count=$($created.Count)"
    & $Driver $Suite $programs[0] $UI $OutDir --bundle --tests register,review,persist,logout
    $result = $LASTEXITCODE
} finally {
    foreach ($rule in $created) { $rule | Remove-NetFirewallRule }
    Write-Output 'W0 scoped rule cleanup complete'
}
exit $result
