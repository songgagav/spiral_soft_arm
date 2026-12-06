$ErrorActionPreference = 'Continue'
. "$PSScriptRoot\swlate.ps1"

$out = @{}
$sw = New-SW

function T($label, $sb) {
    try { $v = & $sb; $out[$label] = @{ ok=$true; value = (($v | Out-String).Trim()) } }
    catch { $out[$label] = @{ ok=$false; err = $_.Exception.Message; hr = ('0x{0:X8}' -f $_.Exception.HResult) } }
}

$path = Join-Path $PSScriptRoot 'ascii_2.step'

# V1: OpenDoc6 6-arg with [ref] int
T 'v1_ref_int' {
    $e = 0; $w = 0
    $oa = [object[]]@($path, 1, 1, "", [ref]$e, [ref]$w)
    $m = [System.__ComObject].InvokeMember('OpenDoc6','InvokeMethod',$null,$sw,$oa)
    "null=$($null -eq $m) errs=$e warns=$w"
}

# V2: OpenDoc6 6-arg with [ref] to pre-declared [int] typed
T 'v2_ref_typed' {
    [int]$e = 0; [int]$w = 0
    $oa = [object[]]@($path, 1, 1, "", [ref]$e, [ref]$w)
    $m = [System.__ComObject].InvokeMember('OpenDoc6','InvokeMethod',$null,$sw,$oa)
    "null=$($null -eq $m) errs=$e warns=$w"
}

# V3: OpenDoc6 with $null config
T 'v3_null_cfg' {
    $e = 0; $w = 0
    $oa = [object[]]@($path, 1, 1, $null, [ref]$e, [ref]$w)
    $m = [System.__ComObject].InvokeMember('OpenDoc6','InvokeMethod',$null,$sw,$oa)
    "null=$($null -eq $m) errs=$e warns=$w"
}

# V4: LoadFile4
T 'v4_loadfile4' {
    $e = 0; $w = 0
    $oa = [object[]]@($path, "", $e, [ref]$w, "")
    $m = [System.__ComObject].InvokeMember('LoadFile4','InvokeMethod',$null,$sw,$oa)
    "null=$($null -eq $m) errs=$e warns=$w"
}

# V5: LoadFile4 variant 2 (with ImportData)
T 'v5_loadfile4b' {
    $e = 0; $w = 0
    $oa = [object[]]@($path, "r", $e, [ref]$w, "")
    $m = [System.__ComObject].InvokeMember('LoadFile4','InvokeMethod',$null,$sw,$oa)
    "null=$($null -eq $m) errs=$e warns=$w"
}

# V6: OpenDoc7
T 'v6_opendoc7' {
    $e = 0; $w = 0
    $oa = [object[]]@($path, 1, 1, "", $false, "", [ref]$e, [ref]$w)
    $m = [System.__ComObject].InvokeMember('OpenDoc7','InvokeMethod',$null,$sw,$oa)
    "null=$($null -eq $m) errs=$e warns=$w"
}

# V7: OpenDoc6 with out params as plain values (no ref) -> IDispatch may still work
T 'v7_plain' {
    $oa = [object[]]@($path, 1, 1, "", 0, 0)
    $m = [System.__ComObject].InvokeMember('OpenDoc6','InvokeMethod',$null,$sw,$oa)
    "null=$($null -eq $m)"
}

# V8: OpenDoc6 with docType=2 (assembly)
T 'v8_type2' {
    $e = 0; $w = 0
    $oa = [object[]]@($path, 2, 1, "", [ref]$e, [ref]$w)
    $m = [System.__ComObject].InvokeMember('OpenDoc6','InvokeMethod',$null,$sw,$oa)
    "null=$($null -eq $m) errs=$e warns=$w"
}

# V9: read an existing (none) doc count
T 'v9_opendocs' {
    $d = [System.__ComObject].InvokeMember('GetOpenDocumentCount','GetProperty',$null,$sw,$null)
    "count=$d"
}

Write-Json $out "$PSScriptRoot\sw_probe3.json"
Write-Output "DONE"
try { Invoke-SW $sw 'ExitApp' @() | Out-Null } catch {}
Start-Sleep -Seconds 3
Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
