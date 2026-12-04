$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$a=[System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
$t=$a.GetType('SolidWorks.Interop.sldworks.InterferenceDetectionMgr')
"type=$t"
"interfaces: " + (($t.GetInterfaces()|%{$_.Name}) -join ', ')
foreach($m in $t.GetMethods()){ "  M {0}({1}) -> {2}" -f $m.Name,(($m.GetParameters()|%{$_.ParameterType.Name+' '+$_.Name}) -join ', '),$m.ReturnType.Name }
