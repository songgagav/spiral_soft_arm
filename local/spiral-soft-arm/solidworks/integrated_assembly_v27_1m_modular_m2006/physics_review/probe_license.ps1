$ErrorActionPreference = 'Continue'
$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$out = @{}
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.swconst.dll")

Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Text;
public class Lic {
    public static string Probe(object swObj) {
        StringBuilder sb = new StringBuilder();
        try {
            int t = (int)swObj.GetType().InvokeMember("GetCurrentLicenseType",
                System.Reflection.BindingFlags.InvokeMethod, null, swObj, null);
            sb.Append("GetCurrentLicenseType=").Append(t).Append('\n');
            foreach (string en in new string[]{"swLicenseType_e","swSolidworksEditionOptions_e"}) {
                Type et = Type.GetType("SolidWorks.Interop.swconst." + en + ", SolidWorks.Interop.swconst");
                if (et == null) { sb.Append(en).Append(": enum not loadable\n"); continue; }
                sb.Append("--- ").Append(en).Append(" ---\n");
                foreach (object v in Enum.GetValues(et)) {
                    try {
                        long lv = Convert.ToInt64(v);
                        sb.Append("  ").Append(v).Append(" = ").Append(lv);
                        if (lv == t) sb.Append("   <== CURRENT");
                        sb.Append('\n');
                    } catch { }
                }
            }
        } catch (Exception e) { sb.Append("EX: ").Append(e.GetType().Name).Append(": ").Append(e.Message).Append('\n'); }
        return sb.ToString();
    }
}
'@ -ReferencedAssemblies 'System.Core.dll'

$sw = New-Object -ComObject SldWorks.Application
try {
    $out['license'] = [Lic]::Probe($sw)
    try {
        $out['build'] = [System.__ComObject].InvokeMember('RevisionNumber','GetProperty',$null,$sw,$null)
    } catch { $out['build_err'] = $_.Exception.Message }
} finally {
    try { [System.__ComObject].InvokeMember('ExitApp','InvokeMethod',$null,$sw,@()) | Out-Null } catch {}
    Start-Sleep -Seconds 2
    Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
}
[System.IO.File]::WriteAllText("$PSScriptRoot\sw_license.txt", ($out | ConvertTo-Json -Depth 5), (New-Object System.Text.UTF8Encoding($false)))
Write-Output "DONE"
