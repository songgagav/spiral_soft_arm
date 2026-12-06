param([string]$Out='tool5.txt', [string]$WorkDir=$PWD, [string]$Native='')
$ErrorActionPreference = 'Continue'
$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.swconst.dll")
Add-Type -Path "$PSScriptRoot\SwTool5.cs" -ReferencedAssemblies 'System.Core.dll','System.dll',"$RD\SolidWorks.Interop.sldworks.dll","$RD\SolidWorks.Interop.swconst.dll"
[SwI.Tool5]::MainEntry(@($Out,$WorkDir,$Native))
Write-Output "WROTE $Out"
Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
