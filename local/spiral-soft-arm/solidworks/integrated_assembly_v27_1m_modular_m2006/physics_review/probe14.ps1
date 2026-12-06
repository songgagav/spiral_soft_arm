$ErrorActionPreference = 'Continue'
. "$PSScriptRoot\swlate.ps1"
$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$out = @{}
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.swconst.dll")
try {
    Add-Type -Path "$PSScriptRoot\SwApi2.cs" -ReferencedAssemblies 'System.Core.dll','System.dll',"$RD\SolidWorks.Interop.sldworks.dll","$RD\SolidWorks.Interop.swconst.dll"
    $out['compiled'] = $true
} catch {
    $out['compiled'] = $false
    $out['err'] = $_.Exception.Message
    if ($_.Exception.InnerException) { $out['err_inner'] = $_.Exception.InnerException.Message }
}
if ($out['compiled']) {
    $swconst = [System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.swconst.dll")
    $sld = [System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
    $out['err_2097152'] = [SwI.Api2]::EnumVal($swconst, 'SolidWorks.Interop.swconst.swFileLoadError_e', 2097152)
    $out['err_all'] = [SwI.Api2]::EnumMembers($swconst, 'SolidWorks.Interop.swconst.swFileLoadError_e')
    $sw = [SwI.Api2]::NewSw()
    try { $sw.Visible = $true } catch { $out['vis_err'] = $_.Exception.Message }
    $path = Join-Path $PSScriptRoot 'ascii_2.step'
    $r = [SwI.Api2]::OpenStep($sw, $path)
    $out['openlog'] = $r.Log
    $out['method'] = $r.Method
    $out['doc_null'] = ($null -eq $r.Doc)
    if ($null -ne $r.Doc) {
        try { $out['title'] = $r.Doc.GetTitle() } catch { $out['title_err'] = $_.Exception.Message }
        try { $out['doctype'] = $r.Doc.GetType() } catch { $out['dt_err'] = $_.Exception.Message }
        try { $out['pathname'] = $r.Doc.GetPathName() } catch { $out['pn_err'] = $_.Exception.Message }
    }
    try { $sw.ExitApp() } catch {}
    Start-Sleep -Seconds 3
    Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
}
Write-Json $out "$PSScriptRoot\sw_probe14.json"
Write-Output "DONE"
