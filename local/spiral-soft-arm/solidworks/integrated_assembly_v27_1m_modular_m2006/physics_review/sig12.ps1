$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$a=[System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
foreach($tn in 'IModelDoc2','IModelDocExtension'){
"--- $tn ---"
$t=$a.GetType("SolidWorks.Interop.sldworks.$tn")
foreach($m in $t.GetMethods()){ if($m.Name -match 'Bodies|PartBox|BoundingBox|Interference'){ "  {0}({1}) -> {2}" -f $m.Name,(($m.GetParameters()|%{$_.ParameterType.Name+' '+$_.Name}) -join ', '),$m.ReturnType.Name } }
}
