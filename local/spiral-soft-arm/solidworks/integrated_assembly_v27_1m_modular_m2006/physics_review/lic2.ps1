$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$c=[System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.swconst.dll")
foreach($ty in $c.GetTypes()){
  if($ty.IsEnum -and $ty.Name -match 'Toggle|Preference'){ 
    foreach($v in [Enum]::GetValues($ty)){ if($v.ToString() -match '3D|Interconnect|Import|STEP|Translator'){ '{0}.{1} = {2}' -f $ty.Name,$v,[int]$v } }
  }
}
