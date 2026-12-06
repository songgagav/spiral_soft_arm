$out=@()
$out += "== registry classes for STEP extensions =="
foreach($k in @('HKLM:\SOFTWARE\Classes\.step','HKLM:\SOFTWARE\Classes\.stp','HKLM:\SOFTWARE\Classes\.igs')){
  if(Test-Path $k){ $out += "  $k -> " + (Get-ItemProperty $k).'(default)' }
  else { $out += "  $k : absent" }
}
$out += "== SolidWorks translator registry keys =="
foreach($k in @('HKLM:\SOFTWARE\SolidWorks\SOLIDWORKS 2026\Translators','HKLM:\SOFTWARE\SolidWorks\SOLIDWORKS 2026\Import','HKLM:\SOFTWARE\SolidWorks\SOLIDWORKS 2026\FileConverters')){
  $out += "  $k : " + (Test-Path $k)
}
$out += "== search registry for '3D Interconnect' =="
try { Get-ChildItem 'HKLM:\SOFTWARE\SolidWorks\SOLIDWORKS 2026' -ErrorAction Stop | ForEach-Object { $out += "   " + $_.PSChildName } } catch { $out += "  ERR" }
$out += "== VC++ runtime / mfc =="
foreach($d in @('D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS','C:\Windows\System32')){
  foreach($f in @('mfc140u.dll','vcruntime140.dll','msvcp140.dll','mfc140.dll')){
    $p = Join-Path $d $f
    if(Test-Path $p){ $out += "  $p  $((Get-Item $p).VersionInfo.FileVersion)" }
  }
}
$out += "== dll sizes/dates of translator dlls =="
foreach($f in @('sldstepu.dll','sldimporttabu.dll','sldHoopsExImportu.dll')){
  $p="D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\$f"
  if(Test-Path $p){ $i=Get-Item $p; $out += ("  {0} {1} bytes {2} v{3}" -f $f,$i.Length,$i.LastWriteTime,$i.VersionInfo.FileVersion) }
}
$out += "== other import-related dlls present? =="
Get-ChildItem 'D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS' -Filter '*step*' | ForEach-Object { $out += "  " + $_.Name }
Get-ChildItem 'D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS' -Filter '*import*' | ForEach-Object { $out += "  " + $_.Name }
Get-ChildItem 'D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS' -Filter 'sld*u.dll' | Measure-Object | ForEach-Object { $out += "  sld*u.dll count: $($_.Count)" }
[System.IO.File]::WriteAllText("$PSScriptRoot\diag2.txt", ($out -join "`n"), (New-Object System.Text.UTF8Encoding($false)))
"DONE"
