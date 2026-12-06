$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$a=[System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
foreach($tn in 'IPartDoc','IModelDoc2','IModelDocExtension'){
 $t=$a.GetType("SolidWorks.Interop.sldworks.$tn")
 foreach($m in $t.GetMethods()){ if($m.Name -match 'GetPartBox|GetMassProperties|GetBodies2|BoundingBox|GetBoundingBox'){
  $parts=@(); foreach($p in $m.GetParameters()){ $byref=''; if($p.ParameterType.IsByRef){$byref='&'}; $parts += ('{0} {1}{2}' -f $p.ParameterType.Name,$p.Name,$byref) }
  "  $tn.{0}({1}) -> {2}" -f $m.Name,($parts -join ', '),$m.ReturnType.Name } }
}
