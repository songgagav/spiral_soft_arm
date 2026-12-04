$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$a=[System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
$t=$a.GetType('SolidWorks.Interop.sldworks.IInterferenceDetectionMgr')
foreach($m in $t.GetMethods()){ "  {0}({1}) -> {2}" -f $m.Name,(($m.GetParameters()|%{$_.ParameterType.Name+' '+$_.Name}) -join ', '),$m.ReturnType.Name }
