param([string]$Out='tool3.txt', [string]$Native='', [string]$Step='')
$ErrorActionPreference = 'Continue'
$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.swconst.dll")
Add-Type -Path "$PSScriptRoot\SwTool3.cs" -ReferencedAssemblies 'System.Core.dll','System.dll',"$RD\SolidWorks.Interop.sldworks.dll","$RD\SolidWorks.Interop.swconst.dll"
$argv = @($Out)
if($Native){ $argv += $Native } else { $argv += '' }
if($Step){ $argv += $Step } else { $argv += '' }
[SwI.Tool3]::MainEntry($argv)
Write-Output "WROTE $Out"
Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
