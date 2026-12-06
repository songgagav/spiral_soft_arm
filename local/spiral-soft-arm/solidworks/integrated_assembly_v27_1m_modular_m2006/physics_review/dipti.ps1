$ErrorActionPreference = 'Continue'
. "$PSScriptRoot\swlate.ps1"
$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$out = @{}
try {
    Add-Type -Path "$PSScriptRoot\SwTiDump.cs" -ReferencedAssemblies 'System.Core.dll','System.dll'
    $out['compiled'] = $true
} catch {
    $out['compiled'] = $false
    $out['err'] = $_.Exception.Message
    if ($_.Exception.InnerException) { $out['err_inner'] = $_.Exception.InnerException.Message }
}
if ($out['compiled']) {
    $sw = New-Object -ComObject SldWorks.Application
    try { $out['ti0'] = [SwI.TiDump]::Dump($sw, 0, "") } catch { $out['ti0_err'] = $_.Exception.Message }
    try { $out['ti1'] = [SwI.TiDump]::Dump($sw, 1, "") } catch { $out['ti1_err'] = $_.Exception.Message }
    $a = [System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
    $out['attrs_isldworks'] = [SwI.TiDump]::Attrs($a, 'SolidWorks.Interop.sldworks.ISldWorks')
    $out['attrs_sldworksclass'] = [SwI.TiDump]::Attrs($a, 'SolidWorks.Interop.sldworks.SldWorksClass')
    try { [System.__ComObject].InvokeMember('ExitApp','InvokeMethod',$null,$sw,@()) | Out-Null } catch {}
    Start-Sleep -Seconds 3
    Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
}
Write-Json $out "$PSScriptRoot\sw_tidump.json"
Write-Output "DONE"
