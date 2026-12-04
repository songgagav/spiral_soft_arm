$ErrorActionPreference = 'Continue'
. "$PSScriptRoot\swlate.ps1"
$out = @{}
try {
    Add-Type -Path "$PSScriptRoot\SwDiag.cs" -ReferencedAssemblies 'System.Core.dll','System.dll'
    $out['compiled'] = $true
} catch {
    $out['compiled'] = $false
    $out['err'] = $_.Exception.Message
    if ($_.Exception.InnerException) { $out['err_inner'] = $_.Exception.InnerException.Message }
}
if ($out['compiled']) {
    $out['diag'] = [SwI.Diag]::Run("D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\sldworks.tlb", "D:\PROGRA~1\SOLIDW~1\SOLIDW~1\sldworks.tlb")
}
Write-Json $out "$PSScriptRoot\sw_diag.json"
Write-Output "DONE"
