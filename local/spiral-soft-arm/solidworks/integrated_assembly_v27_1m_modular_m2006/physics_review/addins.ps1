$base='HKLM:\SOFTWARE\SolidWorks\SOLIDWORKS 2026\AddIns'
$o=@()
Get-ChildItem $base | ForEach-Object {
  $p=Get-ItemProperty $_.PSPath
  $o += ("{0}  Title='{1}'  Desc='{2}'" -f $_.PSChildName, $p.Title, $p.Description)
}
$o | Out-String
