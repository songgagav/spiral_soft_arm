$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$c=[System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.swconst.dll")
"--- swOpenDocOptions_e ---"
$t=$c.GetType('SolidWorks.Interop.swconst.swOpenDocOptions_e')
foreach($v in [Enum]::GetValues($t)){ "  $v = " + [int]$v }
"--- DocumentSpecification classes ---"
foreach($ty in $c.GetTypes()){ if($ty.Name -like '*DocumentSpecification*'){ "  $($ty.FullName)  interface=$($ty.IsInterface)" } }
$s=[System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
"--- swDocumentTypes_e ---"
$t2=$s.GetType('SolidWorks.Interop.swconst.swDocumentTypes_e')
if($t2){ foreach($v in [Enum]::GetValues($t2)){ "  $v = " + [int]$v } } else { "not in sldworks" }
