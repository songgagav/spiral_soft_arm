param([string]$Mode='dump', [string]$Out='dump.txt', [string[]]$Files=@())
$ErrorActionPreference = 'Continue'
. "$PSScriptRoot\swlate.ps1"
$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.swconst.dll")
Add-Type -Path "$PSScriptRoot\SwTool.cs" -ReferencedAssemblies 'System.Core.dll','System.dll',"$RD\SolidWorks.Interop.sldworks.dll","$RD\SolidWorks.Interop.swconst.dll"
$argv = @($Mode, $Out) + $Files
[SwI.Tool]::MainEntry($argv)
Write-Output "WROTE $Out"
Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
