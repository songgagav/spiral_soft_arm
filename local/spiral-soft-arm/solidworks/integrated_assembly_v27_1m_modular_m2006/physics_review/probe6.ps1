$ErrorActionPreference = 'Continue'
. "$PSScriptRoot\swlate.ps1"
$out = @{}
$sw = New-SW
$path = Join-Path $PSScriptRoot 'ascii_2.step'

function T($label, $sb) {
    try { $v = & $sb; $out[$label] = @{ ok=$true; value = (($v | Out-String).Trim()) } }
    catch { $out[$label] = @{ ok=$false; err = $_.Exception.Message; hr = ('0x{0:X8}' -f $_.Exception.HResult) } }
}

# CORRECT order: (DocumentType, FileName, Options, Configuration, [ref]Errors, [ref]Warnings)
T 'opendoc6_correct' {
    $e = 0; $w = 0
    $oa = [object[]]@(1, $path, 1, "", [ref]$e, [ref]$w)
    $m = [System.__ComObject].InvokeMember('OpenDoc6','InvokeMethod',$null,$sw,$oa)
    "null=$($null -eq $m) errs=$e warns=$w"
}

$model = $null
$e = 0; $w = 0
try {
    $oa = [object[]]@(1, $path, 1, "", [ref]$e, [ref]$w)
    $model = [System.__ComObject].InvokeMember('OpenDoc6','InvokeMethod',$null,$sw,$oa)
    $out['errs'] = $e; $out['warns'] = $w
} catch { $out['open_err'] = $_.Exception.Message }

$out['model_null'] = ($null -eq $model)

if ($null -ne $model) {
    T 'title'   { [System.__ComObject].InvokeMember('Title','GetProperty',$null,$model,$null) }
    T 'pathnm'  { [System.__ComObject].InvokeMember('PathName','GetProperty',$null,$model,$null) }
    T 'doctype' { [System.__ComObject].InvokeMember('GetType','InvokeMethod',$null,$model,@()) }
    T 'bodies2' { $b = [System.__ComObject].InvokeMember('GetBodies2','InvokeMethod',$null,$model,@($true,0)); if($null -eq $b){"null"}else{"n=$(@($b).Count)"} }
    T 'comps'   { $a = [System.__ComObject].InvokeMember('GetComponents','InvokeMethod',$null,$model,@($true)); if($null -eq $a){"null"}else{"n=$(@($a).Count)"} }
    T 'partbox' { $b = [System.__ComObject].InvokeMember('GetPartBox','InvokeMethod',$null,$model,@($true,$false)); ($b|Out-String).Trim() }
    T 'createmp'{ $x = [System.__ComObject].InvokeMember('CreateMassProperty','InvokeMethod',$null,$model,@()); if($null -eq $x){"null"}else{"ok"} }
    T 'getasm'  { $a = [System.__ComObject].InvokeMember('GetAssembly','InvokeMethod',$null,$model,@()); if($null -eq $a){"null"}else{"ok"} }
    T 'getmassprops0' { $g = [System.__ComObject].InvokeMember('GetMassProperties','InvokeMethod',$null,$model,@(0)); ($g|Out-String).Trim() }
}

Write-Json $out "$PSScriptRoot\sw_probe6.json"
Write-Output "DONE"
try { Invoke-SW $sw 'ExitApp' @() | Out-Null } catch {}
Start-Sleep -Seconds 3
Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
