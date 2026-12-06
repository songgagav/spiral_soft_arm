$ErrorActionPreference = 'Continue'
. "$PSScriptRoot\swlate.ps1"
$out = @{}

try {
    Add-Type -Path "$PSScriptRoot\SwDyn.cs" -ReferencedAssemblies 'System.Core.dll','Microsoft.CSharp.dll','System.dll'
    $out['compiled'] = $true
} catch {
    $out['compiled'] = $false
    $out['err'] = $_.Exception.Message
    if ($_.Exception.InnerException) { $out['err_inner'] = $_.Exception.InnerException.Message }
}

if ($out['compiled']) {
    $sw = New-SW
    $path = Join-Path $PSScriptRoot 'ascii_2.step'
    try {
        $e = 0; $w = 0
        $m = [SwPhysReview.SwDyn]::OpenDoc6($sw, $path, 1, [ref]$e, [ref]$w)
        $out['opendoc6'] = if ($null -eq $m) { 'NULL' } else { 'OK' }
        $out['errs'] = $e; $out['warns'] = $w
        $out['m_type'] = if ($null -eq $m) { '' } else { $m.GetType().FullName }

        if ($null -ne $m) {
            $out['title']  = [SwPhysReview.SwDyn]::GetProp($m,'Title')
            $out['pathnm'] = [SwPhysReview.SwDyn]::GetProp($m,'PathName')
            $out['doctype'] = [SwPhysReview.SwDyn]::CallTry($m,'GetType')
            $out['visible'] = [SwPhysReview.SwDyn]::GetProp($sw,'Visible')

            # bodies
            try {
                $b = [SwPhysReview.SwDyn]::Call($m,'GetBodies2',@($true,0))
                $out['bodies_raw'] = if ($null -eq $b) { 'NULL' } else { $b.GetType().FullName }
                $arr = @($b)
                $out['body_count'] = $arr.Count
                if ($arr.Count -gt 0) {
                    $b0 = $arr[0]
                    $out['body0_name'] = [SwPhysReview.SwDyn]::GetProp($b0,'Name')
                    $out['body0_bbox'] = [SwPhysReview.SwDyn]::ToDoubles([SwPhysReview.SwDyn]::CallTry($b0,'GetBodyBox'))
                    $out['body0_vol']  = [SwPhysReview.SwDyn]::CallTry($b0,'GetVolume')
                }
            } catch { $out['bodies_err'] = $_.Exception.Message }

            # components
            try {
                $a = [SwPhysReview.SwDyn]::Call($m,'GetComponents',@($true))
                $carr = @($a)
                $out['comp_count'] = $carr.Count
                if ($carr.Count -gt 0) {
                    $c0 = $carr[0]
                    $out['comp0_name'] = [SwPhysReview.SwDyn]::GetProp($c0,'Name')
                    $out['comp0_path'] = [SwPhysReview.SwDyn]::GetProp($c0,'GetPathName')
                    $out['comp0_bbox'] = [SwPhysReview.SwDyn]::ToDoubles([SwPhysReview.SwDyn]::CallTry($c0,'GetBox'))
                }
            } catch { $out['comps_err'] = $_.Exception.Message }

            # mass properties
            try {
                $mp = [SwPhysReview.SwDyn]::Call($m,'CreateMassProperty')
                $out['mp_created'] = ($null -ne $mp)
                if ($null -ne $mp) {
                    $out['mp_volume'] = [SwPhysReview.SwDyn]::CallTry($mp,'Volume')
                    $out['mp_mass']   = [SwPhysReview.SwDyn]::CallTry($mp,'Mass')
                    $out['mp_com']    = [SwPhysReview.SwDyn]::ToDoubles([SwPhysReview.SwDyn]::CallTry($mp,'CenterOfMass'))
                    $out['mp_surfarea'] = [SwPhysReview.SwDyn]::CallTry($mp,'SurfaceArea')
                }
            } catch { $out['mp_err'] = $_.Exception.Message }

            # ModelDoc2.GetMassProperties
            try {
                $gmp = [SwPhysReview.SwDyn]::Call($m,'GetMassProperties',@([int]0))
                $out['modeldoc_getmassprops'] = $(if ($null -eq $gmp) { 'NULL' } else { 'OK' })
                $out['modeldoc_getmassprops_d'] = [SwPhysReview.SwDyn]::ToDoubles($gmp)
            } catch { $out['modeldoc_getmassprops_err'] = $_.Exception.Message }

            # assembly
            try {
                $asm = [SwPhysReview.SwDyn]::Call($m,'GetAssembly')
                $out['asm_obj'] = ($null -ne $asm)
                if ($null -ne $asm) {
                    $out['asm_interference_exists'] = [SwPhysReview.SwDyn]::CallTry($asm,'InterferenceDetectionExists')
                }
            } catch { $out['asm_err'] = $_.Exception.Message }
        }
    } catch {
        $out['fatal'] = $_.Exception.Message
    }
    try { Invoke-SW $sw 'ExitApp' @() | Out-Null } catch {}
    Start-Sleep -Seconds 3
    Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
}
Write-Json $out "$PSScriptRoot\sw_probe5.json"
Write-Output "DONE"
