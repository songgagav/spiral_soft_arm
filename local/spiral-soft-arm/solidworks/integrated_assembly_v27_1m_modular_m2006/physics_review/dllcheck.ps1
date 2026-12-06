$code = @'
using System;
using System.Runtime.InteropServices;
public class NL {
  [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)]
  static extern IntPtr LoadLibraryW(string p);
  [DllImport("kernel32.dll")] static extern uint GetLastError();
  public static string Try(string path){
    IntPtr h = LoadLibraryW(path);
    if(h==IntPtr.Zero){ uint e=GetLastError(); return "FAIL "+e+" (0x"+e.ToString("X8")+")"; }
    return "OK handle="+h;
  }
}
'@
Add-Type -TypeDefinition $code
$files = @(
 'D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\sldstepu.dll',
 'D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\sldimporttabu.dll',
 'D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\sldHoopsExImportu.dll',
 'D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\sldimagedll.dll'
)
foreach($f in $files){ if(Test-Path $f){ "{0,-28} {1}" -f (Split-Path $f -Leaf), [NL]::Try($f) } }
