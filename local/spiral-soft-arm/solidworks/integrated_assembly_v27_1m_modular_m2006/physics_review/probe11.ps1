$ErrorActionPreference = 'Continue'
. "$PSScriptRoot\swlate.ps1"
$out = @{}
$sw = New-Object -ComObject SldWorks.Application
$path = Join-Path $PSScriptRoot 'ascii_2.step'

function T($label, $sb) {
    try { $v = & $sb; $out[$label] = @{ ok=$true; value = (($v | Out-String).Trim()) } }
    catch { $out[$label] = @{ ok=$false; err = $_.Exception.Message; hr = ('0x{0:X8}' -f $_.Exception.HResult) } }
}

function IM($name,$flags,$target,$args) {
    [System.__ComObject].InvokeMember($name,$flags,$null,$target,$args)
}

# A: docType as [ref] int, filename 2nd, config as string
T 'A_refdt' {
    $e=0;$w=0;$dt=1
    $oa=[object[]]@([ref]$dt,$path,1,"",[ref]$e,[ref]$w)
    $m = IM 'OpenDoc6' 'InvokeMethod' $sw $oa
    "null=$($null -eq $m) errs=$e warns=$w"
}
# B: docType byref, config $null
T 'B_refdt_nullcfg' {
    $e=0;$w=0;$dt=1
    $oa=[object[]]@([ref]$dt,$path,1,$null,[ref]$e,[ref]$w)
    $m = IM 'OpenDoc6' 'InvokeMethod' $sw $oa
    "null=$($null -eq $m) errs=$e warns=$w"
}
# C: filename first, docType byref
T 'C_fn_refdt' {
    $e=0;$w=0;$dt=1
    $oa=[object[]]@($path,[ref]$dt,1,"",[ref]$e,[ref]$w)
    $m = IM 'OpenDoc6' 'InvokeMethod' $sw $oa
    "null=$($null -eq $m) errs=$e warns=$w"
}
# D: 4 args only (no out): (dt, path, 1, "")
T 'D_4arg_refdt' {
    $dt=1
    $oa=[object[]]@([ref]$dt,$path,1,"")
    $m = IM 'OpenDoc6' 'InvokeMethod' $sw $oa
    "null=$($null -eq $m)"
}
# E: 4 args, filename first
T 'E_4arg_fn' {
    $oa=[object[]]@($path,1,1,"")
    $m = IM 'OpenDoc6' 'InvokeMethod' $sw $oa
    "null=$($null -eq $m)"
}
# F: 3 args
T 'F_3arg' {
    $oa=[object[]]@($path,1,1)
    $m = IM 'OpenDoc6' 'InvokeMethod' $sw $oa
    "null=$($null -eq $m)"
}
# G: 5 args (dt, path, opt, cfg, errs)
T 'G_5arg' {
    $e=0;$dt=1
    $oa=[object[]]@([ref]$dt,$path,1,"",[ref]$e)
    $m = IM 'OpenDoc6' 'InvokeMethod' $sw $oa
    "null=$($null -eq $m)"
}
# H: 2 args
T 'H_2arg' {
    $oa=[object[]]@($path,1)
    $m = IM 'OpenDoc6' 'InvokeMethod' $sw $oa
    "null=$($null -eq $m)"
}
# I: 7 args
T 'I_7arg' {
    $e=0;$w=0;$dt=1
    $oa=[object[]]@([ref]$dt,$path,1,"",[ref]$e,[ref]$w,0)
    $m = IM 'OpenDoc6' 'InvokeMethod' $sw $oa
    "null=$($null -eq $m)"
}
# J: 8 args
T 'J_8arg' {
    $e=0;$w=0;$dt=1
    $oa=[object[]]@([ref]$dt,$path,1,"",[ref]$e,[ref]$w,0,0)
    $m = IM 'OpenDoc6' 'InvokeMethod' $sw $oa
    "null=$($null -eq $m)"
}
# K: GetProperty on ActiveDoc / get a doc handle sanity
T 'K_revision_prop' { IM 'RevisionNumber' 'GetProperty' $sw $null }
# L: InvokeMethod with 0 args for RevisionNumber
T 'L_revision_method' { $r = IM 'RevisionNumber' 'InvokeMethod' $sw @(); "r=$r" }
# M: InvokeMethod LoadFile4 with 5 args docType-ish
T 'M_loadfile4' {
    $e=0;$w=0
    $oa=[object[]]@($path,"",$e,[ref]$w,"")
    $m = IM 'LoadFile4' 'InvokeMethod' $sw $oa
    "null=$($null -eq $m) errs=$e warns=$w"
}
# N: LoadFile4 6 args (with ImportData)
T 'N_loadfile4_6' {
    $e=0;$w=0
    $oa=[object[]]@($path,"",$e,[ref]$w,"",0)
    $m = IM 'LoadFile4' 'InvokeMethod' $sw $oa
    "null=$($null -eq $m) errs=$e warns=$w"
}

Write-Json $out "$PSScriptRoot\sw_probe11.json"
Write-Output "DONE"
try { IM 'ExitApp' 'InvokeMethod' $sw @() | Out-Null } catch {}
Start-Sleep -Seconds 3
Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
