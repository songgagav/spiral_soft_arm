$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$a=[System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
$t=$a.GetType('SolidWorks.Interop.sldworks.ISldWorks')
foreach($m in $t.GetMethods()){ if($m.Name -match 'License|Version|Build'){ $parts=@(); foreach($p in $m.GetParameters()){ $parts += ('{0} {1}' -f $p.ParameterType.Name,$p.Name) }; '{0}({1}) -> {2}' -f $m.Name,($parts -join ', '),$m.ReturnType.Name } }
"--- enums with License ---"
foreach($ty in $a.GetTypes()){ if($ty.Name -match 'License'){ $ty.FullName } }
$c=[System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.swconst.dll")
foreach($ty in $c.GetTypes()){ if($ty.Name -match 'License|Product|Edition'){ $ty.FullName } }
