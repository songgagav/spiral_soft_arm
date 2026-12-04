$ErrorActionPreference = 'Continue'
. "$PSScriptRoot\swlate.ps1"
$out = @{}
$path = Join-Path $PSScriptRoot 'ascii_2.step'

$id = [System.Security.Principal.WindowsIdentity]::GetCurrent()
$pr = New-Object System.Security.Principal.WindowsPrincipal($id)
$out['is_admin'] = $pr.IsInRole([System.Security.Principal.WindowsBuiltInRole]::Administrator)

$g='{83A33D31-27C5-11CE-BFD4-00400513BB57}'
$out['reg_1_0_children'] = @(Get-ChildItem "HKLM:\SOFTWARE\Classes\TypeLib\$g\1.0" -Recurse -ErrorAction SilentlyContinue | ForEach-Object { $_.PSPath })
$out['reg_22_0_children'] = @(Get-ChildItem "HKLM:\SOFTWARE\Classes\TypeLib\$g\22.0" -Recurse -ErrorAction SilentlyContinue | ForEach-Object { $_.PSPath })

$sw = New-Object -ComObject SldWorks.Application
function T($label, $sb) {
    try { $v = & $sb; $out[$label] = @{ ok=$true; value = (($v | Out-String).Trim()) } }
    catch { $out[$label] = @{ ok=$false; err = $_.Exception.Message; hr = ('0x{0:X8}' -f $_.Exception.HResult) } }
}
function IM($name,$flags,$target,$args) { [System.__ComObject].InvokeMember($name,$flags,$null,$target,$args) }

T 'm0_revision'   { IM 'RevisionNumber' 'InvokeMethod' $sw @() }
T 'm1_userpref'   { IM 'GetUserPreferenceStringValue' 'InvokeMethod' $sw @(1) }
T 'm1_userpref2'  { IM 'GetUserPreferenceStringValue' 'InvokeMethod' $sw @([int]1) }
T 'm1_visibleprop'{ IM 'Visible' 'GetProperty' $sw $null }
T 'open_6_plain'  { $m = IM 'OpenDoc6' 'InvokeMethod' $sw @($path,1,1,"",0,0); "null=$($null -eq $m)" }
T 'open_6_noref'  { $e=0;$w=0; $m = IM 'OpenDoc6' 'InvokeMethod' $sw @($path,1,1,"",$e,$w); "null=$($null -eq $m)" }
T 'open_6_ref'    { $e=0;$w=0; $m = IM 'OpenDoc6' 'InvokeMethod' $sw @($path,1,1,"",[ref]$e,[ref]$w); "null=$($null -eq $m) e=$e w=$w" }

Write-Json $out "$PSScriptRoot\sw_probe12.json"
Write-Output "DONE"
try { IM 'ExitApp' 'InvokeMethod' $sw @() | Out-Null } catch {}
Start-Sleep -Seconds 3
Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
