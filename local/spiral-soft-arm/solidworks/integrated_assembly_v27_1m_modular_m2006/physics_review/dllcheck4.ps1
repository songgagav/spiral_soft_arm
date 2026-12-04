$code = @'
using System;
using System.Runtime.InteropServices;
public class NL4 {
  [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)]
  static extern IntPtr LoadLibraryW(string p);
  [DllImport("kernel32.dll")] static extern uint GetLastError();
  [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)]
  static extern bool SetDllDirectoryW(string p);
  public static string Try(string path){
    IntPtr h=LoadLibraryW(path);
    if(h==IntPtr.Zero){ uint e=GetLastError(); return "FAIL "+e; }
    return "OK";
  }
  public static void SetDir(string d){ SetDllDirectoryW(d); }
}
'@
Add-Type -TypeDefinition $code
$SW='D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS'
[NL4]::SetDir($SW)
$deps = @('mfc140u.dll','MSVCP140.dll','VCRUNTIME140.dll','VCRUNTIME140_1.dll','api-ms-win-crt-runtime-l1-1-0.dll',
          'sldmgu.dll','swccu.dll','SLDMFCU.dll','sldutu.dll','SldXlutu.dll','SldXltru.dll',
          'sldappu.dll','sldasmu.dll','slddtlu.dll','sldgcu.dll','SLDMODU.dll','slduiu.dll','sldsessionu.dll','PSKERNEL.dll')
"--- load each dependency of the importer DLLs individually ---"
foreach($d in $deps){
  $full = Join-Path $SW $d
  if(-not (Test-Path $full)){ $full = Join-Path $env:SystemRoot "System32\$d" }
  if(-not (Test-Path $full)){ "{0,-36} FILE-ABSENT" -f $d; continue }
  "{0,-36} {1}" -f $d, [NL4]::Try($full)
}
