$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$a=[System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
$t=$a.GetType('SolidWorks.Interop.sldworks.IInterference')
foreach($m in $t.GetProperties()){ "  P {0} : {1}" -f $m.Name,$m.PropertyType.Name }
foreach($m in $t.GetMethods()){ if(-not $m.Name.StartsWith('get_')){ "  M {0}({1}) -> {2}" -f $m.Name,(($m.GetParameters()|%{$_.ParameterType.Name}) -join ', '),$m.ReturnType.Name } }
