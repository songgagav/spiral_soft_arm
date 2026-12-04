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
}

if ($out['compiled']) {
    $sw = [SwI.Api2]::NewSw()
    $out['vis_err'] = $null
    try { $sw.Visible = $true } catch { $out['vis_err'] = $_.Exception.Message }

    $files = Get-ChildItem -LiteralPath $PSScriptRoot -Filter 'ascii_*.step' | Sort-Object Name
    $out['files'] = @{}
    foreach ($f in $files) {
        $entry = @{}
        # try docType=1 silent, opts=0, opts=16(LoadModel), LoadFile4
        try {
            $e=0;$w=0
            $d = $sw.OpenDoc6($f.FullName, 1, 1, "", [ref]$e, [ref]$w)
            $entry['opendoc6_silent'] = @{ null = ($null -eq $d); errs = $e; warns = $w }
            if ($null -ne $d) { try { $entry['title'] = $d.GetTitle() } catch {} ; try { $sw.CloseDoc($d.GetTitle()) } catch {} }
        } catch { $entry['opendoc6_silent'] = @{ error = $_.Exception.Message } }
        try {
            $e=0;$w=0
            $d = $sw.OpenDoc6($f.FullName, 1, 16, "", [ref]$e, [ref]$w)
            $entry['opendoc6_loadmodel'] = @{ null = ($null -eq $d); errs = $e; warns = $w }
            if ($null -ne $d) { try { $entry['title2'] = $d.GetTitle() } catch {} ; try { $sw.CloseDoc($d.GetTitle()) } catch {} }
        } catch { $entry['opendoc6_loadmodel'] = @{ error = $_.Exception.Message } }
        try {
            $e=0
            $d = $sw.LoadFile4($f.FullName, "r", $null, [ref]$e)
            $entry['loadfile4'] = @{ null = ($null -eq $d); errs = $e }
            if ($null -ne $d) { try { $entry['title3'] = $d.GetTitle() } catch {} ; try { $sw.CloseDoc($d.GetTitle()) } catch {} }
        } catch { $entry['loadfile4'] = @{ error = $_.Exception.Message } }
        $entry['bytes'] = $f.Length
        $out['files'][$f.Name] = $entry
    }
    try { $sw.ExitApp() } catch {}
    Start-Sleep -Seconds 3
    Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
}
Write-Json $out "$PSScriptRoot\sw_probe15.json"
Write-Output "DONE"
