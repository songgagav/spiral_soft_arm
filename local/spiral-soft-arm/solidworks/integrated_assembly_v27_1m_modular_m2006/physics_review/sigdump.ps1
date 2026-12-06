$ErrorActionPreference = 'Continue'
. "$PSScriptRoot\swlate.ps1"
$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$out = @{}

Add-Type -Path "$PSScriptRoot\SwBridge.cs" -ReferencedAssemblies 'System.Core.dll','System.dll'
Add-Type -Path "$PSScriptRoot\SwDump.cs" -ReferencedAssemblies 'System.Core.dll','System.dll'
[SwI.Bridge]::Init("$RD\SolidWorks.Interop.sldworks.dll", "$RD\SolidWorks.Interop.swconst.dll")
$a = [SwI.Bridge]::_sld

$out['coclasses'] = [SwI.Dump]::CoClassLike($a)

# ISldWorks members
$ISldWorks = [SwI.Bridge]::GetTypeByName($a, 'SolidWorks.Interop.sldworks.ISldWorks')
$out['ISldWorks_methods'] = @(
  [SwI.Dump]::Sig($ISldWorks,'OpenDoc6'),
  [SwI.Dump]::Sig($ISldWorks,'OpenDoc7'),
  [SwI.Dump]::Sig($ISldWorks,'LoadFile4'),
  [SwI.Dump]::Sig($ISldWorks,'OpenDoc'),
  [SwI.Dump]::Sig($ISldWorks,'NewDocument'),
  [SwI.Dump]::Sig($ISldWorks,'ExitApp'),
  [SwI.Dump]::Sig($ISldWorks,'GetImportFileData')
)

$IModelDoc2 = [SwI.Bridge]::GetTypeByName($a, 'SolidWorks.Interop.sldworks.IModelDoc2')
$out['IModelDoc2_methods'] = @(
  [SwI.Dump]::Sig($IModelDoc2,'GetMassProperties'),
  [SwI.Dump]::Sig($IModelDoc2,'CreateMassProperty'),
  [SwI.Dump]::Sig($IModelDoc2,'GetBodies2'),
  [SwI.Dump]::Sig($IModelDoc2,'GetComponents'),
  [SwI.Dump]::Sig($IModelDoc2,'GetPartBox'),
  [SwI.Dump]::Sig($IModelDoc2,'SaveAs3'),
  [SwI.Dump]::Sig($IModelDoc2,'SaveAs'),
  [SwI.Dump]::Sig($IModelDoc2,'GetAssembly'),
  [SwI.Dump]::Sig($IModelDoc2,'GetTitle'),
  [SwI.Dump]::Sig($IModelDoc2,'Extension')
)

$IAssemblyDoc = [SwI.Bridge]::GetTypeByName($a, 'SolidWorks.Interop.sldworks.IAssemblyDoc')
$out['IAssemblyDoc_methods'] = @(
  [SwI.Dump]::Sig($IAssemblyDoc,'CheckInterference'),
  [SwI.Dump]::Sig($IAssemblyDoc,'InterferenceDetectionExists'),
  [SwI.Dump]::Sig($IAssemblyDoc,'GetComponents'),
  [SwI.Dump]::Sig($IAssemblyDoc,'GetComponentCount')
)

$out['IComponent2_methods'] = @(
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IComponent2'),'GetBox'),
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IComponent2'),'GetPathName'),
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IComponent2'),'GetMassProperties'),
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IComponent2'),'GetBodies2'),
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IComponent2'),'Name2')
)
$out['IBody2_methods'] = @(
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IBody2'),'GetBodyBox'),
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IBody2'),'GetMassProperties'),
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IBody2'),'GetVolume'),
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IBody2'),'GetSurfaceArea'),
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IBody2'),'Name')
)
$out['IMassProperty_methods'] = @(
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IMassProperty'),'Volume'),
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IMassProperty'),'Mass'),
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IMassProperty'),'CenterOfMass'),
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IMassProperty'),'SurfaceArea'),
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IMassProperty'),'SetDensityAndMassProperties')
)
$out['IInterferenceDetection_methods'] = @(
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IInterferenceDetection'),'NumberOfInterferences'),
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IInterferenceDetection'),'GetInterferences'),
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IInterferenceDetection'),'BodiesToCheck'),
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IInterferenceDetection'),'CoincidentFaces'),
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IInterferenceDetection'),'Update'),
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IInterferenceDetection'),'GetVisibleInterferences')
)
$out['IInterference_methods'] = @(
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IInterference'),'Body1'),
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IInterference'),'Body2'),
  [SwI.Dump]::Sig([SwI.Bridge]::GetTypeByName($a,'SolidWorks.Interop.sldworks.IInterference'),'Volume')
)

Write-Json $out "$PSScriptRoot\sw_sigdump.json"
Write-Output "DONE"
