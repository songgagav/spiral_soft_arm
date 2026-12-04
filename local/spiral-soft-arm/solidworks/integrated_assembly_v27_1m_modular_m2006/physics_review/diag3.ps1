$out=@()
$out += "== ImportSettings =="
try { Get-ItemProperty 'HKLM:\SOFTWARE\SolidWorks\SOLIDWORKS 2026\ImportSettings' | Format-List | Out-String | ForEach-Object { $out += $_.Trim() } } catch { $out += "ERR" }
$out += "== IgesSettings =="
try { Get-ItemProperty 'HKLM:\SOFTWARE\SolidWorks\SOLIDWORKS 2026\IgesSettings' | Format-List | Out-String | ForEach-Object { $out += $_.Trim() } } catch { $out += "ERR" }
$out += "== SW Event Log (registry) =="
try { Get-ItemProperty 'HKLM:\SOFTWARE\SolidWorks\SOLIDWORKS 2026\SW Event Log' | Format-List | Out-String | ForEach-Object { $out += $_.Trim() } } catch { $out += "ERR" }
[System.IO.File]::WriteAllText("$PSScriptRoot\diag3.txt", ($out -join "`n"), (New-Object System.Text.UTF8Encoding($false)))
"DONE"
