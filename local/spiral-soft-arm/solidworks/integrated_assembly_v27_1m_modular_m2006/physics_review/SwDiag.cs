using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
using System.Runtime.InteropServices.ComTypes;

namespace SwI
{
    public class Diag
    {
        [DllImport("oleaut32.dll", CharSet = CharSet.Unicode, PreserveSig = true)]
        static extern int LoadTypeLibEx(string lpFileName, int regKind, out ITypeLib typeLib);

        public static string Run(string tlbPath, string regPath)
        {
            StringBuilder sb = new StringBuilder();

            sb.Append("=== registry path ===\n");
            sb.Append("  reg=").Append(regPath).Append("  exists=").Append(System.IO.File.Exists(regPath)).Append('\n');
            try
            {
                string dir = System.IO.Path.GetDirectoryName(regPath);
                string fn = System.IO.Path.GetFileName(regPath);
                foreach (string f in System.IO.Directory.GetFiles(dir, fn))
                    sb.Append("    found: ").Append(f).Append("  size=").Append(new System.IO.FileInfo(f).Length).Append('\n');
            }
            catch (Exception e) { sb.Append("  dir EX: ").Append(e.Message).Append('\n'); }

            sb.Append("=== LoadTypeLibEx ===\n");
            ITypeLib tl = null;
            int hr = LoadTypeLibEx(tlbPath, 0, out tl);
            sb.Append("  hr=0x").Append(hr.ToString("X8")).Append('\n');
            if (hr == 0 && tl != null)
            {
                string nm; int n1, n2, n3;
                tl.GetDocumentation(-1, out nm, out n1, out n2, out n3);
                sb.Append("  lib name=").Append(nm).Append('\n');
                int count = tl.GetTypeInfoCount();
                sb.Append("  typeinfo count=").Append(count).Append('\n');
                for (int i = 0; i < count; i++)
                {
                    ITypeInfo ti;
                    tl.GetTypeInfo(i, out ti);
                    IntPtr pAttr = ti.GetTypeAttr();
                    System.Runtime.InteropServices.ComTypes.TYPEATTR attr =
                        (System.Runtime.InteropServices.ComTypes.TYPEATTR)Marshal.PtrToStructure(pAttr, typeof(System.Runtime.InteropServices.ComTypes.TYPEATTR));
                    string tname; int a1, a2, a3;
                    ti.GetDocumentation(-1, out tname, out a1, out a2, out a3);
                    sb.Append("  [").Append(i).Append("] ").Append(tname)
                      .Append("  guid=").Append(attr.guid)
                      .Append("  ver=").Append(attr.wMajorVerNum).Append('.').Append(attr.wMinorVerNum)
                      .Append("  funcs=").Append(attr.cFuncs).Append('\n');
                }
            }

            sb.Append("=== does the 1.0 typelib contain OpenDoc6? ===\n");
            // enumerate members of the ISldWorks-ish coclass' default interface
            if (hr == 0 && tl != null)
            {
                for (int i = 0; i < tl.GetTypeInfoCount(); i++)
                {
                    ITypeInfo ti;
                    tl.GetTypeInfo(i, out ti);
                    string tname; int a1, a2, a3;
                    ti.GetDocumentation(-1, out tname, out a1, out a2, out a3);
                    if (tname.IndexOf("SldWorks", StringComparison.OrdinalIgnoreCase) < 0) continue;
                    IntPtr pAttr = ti.GetTypeAttr();
                    System.Runtime.InteropServices.ComTypes.TYPEATTR attr =
                        (System.Runtime.InteropServices.ComTypes.TYPEATTR)Marshal.PtrToStructure(pAttr, typeof(System.Runtime.InteropServices.ComTypes.TYPEATTR));
                    for (int f = 0; f < attr.cFuncs; f++)
                    {
                        IntPtr pfd = ti.GetFuncDesc(f);
                        System.Runtime.InteropServices.ComTypes.FUNCDESC fd =
                            (System.Runtime.InteropServices.ComTypes.FUNCDESC)Marshal.PtrToStructure(pfd, typeof(System.Runtime.InteropServices.ComTypes.FUNCDESC));
                        string[] nm = new string[1];
                        int got;
                        ti.GetNames(fd.memid, nm, 1, out got);
                        if (nm[0] == null) nm[0] = "";
                        if (nm[0].StartsWith("OpenDoc") || nm[0].StartsWith("Revision") || nm[0].StartsWith("LoadFile"))
                            sb.Append("    ").Append(tname).Append('.').Append(nm[0])
                              .Append("  memid=0x").Append(fd.memid.ToString("X"))
                              .Append("  nParams=").Append(fd.cParams).Append('\n');
                        ti.ReleaseFuncDesc(pfd);
                    }
                }
            }
            return sb.ToString();
        }
    }
}
