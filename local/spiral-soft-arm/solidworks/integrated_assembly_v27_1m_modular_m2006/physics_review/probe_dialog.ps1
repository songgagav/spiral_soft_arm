$ErrorActionPreference = 'Continue'
$RD = "D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist"
$out = @{}
[void][System.Reflection.Assembly]::LoadFrom("$RD\SolidWorks.Interop.sldworks.dll")

Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
public class Win {
    [DllImport("user32.dll")] static extern bool EnumWindows(EnumWindowsProc cb, IntPtr p);
    [DllImport("user32.dll")] static extern int GetWindowTextLength(IntPtr h);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    delegate bool EnumWindowsProc(IntPtr h, IntPtr p);
    public static List<string> List() {
        var res = new List<string>();
        EnumWindows(delegate(IntPtr h, IntPtr p) {
            uint pid; GetWindowThreadProcessId(h, out pid);
            int len = GetWindowTextLength(h);
            if (len > 0) {
                var sb = new StringBuilder(len + 2);
                GetWindowText(h, sb, sb.Capacity);
                res.Add(pid + "|" + IsWindowVisible(h) + "|" + h.ToString() + "|" + sb.ToString());
            }
            return true;
        }, IntPtr.Zero);
        return res;
    }
}
'@ -ReferencedAssemblies 'System.Core.dll'

# launch SW
$sw = $null
try {
    $sw = [SwI.Tool3]::NewSw()
    $out['created'] = $true
} catch { $out['created'] = $false; $out['err'] = $_.Exception.Message }

try { $sw.Visible = $true } catch { $out['vis_err'] = $_.Exception.Message }
Start-Sleep -Seconds 25
$out['windows'] = @([Win]::List() | Where-Object { $_ -match 'SLDWORKS|SolidWorks|Error|License|Activation|Sign|警告|错误|许可' })
$out['all_top'] = @([Win]::List() | Where-Object { $_.Split('|')[2] -ne '0' } | Select-Object -First 60)
try { $out['doccount'] = $sw.GetDocumentCount() } catch { $out['doccount_err'] = $_.Exception.Message }
try { $out['newdoc'] = ($null -ne $sw.NewDocument("", 0, 0, 0)) } catch { $out['newdoc_err'] = $_.Exception.Message }

$out | ConvertTo-Json -Depth 5 | Set-Content -Path "$PSScriptRoot\sw_windows.json" -Encoding UTF8
Write-Output "DONE"
Get-Process SLDWORKS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
