$ErrorActionPreference = 'Continue'
. "$PSScriptRoot\swlate.ps1"

$step = "E:\Spiral_Robots\.worktrees\spiral-soft-arm-v27\local\spiral-soft-arm\solidworks\integrated_assembly_v27_1m_modular_m2006\SpiRobs_v27_1m模块化总装.step"
$out = @{}
$sw = New-SW

function T($label, $sb) {
    try { $v = & $sb; $out[$label] = @{ ok=$true; value = (($v | Out-String).Trim()) } }
    catch { $out[$label] = @{ ok=$false; err = $_.Exception.Message; hr = ('0x{0:X8}' -f $_.Exception.HResult) } }
}

# Variant A: OpenDoc6 with [ref] out params, distinct variable name
T 'A_opendoc6_ref' {
    $e = 0; $w = 0
    $oa = @($step, 1, 1, "", [ref]$e, [ref]$w)
    $m = [System.__ComObject].InvokeMember('OpenDoc6','InvokeMethod',$null,$sw,$oa)
    "null=$($null -eq $m) errs=$e warns=$w"
}

# Variant B: OpenDoc6 without out params (4 args)
T 'B_opendoc6_4' {
    $m = [System.__ComObject].InvokeMember('OpenDoc6','InvokeMethod',$null,$sw,@($step, 1, 1, ""))
    "null=$($null -eq $m)"
}

if ($null -eq $out['A_opendoc6_ref'].value -and $out['A_opendoc6_ref'].ok) { }

$model = $null
if ($out['A_opendoc6_ref'].ok) {
    $e = 0; $w = 0
    $oa = @($step, 1, 1, "", [ref]$e, [ref]$w)
    $model = [System.__ComObject].InvokeMember('OpenDoc6','InvokeMethod',$null,$sw,$oa)
}
if ($null -eq $model -and $out['B_opendoc6_4'].ok) {
    $model = [System.__ComObject].InvokeMember('OpenDoc6','InvokeMethod',$null,$sw,@($step, 1, 1, ""))
}
$out['model_null'] = ($null -eq $model)

if ($null -ne $model) {
    T 'title'      { [System.__ComObject].InvokeMember('Title','GetProperty',$null,$model,$null) }
    T 'pathname'   { [System.__ComObject].InvokeMember('PathName','GetProperty',$null,$model,$null) }
    T 'doctype'    { [System.__ComObject].InvokeMember('GetType','InvokeMethod',$null,$model,@()) }
    T 'getmassprops0' { [System.__ComObject].InvokeMember('GetMassProperties','InvokeMethod',$null,$model,@(0)) }
    T 'createmp'   { $x = [System.__ComObject].InvokeMember('CreateMassProperty','InvokeMethod',$null,$model,@()); "type=$($x.GetType().FullName)" }
    T 'getbodies2' { $b = [System.__ComObject].InvokeMember('GetBodies2','InvokeMethod',$null,$model,@($true,0)); if($null -eq $b){"null"}else{"count=$(@($b).Count)"} }
    T 'getcomponents' { $a = [System.__ComObject].InvokeMember('GetComponents','InvokeMethod',$null,$model,@($true)); if($null -eq $a){"null"}else{"count=$(@($a).Count)"} }
    T 'partbox'    { $b = [System.__ComObject].InvokeMember('GetPartBox','InvokeMethod',$null,$model,@($true,$false)); ($b | Out-String).Trim() }
    T 'getassembly' { $a = [System.__ComObject].InvokeMember('GetAssembly','InvokeMethod',$null,$model,@()); if($null -eq $a){"null"}else{"ok"} }
    T 'saveas_png' { [System.__ComObject].InvokeMember('SaveAs3','InvokeMethod',$null,$model,@("$PSScriptRoot\probe2_view.png","",0,0)) ; "done" }
}
Write-Json $out "$PSScriptRoot\sw_probe2.json"
Write-Output "DONE"
try { Invoke-SW $sw 'ExitApp' @() | Out-Null } catch {}
Start-Sleep -Seconds 3
Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
