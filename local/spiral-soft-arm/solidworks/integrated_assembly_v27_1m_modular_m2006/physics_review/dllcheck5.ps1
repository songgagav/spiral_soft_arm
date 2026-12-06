$code = @'
using System;
using System.Runtime.InteropServices;
public class NL5 {
  [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)]
  static extern IntPtr LoadLibraryExW(string p, IntPtr h, uint flags);
  [DllImport("kernel32.dll")] static extern uint GetLastError();
  [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)]
  static extern bool AddDllDirectory(string p);
  [DllImport("kernel32.dll")] static extern bool SetDefaultDllDirectories(uint f);
  public static string Try(string path){
    IntPtr h=LoadLibraryExW(path, IntPtr.Zero, 0x00001100);
    if(h==IntPtr.Zero){ uint e=GetLastError(); return "FAIL "+e; }
    return "OK";
  }
  public static void Setup(string[] dirs){
    SetDefaultDllDirectories(0x00001000|0x00002000|0x00004000|0x00008000); // SEARCH_* dirs
    foreach(var d in dirs) AddDllDirectory(d);
  }
}
'@
Add-Type -TypeDefinition $code
$SW='D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS'
$CRT = Join-Path $PSScriptRoot 'dll_probe'
[NL5]::Setup(@($SW, $CRT))
"with SW + CRT-on-disk dirs registered:"
foreach($f in @('sldstepu.dll','sldimporttabu.dll','sldHoopsExImportu.dll')){
  "{0,-26} {1}" -f $f, [NL5]::Try("$SW\$f")
}
