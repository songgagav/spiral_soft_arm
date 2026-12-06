$ErrorActionPreference = 'Continue'
. "$PSScriptRoot\swlate.ps1"

$out = @{}
try {
    $sw = New-SW
    $out['revision'] = Get-SWProp $sw 'RevisionNumber'
    $out['visible']  = Get-SWProp $sw 'Visible'
    $out['version']  = Get-SWProp $sw 'RevisionNumber'
    # release
    $sw2 = $null
    $out['ok'] = $true
    # Try to grab active doc / title
    $ad = Try-SW $sw 'ActiveDoc' @() 'ActiveDoc'
    $out['activeDoc'] = $ad
} catch {
    $out['ok'] = $false
    $out['error'] = $_.Exception.Message
}
Write-Json $out "$PSScriptRoot\sw_probe0.json"
Write-Output ($out | ConvertTo-Json -Depth 6)
# clean shutdown
try { Invoke-SW $sw 'ExitApp' @() | Out-Null } catch {}
Start-Sleep -Seconds 3
Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
