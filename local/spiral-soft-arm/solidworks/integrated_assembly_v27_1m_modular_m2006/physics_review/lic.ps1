$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$c=[System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.swconst.dll")
$t=$c.GetType('SolidWorks.Interop.swconst.swLicenseType_e')
"--- swLicenseType_e ---"
foreach($v in [Enum]::GetValues($t)){ "  $v = " + [int]$v }
"--- swSolidworksEditionOptions_e ---"
$t2=$c.GetType('SolidWorks.Interop.swconst.swSolidworksEditionOptions_e')
foreach($v in [Enum]::GetValues($t2)){ "  $v = " + [int]$v }
