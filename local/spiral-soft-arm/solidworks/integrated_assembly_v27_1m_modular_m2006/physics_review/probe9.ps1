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
}

$a = [System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")

if ($out['compiled']) {
    # --- member discovery ---
    $out['m_interference']  = [SwI.Api]::SearchAllTypes($a, 'Interference')
    $out['m_massproperty'] = [SwI.Api]::SearchAllTypes($a, 'MassProperty')
    $out['m_partbox']      = [SwI.Api]::SearchAllTypes($a, 'PartBox')
    $out['m_bodies']       = [SwI.Api]::SearchAllTypes($a, 'Bodies')
    $out['m_getmassprop']  = [SwI.Api]::SearchAllTypes($a, 'GetMassProp')
    $out['m_component']    = [SwI.Api]::SearchAllTypes($a, 'Component')
    $out['m_view']         = [SwI.Api]::SearchAllTypes($a, 'ViewZoomtofit2')
    $out['m_savepng']      = [SwI.Api]::SearchAllTypes($a, 'SaveAs')
    $out['m_type_interference'] = @('SolidWorks.Interop.sldworks.IInterferenceDetection','SolidWorks.Interop.sldworks.IInterference','SolidWorks.Interop.sldworks.IInterferenceDetectionResults')

    # --- open test ---
    $sw = $null
    try {
        $sw = [SwI.Api]::App()
        $out['revision'] = $sw.RevisionNumber()
        $path = Join-Path $PSScriptRoot 'ascii_2.step'
        $errs = 0; $warns = 0
        $doc = [SwI.Api]::Open($sw, $path, 1, [ref]$errs, [ref]$warns)
        $out['open_ok'] = ($null -ne $doc)
        $out['errs'] = $errs; $out['warns'] = $warns
        if ($null -ne $doc) {
            $out['title'] = $doc.GetTitle()
            $out['doctype'] = $doc.GetType()
            try { $out['pathname'] = $doc.GetPathName() } catch { $out['pathname_err'] = $_.Exception.Message }
            try { $out['bodies'] = ([SwI.Api]::Lst($doc.GetBodies2(0))).Count } catch { $out['bodies_err'] = $_.Exception.Message }
            try { $out['comps'] = ([SwI.Api]::Lst($doc.GetComponents($true))).Count } catch { $out['comps_err'] = $_.Exception.Message }
            try { $out['partbox'] = [SwI.Api]::S($doc.GetPartBox($true, $false)) } catch { $out['partbox_err'] = $_.Exception.Message }
            try { $out['massprops'] = [SwI.Api]::S($doc.GetMassProperties()) } catch { $out['massprops_err'] = $_.Exception.Message }
            try { $asm = [SwI.Api]::Cast($doc, 'SolidWorks.Interop.sldworks.IAssemblyDoc'); $out['asm_obj'] = ($null -ne $asm) } catch { $out['asm_err'] = $_.Exception.Message }
        }
    } catch {
        $out['fatal'] = $_.Exception.Message
        if ($_.Exception.InnerException) { $out['fatal_inner'] = $_.Exception.InnerException.Message }
    }
    try { if ($null -ne $sw) { $sw.ExitApp() } } catch {}
    Start-Sleep -Seconds 3
    Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
}
Write-Json $out "$PSScriptRoot\sw_probe9.json"
Write-Output "DONE"
