$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.swconst.dll")
Add-Type -Path "$PSScriptRoot\SwTool6.cs" -ReferencedAssemblies 'System.Core.dll','System.dll',"$RD\SolidWorks.Interop.sldworks.dll","$RD\SolidWorks.Interop.swconst.dll"
$out = [SwI.Tool6]::Run("$PSScriptRoot\sw_work.step", $PSScriptRoot)
$out | Out-Null
$p = Get-Process SLDWORKS -ErrorAction SilentlyContinue | Select-Object -First 1
if($p){
  $names = @($p.Modules | ForEach-Object { $_.ModuleName })
  "total modules: $($names.Count)"
  "--- containing 'step'/'imp'/'hoop'/'igs'/'stl' ---"
  $names | Where-Object { $_ -match 'step|imp|hoop|igs|stl|convert|trans' } | ForEach-Object { "  $_" }
  "--- sample of sld* modules ---"
  ($names | Where-Object { $_ -like 'sld*' } | Select-Object -First 25) -join ', '
}
Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
