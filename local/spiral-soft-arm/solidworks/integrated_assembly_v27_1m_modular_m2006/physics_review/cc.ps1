$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.swconst.dll")
try {
  Add-Type -Path "$PSScriptRoot\SwTool6.cs" -ReferencedAssemblies 'System.Core.dll','System.dll',"$RD\SolidWorks.Interop.sldworks.dll","$RD\SolidWorks.Interop.swconst.dll" -ErrorAction Stop
  "COMPILE OK"
} catch {
  $c = $_.Exception
  while ($c) { "[" + $c.GetType().FullName + "] " + $c.Message; $c = $c.InnerException }
}
