$g='{83A33D31-27C5-11CE-BFD4-00400513BB57}'
$k="HKLM:\SOFTWARE\Classes\TypeLib\$g"
"ROOT: $k"
Get-ChildItem $k -ErrorAction SilentlyContinue | ForEach-Object {
  "  version subkey: $($_.PSChildName)"
  Get-ChildItem $_.PSPath -ErrorAction SilentlyContinue | ForEach-Object {
    $p = Get-ItemProperty $_.PSPath
    "    $($_.PSChildName) : default='$($p.'(default)')'"
    foreach($sub in @('0\win32','0\win64','1\win32','1\win64')){
      $sp = Join-Path $_.PSPath $sub
      if(Test-Path $sp){ "      $sub -> '$((Get-ItemProperty $sp).'(default)')'" }
    }
  }
}
"--- CLSID for SldWorks.Application ---"
Get-ChildItem 'HKLM:\SOFTWARE\Classes\CLSID' -ErrorAction SilentlyContinue | ForEach-Object {
  $d = (Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue).'(default)'
  if($d -like '*SolidWorks.Application*'){ "{0} = {1}" -f $_.PSChildName, $d }
}
"--- Progid ---"
Get-ItemProperty 'HKLM:\SOFTWARE\Classes\SldWorks.Application\CLSID' -ErrorAction SilentlyContinue | Out-String
