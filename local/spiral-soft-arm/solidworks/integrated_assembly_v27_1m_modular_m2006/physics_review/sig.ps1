$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$a=[System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
$t=$a.GetType('SolidWorks.Interop.sldworks.ISldWorks')
foreach($n in @('LoadFile4','OpenDoc6','OpenDoc7','GetImportFileData','LoadFile4')){
  $m=$t.GetMethod($n)
  if($m){
    $parts=@()
    foreach($p in $m.GetParameters()){
      $byref=''; if($p.ParameterType.IsByRef){$byref='&'}
      $out=''; if($p.IsOut){$out='[out]'}
      $parts += ('{0} {1}{2}{3}' -f $p.ParameterType.Name,$p.Name,$byref,$out)
    }
    '{0}: ({1})' -f $n, ($parts -join ', ')
  } else { "$n NOT FOUND" }
}
