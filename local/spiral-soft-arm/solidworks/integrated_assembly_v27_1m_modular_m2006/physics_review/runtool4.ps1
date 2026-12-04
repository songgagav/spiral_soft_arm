param([string]$Out='tool4.txt', [string[]]$Files=@())
$ErrorActionPreference = 'Stop'
$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.swconst.dll")
try {
  Add-Type -Path "$PSScriptRoot\SwTool4.cs" -ReferencedAssemblies 'System.Core.dll','System.dll',"$RD\SolidWorks.Interop.sldworks.dll","$RD\SolidWorks.Interop.swconst.dll"
} catch {
  $e=$_.Exception; while($e){ Write-Host ("ADDERR: " + $e.Message); $e=$e.InnerException }
}
$ty = [System.Type]::GetType('SwI.Tool4, SwTool4') 
Write-Host ("ty=" + ($null -ne $ty))
[SwI.Tool4]::MainEntry((@($Out) + $Files))
Write-Output "WROTE $Out"
Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
