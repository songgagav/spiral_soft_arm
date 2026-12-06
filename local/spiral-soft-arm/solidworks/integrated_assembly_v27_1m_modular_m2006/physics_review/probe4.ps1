$ErrorActionPreference = 'Continue'
. "$PSScriptRoot\swlate.ps1"
$out = @{}

# C# helper using dynamic (no typelib involvement)
$cs = @'
using System;
using System.Runtime.InteropServices;
public class SwDyn {
    public static string OpenDoc6(object swObj, string path, int type, out int errs, out int warns) {
        dynamic sw = (dynamic)swObj;
        errs = 0; warns = 0;
        try {
            dynamic m = sw.OpenDoc6(path, type, (int)1, "", ref errs, ref warns);
            return (m == null) ? "NULL" : "OK";
        } catch (Exception ex) { return "EX: " + ex.GetType().Name + ": " + ex.Message; }
    }
    public static string LoadFile4(object swObj, string path, out int errs, out int warns) {
        dynamic sw = (dynamic)swObj;
        errs = 0; warns = 0;
        try {
            dynamic m = sw.LoadFile4(path, "", errs, ref warns, "");
            return (m == null) ? "NULL" : "OK";
        } catch (Exception ex) { return "EX: " + ex.GetType().Name + ": " + ex.Message; }
    }
    public static string Prop(object o, string name) {
        try { dynamic x = (dynamic)o; return Convert.ToString(x.GetType().InvokeMember(name, System.Reflection.BindingFlags.GetProperty, null, o, null)); }
        catch (Exception ex) { return "EX: " + ex.Message; }
    }
}
'@
try {
    Add-Type -TypeDefinition $cs -Language CSharp
    $out['compiled'] = $true
} catch {
    $out['compiled'] = $false
    $out['compile_err'] = $_.Exception.Message
}

$sw = New-SW
$path = Join-Path $PSScriptRoot 'ascii_2.step'

if ($out['compiled']) {
    $e = 0; $w = 0
    $r = [SwDyn]::OpenDoc6($sw, $path, 1, [ref]$e, [ref]$w)
    $out['dyn_opendoc6'] = "$r errs=$e warns=$w"

    $e2 = 0; $w2 = 0
    $r2 = [SwDyn]::LoadFile4($sw, $path, [ref]$e2, [ref]$w2)
    $out['dyn_loadfile4'] = "$r2 errs=$e2 warns=$w2"
}

# Interop cast attempt
try {
    $asm = [System.Reflection.Assembly]::LoadFrom("D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist\SolidWorks.Interop.sldworks.dll")
    $out['interop_loaded'] = $true
    $t = $asm.GetType('SolidWorks.Interop.sldworks.ISldWorks')
    $out['isldworks_type'] = ($null -ne $t)
    if ($null -ne $t) {
        $cast = [System.Runtime.InteropServices.Marshal]::GetTypedObjectForIUnknown($sw, $t)
        $out['cast_ok'] = ($null -ne $cast)
        if ($null -ne $cast) {
            try {
                $m = $cast.OpenDoc6($path, 1, 1, "", [ref]$e, [ref]$w)
                $out['interop_opendoc6'] = if($null -eq $m){"NULL"}else{"OK"}
                $out['interop_errs'] = $e; $out['interop_warns'] = $w
            } catch { $out['interop_opendoc6_err'] = $_.Exception.Message }
        }
    }
} catch {
    $out['interop_loaded'] = $false
    $out['interop_err'] = $_.Exception.Message
}

Write-Json $out "$PSScriptRoot\sw_probe4.json"
Write-Output "DONE"
try { Invoke-SW $sw 'ExitApp' @() | Out-Null } catch {}
Start-Sleep -Seconds 3
Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
