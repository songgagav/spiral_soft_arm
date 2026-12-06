$code = @'
using System;
using System.Runtime.InteropServices;
using System.Text;
public class NL3 {
  [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)]
  static extern IntPtr LoadLibraryExW(string p, IntPtr h, uint flags);
  [DllImport("kernel32.dll")] static extern uint GetLastError();
  [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)]
  static extern bool SetDllDirectoryW(string p);
  public static string Try(string path){
    IntPtr h = LoadLibraryExW(path, IntPtr.Zero, 0x00001100 /*LOAD_LIBRARY_SEARCH_DEFAULT_DIRS|SYSTEM32*/);
    if(h==IntPtr.Zero){ uint e=GetLastError(); return "FAIL "+e; }
    return "OK";
  }
  public static void SetDir(string d){ SetDllDirectoryW(d); }
}
'@
Add-Type -TypeDefinition $code
$SW='D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS'
[NL3]::SetDir($SW)
"with SetDllDirectory(SW):"
foreach($f in @('sldstepu.dll','sldimporttabu.dll','sldHoopsExImportu.dll')){
  "{0,-26} {1}" -f $f, [NL3]::Try("$SW\$f")
}
