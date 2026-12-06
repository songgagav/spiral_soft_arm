$g='{83A33D31-27C5-11CE-BFD4-00400513BB57}'
$k="HKLM:\SOFTWARE\Classes\TypeLib\$g"
Get-ChildItem $k -Recurse -ErrorAction SilentlyContinue | ForEach-Object {
  $p = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
  $props = @()
  foreach($pp in $p.PSObject.Properties){ if($pp.Name -notlike 'PS*'){ $props += ("{0}='{1}'" -f $pp.Name, $pp.Value) } }
  $rel = $_.PSPath.Replace("Microsoft.PowerShell.Core\Registry::HKEY_LOCAL_MACHINE\SOFTWARE\Classes\TypeLib\{83A33D31-27C5-11CE-BFD4-00400513BB57}",'')
  "$rel  ::  $($props -join '  ')"
}
"=== also HKCR via .NET ==="
try {
  $t = [System.Type]::GetTypeFromProgID('SldWorks.Application')
  $t.GUID
} catch { $_.Exception.Message }
"=== CLSID 666aaee2 tree ==="
Get-ChildItem 'HKLM:\SOFTWARE\Classes\CLSID\{666aaee2-7a21-40fc-b768-2078840a88c3}' -Recurse -ErrorAction SilentlyContinue | ForEach-Object {
  $p = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
  $props = @()
  foreach($pp in $p.PSObject.Properties){ if($pp.Name -notlike 'PS*'){ $props += ("{0}='{1}'" -f $pp.Name, $pp.Value) } }
  "$($_.PSPath.Replace('Microsoft.PowerShell.Core\Registry::HKEY_LOCAL_MACHINE\SOFTWARE\Classes\CLSID\{666aaee2-7a21-40fc-b768-2078840a88c3}',''))  ::  $($props -join '  ')"
}
