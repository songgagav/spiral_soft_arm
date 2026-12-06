$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$a=[System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
"--- IAssemblyDoc all methods (bbox/mass/interference) ---"
$t=$a.GetType('SolidWorks.Interop.sldworks.IAssemblyDoc')
foreach($m in $t.GetMethods()){ if($m.Name -match 'Box|Mass|Interference|Bodies|Solid'){ "  {0}({1}) -> {2}" -f $m.Name,(($m.GetParameters()|%{$_.ParameterType.Name+' '+$_.Name}) -join ', '),$m.ReturnType.Name } }
"--- IPartDoc GetPartBox / GetBodies2 ---"
$t=$a.GetType('SolidWorks.Interop.sldworks.IPartDoc')
foreach($m in $t.GetMethods()){ if($m.Name -match 'GetPartBox|GetBodies2'){ "  {0}({1}) -> {2}" -f $m.Name,(($m.GetParameters()|%{$_.ParameterType.Name+' '+$_.Name}) -join ', '),$m.ReturnType.Name } }
"--- ISldWorks methods with 'GetBox'/'PartBox' ---"
$t=$a.GetType('SolidWorks.Interop.sldworks.ISldWorks')
foreach($m in $t.GetMethods()){ if($m.Name -match 'Box|GetBodies'){ "  {0}({1}) -> {2}" -f $m.Name,(($m.GetParameters()|%{$_.ParameterType.Name+' '+$_.Name}) -join ', '),$m.ReturnType.Name } }
