[CmdletBinding(SupportsShouldProcess)]
param(
    # The experimental desktop uninstaller (#236 W3) removes only its own rules.
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9-]{2,79}$')]
    [string[]]$RuleName = @("SentriFaceEdge-BlockOutbound")
)

foreach ($ruleName in $RuleName) {
    if ($PSCmdlet.ShouldProcess($ruleName, "Remove SentriFace outbound-deny firewall rule")) {
        Get-NetFirewallRule -Name $ruleName -ErrorAction SilentlyContinue |
            Remove-NetFirewallRule
    }
}
