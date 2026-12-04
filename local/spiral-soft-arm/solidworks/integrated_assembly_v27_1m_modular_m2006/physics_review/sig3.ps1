$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$a=[System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
$t=$a.GetType('SolidWorks.Interop.sldworks.ISldWorks')
foreach($m in $t.GetMethods()){
  if($m.Name -match 'File|Import|Open|Load|Read'){
    $parts=@()
    foreach($p in $m.GetParameters()){
      $byref=''; if($p.ParameterType.IsByRef){$byref='&'}
      $out=''; if($p.IsOut){$out='[out]'}
      $parts += ('{0} {1}{2}{3}' -f $p.ParameterType.Name,$p.Name,$byref,$out)
    }
    '{0}: ({1})' -f $m.Name, ($parts -join ', ')
  }
}
