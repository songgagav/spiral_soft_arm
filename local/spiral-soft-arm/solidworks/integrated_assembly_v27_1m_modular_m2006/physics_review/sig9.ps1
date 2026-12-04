$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$a=[System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
"--- ISldWorks methods with Interference ---"
$t=$a.GetType('SolidWorks.Interop.sldworks.ISldWorks')
foreach($m in $t.GetMethods()){ if($m.Name -match 'Interference'){ "  {0}({1}) -> {2}" -f $m.Name,(($m.GetParameters()|%{$_.ParameterType.Name+' '+$_.Name}) -join ', '),$m.ReturnType.Name } }
"--- InterferenceDetectionMgrClass members ---"
$t2=$a.GetType('SolidWorks.Interop.sldworks.InterferenceDetectionMgr')
foreach($m in $t2.GetMembers()){ "  {0} {1} ({2})" -f $m.MemberType,$m.Name,(($m.GetParameters()|%{$_.ParameterType.Name+' '+$_.Name}) -join ', ') }
