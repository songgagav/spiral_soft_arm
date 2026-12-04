$ErrorActionPreference = 'Continue'
. "$PSScriptRoot\swlate.ps1"
$out = @{}
$sw = New-Object -ComObject SldWorks.Application
$path = Join-Path $PSScriptRoot 'ascii_2.step'

function T($label, $sb) {
    try { $v = & $sb; $out[$label] = @{ ok=$true; value = (($v | Out-String).Trim()) } }
    catch { $out[$label] = @{ ok=$false; err = $_.Exception.Message; hr = ('0x{0:X8}' -f $_.Exception.HResult) } }
}

# 1. direct PS COM call, docType first
T 'ps1_doctype_first' {
    $e = 0; $w = 0
    $m = $sw.OpenDoc6(1, $path, 1, "", [ref]$e, [ref]$w)
    "null=$($null -eq $m) errs=$e warns=$w"
}
# 2. direct PS COM call, filename first (docs order variant)
T 'ps2_filename_first' {
    $e = 0; $w = 0
    $m = $sw.OpenDoc6($path, 1, 1, "", [ref]$e, [ref]$w)
    "null=$($null -eq $m) errs=$e warns=$w"
}
# 3. Type.InvokeMember with ParameterModifier marking out params
T 'ps3_parammodifier' {
    $e = 0; $w = 0
    $t = [System.Type]::GetTypeFromProgID('SldWorks.Application')
    $pm = New-Object System.Reflection.ParameterModifier(6)
    $pm[4] = $true; $pm[5] = $true
    $m = $t.InvokeMember('OpenDoc6','InvokeMethod',$null,$sw,@([int]1,$path,[int]1,'',[ref]$e,[ref]$w),$null,$null,@($pm))
    "null=$($null -eq $m) errs=$e warns=$w"
}
# 4. LoadFile4 direct
T 'ps4_loadfile4' {
    $e = 0; $w = 0
    $m = $sw.LoadFile4($path, "", $e, [ref]$w, "")
    "null=$($null -eq $m) errs=$e warns=$w"
}
# 5. OpenDoc7 direct
T 'ps5_opendoc7' {
    $e = 0; $w = 0
    $m = $sw.OpenDoc7($path, 1, 1, "", $false, "", [ref]$e, [ref]$w)
    "null=$($null -eq $m) errs=$e warns=$w"
}
# 6. sanity: simple props via direct call
T 'ps6_revision' { $sw.RevisionNumber() }
T 'ps7_visible'   { $sw.Visible }

Write-Json $out "$PSScriptRoot\sw_probe10.json"
Write-Output "DONE"
try { [System.__ComObject].InvokeMember('ExitApp','InvokeMethod',$null,$sw,@()) | Out-Null } catch {}
Start-Sleep -Seconds 3
Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
