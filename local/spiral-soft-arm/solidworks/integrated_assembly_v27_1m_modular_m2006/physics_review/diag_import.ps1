$ErrorActionPreference='Continue'
$out=@()
# 1. registry: 3D Interconnect / translator registration
foreach($k in @('HKLM:\SOFTWARE\SolidWorks\SOLIDWORKS 2026\AddIns','HKLM:\SOFTWARE\SolidWorks\SOLIDWORKS 2026\3D Interconnect','HKLM:\SOFTWARE\SolidWorks\SOLIDWORKS 2026\Performance')){
  if(Test-Path $k){ $out += "== $k =="; try { Get-ChildItem $k -ErrorAction Stop | ForEach-Object { $out += ("  " + $_.PSChildName) } } catch { $out += "  ERR $($_.Exception.Message)" } }
}
# 2. does sldstepu.dll load?
foreach($dll in @('sldstepu.dll','sldimporttabu.dll')){
  $p="D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\$dll"
  if(Test-Path $p){
    $out += "== $dll =="
    try { $a=[System.Reflection.Assembly]::LoadFrom($p); $out += "  loaded: $($a.FullName)" } catch { $out += "  LOAD FAILED: $($_.Exception.Message)" }
  }
}
# 3. event log for solidworks errors around now
$out += "== Application event log (SolidWorks errors, last 20) =="
try {
  Get-EventLog -LogName Application -EntryType Error -ErrorAction Stop | Where-Object { $_.Source -match 'Solid|SLD' } | Select-Object -First 20 | ForEach-Object {
    $out += ("  {0} | {1} | {2}" -f $_.TimeGenerated, $_.Source, ($_.Message -replace "`r`n"," "))
  }
} catch { $out += "  ERR $($_.Exception.Message)" }
[System.IO.File]::WriteAllText("$PSScriptRoot\diag_import.txt", ($out -join "`n"), (New-Object System.Text.UTF8Encoding($false)))
"DONE"
