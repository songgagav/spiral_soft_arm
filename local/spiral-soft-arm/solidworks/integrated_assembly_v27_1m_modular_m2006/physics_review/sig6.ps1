$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$a=[System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
"--- types with 'Interference' ---"
foreach($t in $a.GetTypes()){ if($t.IsPublic -and $t.Name -match 'Interference'){ "  $($t.FullName)  interface=$($t.IsInterface)" } }
"--- IAssemblyDoc methods with Interference ---"
$t=$a.GetType('SolidWorks.Interop.sldworks.IAssemblyDoc')
foreach($m in $t.GetMethods()){ if($m.Name -match 'Interference'){
  $parts=@(); foreach($p in $m.GetParameters()){ $byref=''; if($p.ParameterType.IsByRef){$byref='&'}; $out=''; if($p.IsOut){$out='[out]'}; $parts += ('{0} {1}{2}{3}' -f $p.ParameterType.Name,$p.Name,$byref,$out) }
  "  {0}({1}) -> {2}" -f $m.Name,($parts -join ', '),$m.ReturnType.FullName } }
"--- IInterferenceDetection members ---"
$t2=$a.GetType('SolidWorks.Interop.sldworks.IInterferenceDetection')
if($t2){ foreach($m in $t2.GetMembers()){ "  $($m.Name)" } } else { "NOT FOUND" }
