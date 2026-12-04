$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$a=[System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
foreach($tn in @('SolidWorks.Interop.sldworks.IModelDocExtension','SolidWorks.Interop.sldworks.IModelDoc2')){
  $t=$a.GetType($tn)
  foreach($m in $t.GetMethods()){
    if($m.Name -match 'SaveAs|GetMassProperties|Capture|SaveBMP|GetMassProp'){
      $parts=@()
      foreach($p in $m.GetParameters()){
        $byref=''; if($p.ParameterType.IsByRef){$byref='&'}
        $out=''; if($p.IsOut){$out='[out]'}
        $parts += ('{0} {1}{2}{3}' -f $p.ParameterType.Name,$p.Name,$byref,$out)
      }
      '{0}.{1}({2}) -> {3}' -f $tn,$m.Name,($parts -join ', '),$m.ReturnType.Name
    }
  }
}
