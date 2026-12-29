param([string[]]$Models=@('M2006','M3508'))
$ErrorActionPreference='Stop'
$d=$PSScriptRoot
$single=@(Get-Process -Name SLDWORKS -ErrorAction SilentlyContinue)
if($single.Count -ne 1 -or $single[0].Id -ne [int](Get-Content -LiteralPath "$d\pid.txt")){throw "SW process count/PID mismatch $($single.Id)"}
$r='D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist'
[void][Reflection.Assembly]::LoadFrom("$r\SolidWorks.Interop.sldworks.dll")
[void][Reflection.Assembly]::LoadFrom("$r\SolidWorks.Interop.swmotionstudy.dll")
$refs=@((Join-Path $PSHOME 'System.Private.CoreLib.dll'),(Join-Path $PSHOME 'System.Runtime.dll'),(Join-Path $PSHOME 'System.Collections.dll'),(Join-Path $PSHOME 'System.Linq.dll'),(Join-Path $PSHOME 'System.Text.Encoding.Extensions.dll'),'System.Core.dll','System.dll',"$r\SolidWorks.Interop.sldworks.dll","$r\SolidWorks.Interop.swmotionstudy.dll")
Add-Type -Path @((Join-Path $d '..\joint_proxy_pilot\SwJointProbe.cs'),"$d\Portable59.cs") -ReferencedAssemblies $refs
foreach($m in $Models){
 $dir=Join-Path (Get-Location).Path "迭代_v59\运动复查\原生装配\$m"
 [Portable59]::Run($single[0].Id,$dir,$m)
}
