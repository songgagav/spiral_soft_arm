$ErrorActionPreference = 'Continue'
. "$PSScriptRoot\swlate.ps1"
$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$out = @{}

[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.swconst.dll")

try {
    Add-Type -Path "$PSScriptRoot\SwApi.cs" -ReferencedAssemblies 'System.Core.dll','System.dll',"$RD\SolidWorks.Interop.sldworks.dll", "$RD\SolidWorks.Interop.swconst.dll"
    $out['compiled'] = $true
} catch {
    $out['compiled'] = $false
    $out['err'] = $_.Exception.Message
    if ($_.Exception.InnerException) { $out['err_inner'] = $_.Exception.InnerException.Message }
}

if ($out['compiled']) {
    $sw = $null
    try {
        $sw = [SwI.Api]::App()
        $out['app_ok'] = $true
        $out['revision'] = $sw.RevisionNumber()
        $out['visible'] = $sw.Visible

        $path = Join-Path $PSScriptRoot 'ascii_2.step'
        $errs = 0; $warns = 0
        $doc = $null
        try {
            $doc = [SwI.Api]::Open($sw, $path, 1, [ref]$errs, [ref]$warns)
            $out['open_ok'] = ($null -ne $doc)
        } catch { $out['open_err'] = $_.Exception.Message }
        $out['errs'] = $errs; $out['warns'] = $warns

        if ($null -ne $doc) {
            $out['describe'] = [SwI.Api]::Describe($doc)
        }
    } catch {
        $out['fatal'] = $_.Exception.Message
        if ($_.Exception.InnerException) { $out['fatal_inner'] = $_.Exception.InnerException.Message }
    }
    try { if ($null -ne $sw) { $sw.ExitApp() } } catch {}
    Start-Sleep -Seconds 3
    Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
}
Write-Json $out "$PSScriptRoot\sw_probe8.json"
Write-Output "DONE"
