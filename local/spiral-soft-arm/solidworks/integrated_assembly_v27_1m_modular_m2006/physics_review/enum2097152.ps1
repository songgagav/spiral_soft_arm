$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$c=[System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.swconst.dll")
foreach($ty in $c.GetTypes()){
  if($ty.IsEnum -and $ty.Name -match 'FileLoadError'){
    "--- $($ty.FullName) ---"
    foreach($v in [Enum]::GetValues($ty)){ $iv=[int]$v; if($iv -eq 2097152 -or $iv -eq 1){ "  {0} = {1}   <== MATCH" -f $v,$iv } }
  }
}
