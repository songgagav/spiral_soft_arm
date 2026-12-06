$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.swconst.dll")
Add-Type -Path "$PSScriptRoot\SwTool6.cs" -ReferencedAssemblies 'System.Core.dll','System.dll',"$RD\SolidWorks.Interop.sldworks.dll","$RD\SolidWorks.Interop.swconst.dll"
$out = [SwI.Tool6]::Run("$PSScriptRoot\sw_work.step", $PSScriptRoot)
$out
"=== SLDWORKS modules (count) ==="
$p = Get-Process SLDWORKS -ErrorAction SilentlyContinue | Select-Object -First 1
if($p){
  try { $m = @($p.Modules); "total modules: $($m.Count)" } catch { "MODULE_ENUM_FAILED: $($_.Exception.Message)" }
} else { "no SLDWORKS process" }
Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
