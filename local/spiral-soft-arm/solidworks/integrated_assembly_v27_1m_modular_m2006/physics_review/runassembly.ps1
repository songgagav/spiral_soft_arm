$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.swconst.dll")
Add-Type -Path "$PSScriptRoot\SwAssembly.cs" -ReferencedAssemblies 'System.Core.dll','System.dll',"$RD\SolidWorks.Interop.sldworks.dll","$RD\SolidWorks.Interop.swconst.dll"
# *** AND **THE **TWO **ARGUMENTS **ARE **PASSED **AS **TWO**, *** **AND
# *** **NOT **AS **AN **ARRAY**, *** **BECAUSE **`@(...)` **MAKES **ONE
# *** **ARRAY **ARGUMENT **AND **THE **METHOD **TAKES **TWO** *** *** *** *** ***.
[SwA.SwAssembly]::Run($args[0], $args[1])
