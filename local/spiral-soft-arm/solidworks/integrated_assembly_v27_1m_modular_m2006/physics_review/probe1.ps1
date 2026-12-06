$ErrorActionPreference = 'Continue'
. "$PSScriptRoot\swlate.ps1"

$step = "E:\Spiral_Robots\.worktrees\spiral-soft-arm-v27\local\spiral-soft-arm\solidworks\integrated_assembly_v27_1m_modular_m2006\SpiRobs_v27_1m模块化总装.step"
$out = @{}

$sw = New-SW
try {
    $sw = New-SW
    $errs = 0; $warns = 0
    $args = @($step, 1, 1, "", [ref]$errs, [ref]$warns)
    $model = [System.__ComObject].InvokeMember('OpenDoc6','InvokeMethod',$null,$sw,$args)
    $out['errs'] = $errs
    $out['warns'] = $warns
    $out['model_null'] = ($null -eq $model)
    if ($null -ne $model) {
        $out['title'] = Get-SWProp $model 'Title'
        $out['path'] = Get-SWProp $model 'PathName'
        $out['doctype'] = Get-SWProp $model 'GetType'
        # doc type enum: 1 = part, 2 = assembly
        $out['docType'] = Invoke-SW $model 'GetType' @()
        $out['massProps_flag'] = $null
        try { $out['massProps_flag'] = Get-SWProp $model 'MassProperties' } catch { $out['massProps_flag_err'] = $_.Exception.Message }

        # bodies
        $bodies = Get-SWBodies $model
        $out['body_count'] = $bodies.Count
        $out['body_sample'] = @()
        for ($i=0; $i -lt [Math]::Min(3,$bodies.Count); $i++) {
            $b = $bodies[$i]
            $bb = Get-SWBBox $b
            $vol = Try-SW $b 'GetMassProperties' @($true,1) 'body.GetMassProperties'
            $out['body_sample'] += @{ name = (Get-SWProp $b 'Name'); bb=$bb; vol=($vol | ConvertTo-Json -Depth 5 -Compress) }
        }

        # components
        $comps = Get-SWComponents $model
        $out['comp_count'] = $comps.Count
        $out['comp_sample'] = @()
        for ($i=0; $i -lt [Math]::Min(3,$comps.Count); $i++) {
            $c = $comps[$i]
            $out['comp_sample'] += @{ name = (Get-SWProp $c 'Name'); path=(Get-SWProp $c 'GetPathName') }
        }

        # assembly-level mass props
        $mp = Try-SW $model 'CreateMassProperty' @() 'CreateMassProperty'
        $out['createMassProperty'] = $mp | ConvertTo-Json -Depth 5 -Compress
        $mpobj = $mp['value']
        if ($null -ne $mpobj) {
            $out['mp_props'] = @{}
            foreach ($pn in @('Volume','Mass','CenterOfMass','SurfaceArea','OverrideMassProperties','OverrideDensity')) {
                $r = Try-SW $mpobj $pn @() "mp.$pn"
                $out['mp_props'][$pn] = $r
            }
        }
        # assembly bounding box via GetPartBox
        $out['partbox'] = Try-SW $model 'GetPartBox' @($true, $false) 'GetPartBox'
        # AssemblyDoc check
        $asm = Try-SW $model 'GetAssembly' @() 'GetAssembly'
        $out['getAssembly'] = $asm | ConvertTo-Json -Depth 5 -Compress
    }
} catch {
    $out['fatal'] = $_.Exception.Message
    $out['fatal_hr'] = ('0x{0:X8}' -f $_.Exception.HResult)
}
Write-Json $out "$PSScriptRoot\sw_probe1.json"
Write-Output "DONE"
try { Invoke-SW $sw 'ExitApp' @() | Out-Null } catch {}
Start-Sleep -Seconds 3
Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
