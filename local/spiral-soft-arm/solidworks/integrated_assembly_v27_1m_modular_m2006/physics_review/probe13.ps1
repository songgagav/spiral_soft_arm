$ErrorActionPreference = 'Continue'
. "$PSScriptRoot\swlate.ps1"
$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$out = @{}
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.swconst.dll")
try {
    Add-Type -Path "$PSScriptRoot\SwTry.cs" -ReferencedAssemblies 'System.Core.dll','System.dll',"$RD\SolidWorks.Interop.sldworks.dll","$RD\SolidWorks.Interop.swconst.dll"
    $out['compiled'] = $true
} catch {
    $out['compiled'] = $false
    $out['err'] = $_.Exception.Message
    if ($_.Exception.InnerException) { $out['err_inner'] = $_.Exception.InnerException.Message }
}
if ($out['compiled']) {
    $path = Join-Path $PSScriptRoot 'ascii_2.step'
    try { $out['coclass'] = [SwI.Try]::Probe('coclass', $path) } catch { $out['coclass_err'] = $_.Exception.Message }
    Start-Sleep -Seconds 2
    Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 1
    try { $out['typedcast'] = [SwI.Try]::Probe('cast', $path) } catch { $out['typedcast_err'] = $_.Exception.Message }
    Start-Sleep -Seconds 2
    Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
}
Write-Json $out "$PSScriptRoot\sw_probe13.json"
Write-Output "DONE"
