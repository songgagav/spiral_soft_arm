$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.swconst.dll")
Add-Type -Path "$PSScriptRoot\SwTool6.cs" -ReferencedAssemblies 'System.Core.dll','System.dll',"$RD\SolidWorks.Interop.sldworks.dll","$RD\SolidWorks.Interop.swconst.dll"
$before = @(Get-Process SLDWORKS -ErrorAction SilentlyContinue | ForEach-Object { $_.Id })
$out = [SwI.Tool6]::Run("$PSScriptRoot\sw_work.step", $PSScriptRoot)
$out
"=== loaded modules in SLDWORKS matching step/import/hoops ==="
foreach($p in (Get-Process SLDWORKS -ErrorAction SilentlyContinue)){
  try {
    $p.Modules | Where-Object { $_.ModuleName -match 'step|import|hoops|igs|iges|stl' } | ForEach-Object { "  $($_.ModuleName)  $($_.FileName)" }
  } catch { "  MODULE_ENUM_FAILED: $($_.Exception.Message)" }
}
"=== api-ms-win-crt presence via .NET ==="
foreach($n in @('api-ms-win-crt-runtime-l1-1-0.dll','api-ms-win-crt-heap-l1-1-0.dll')){
  $p = Join-Path $env:SystemRoot "System32\$n"
  "{0} : {1}" -f $n, (Test-Path -LiteralPath $p)
}
Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
