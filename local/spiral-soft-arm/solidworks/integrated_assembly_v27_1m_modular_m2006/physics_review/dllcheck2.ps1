$code = @'
using System;
using System.Runtime.InteropServices;
public class NL2 {
  [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)]
  static extern IntPtr LoadLibraryW(string p);
  [DllImport("kernel32.dll")] static extern uint GetLastError();
  public static string Try(string path){
    IntPtr h = LoadLibraryW(path);
    if(h==IntPtr.Zero){ uint e=GetLastError(); return "FAIL "+e+" (0x"+e.ToString("X8")+")"; }
    return "OK";
  }
}
'@
Add-Type -TypeDefinition $code
foreach($f in @('sldstepu.dll','sldimporttabu.dll','sldHoopsExImportu.dll')){
  $p = Join-Path "$PSScriptRoot\dll_probe" $f
  "{0,-26} {1}" -f $f, [NL2]::Try($p)
}
