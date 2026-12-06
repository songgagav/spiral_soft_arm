$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$a=[System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
"--- InterferenceDetectionMgr members ---"
$t=$a.GetType('SolidWorks.Interop.sldworks.InterferenceDetectionMgr')
foreach($m in $t.GetMembers()){ "  $($m.MemberType) $($m.Name)" }
"--- native sldasm samples ---"
Get-ChildItem 'C:\Users\Public\Documents\SOLIDWORKS' -Recurse -Filter *.sldasm -ErrorAction SilentlyContinue | Select-Object -First 5 -ExpandProperty FullName
