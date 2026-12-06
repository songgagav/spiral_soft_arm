$ErrorActionPreference = 'Continue'
. "$PSScriptRoot\swlate.ps1"
$out = @{}
$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"

try {
    Add-Type -Path "$PSScriptRoot\SwBridge.cs" -ReferencedAssemblies 'System.Core.dll','System.dll'
    [SwI.Bridge]::Init("$RD\SolidWorks.Interop.sldworks.dll", "$RD\SolidWorks.Interop.swconst.dll")
    $out['interop_loaded'] = $true
} catch {
    $out['interop_loaded'] = $false
    $out['err'] = $_.Exception.Message
}

if ($out['interop_loaded']) {
    $sw = New-Object -ComObject SldWorks.Application
    try {
        [SwI.Bridge]::SetProp($sw, 'Visible', $true)
        $out['setprop_visible'] = 'ok'
    } catch { $out['setprop_visible'] = $_.Exception.Message }

    $ISldWorks = [SwI.Bridge]::GetTypeByName([SwI.Bridge]::_sld, 'SolidWorks.Interop.sldworks.ISldWorks')
    try {
        $typed = [SwI.Bridge]::CastTo($sw, $ISldWorks)
        $out['cast_ok'] = ($null -ne $typed)
        $out['typed_type'] = $typed.GetType().FullName
        $out['revision'] = [SwI.Bridge]::S([SwI.Bridge]::Prop($typed, 'RevisionNumber'))

        $path = Join-Path $PSScriptRoot 'ascii_2.step'
        # ISldWorks.OpenDoc6(ref int Type, string FileName, int Options, string Configuration, out int Errors, out int Warnings)
        # per docs the DocumentType is [in] ref int
        $dt = 1
        $errs = 0; $warns = 0
        $m = $null
        try {
            $m = $typed.OpenDoc6([ref]$dt, $path, 1, "", [ref]$errs, [ref]$warns)
            $out['opendoc6_ref'] = if ($null -eq $m) { 'NULL' } else { 'OK' }
        } catch {
            $out['opendoc6_ref'] = 'EX: ' + $_.Exception.Message
        }
        if ($null -eq $m) {
            try {
                $m = $typed.OpenDoc6($dt, $path, 1, "", [ref]$errs, [ref]$warns)
                $out['opendoc6_val'] = if ($null -eq $m) { 'NULL' } else { 'OK' }
            } catch { $out['opendoc6_val'] = 'EX: ' + $_.Exception.Message }
        }
        $out['errs'] = $errs; $out['warns'] = $warns

        if ($null -ne $m) {
            $IModelDoc2 = [SwI.Bridge]::GetTypeByName([SwI.Bridge]::_sld, 'SolidWorks.Interop.sldworks.IModelDoc2')
            $doc = [SwI.Bridge]::CastTo($m, $IModelDoc2)
            $out['doc_title'] = [SwI.Bridge]::S([SwI.Bridge]::Prop($doc,'Title'))
            $out['doc_type'] = [SwI.Bridge]::S([SwI.Bridge]::CallTry($doc,'GetType'))
            $b = [SwI.Bridge]::CallTry($doc,'GetBodies2', $true, 0)
            $out['bodies'] = if ($b -is [string]) { $b } else { 'n=' + ([SwI.Bridge]::List($b)).Count }
            $c = [SwI.Bridge]::CallTry($doc,'GetComponents', $true)
            $out['comps'] = if ($c -is [string]) { $c } else { 'n=' + ([SwI.Bridge]::List($c)).Count }
            $pb = [SwI.Bridge]::CallTry($doc,'GetPartBox', $true, $false)
            $out['partbox'] = [SwI.Bridge]::S($pb)
            $mp = [SwI.Bridge]::CallTry($doc,'CreateMassProperty')
            $out['mp'] = if ($mp -is [string]) { $mp } else { 'created' }
        }
    } catch {
        $out['fatal'] = $_.Exception.Message
    }
    try { $sw.ExitApp() } catch { }
    Start-Sleep -Seconds 3
    Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
}
Write-Json $out "$PSScriptRoot\sw_probe7.json"
Write-Output "DONE"
