using System;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
using System.Text;
using ComTypes = System.Runtime.InteropServices.ComTypes;

namespace SwI
{
    public class TiDump
    {
        public static string Attrs(Assembly a, string typeName)
        {
            StringBuilder sb = new StringBuilder();
            Type t = a.GetType(typeName, false);
            if (t == null) return "TYPE NOT FOUND " + typeName;
            sb.Append(typeName).Append(" attrs: ");
            foreach (object at in t.GetCustomAttributes(false))
            {
                string n = at.GetType().Name;
                if (n == "InterfaceTypeAttribute")
                {
                    InterfaceTypeAttribute ita = (InterfaceTypeAttribute)at;
                    sb.Append("InterfaceType=").Append(ita.Value).Append(' ');
                }
                else sb.Append(n).Append(' ');
            }
            sb.Append('\n');
            return sb.ToString();
        }

        public static string FuncdescFields()
        {
            StringBuilder sb = new StringBuilder();
            foreach (FieldInfo f in typeof(ComTypes.FUNCDESC).GetFields())
                sb.Append(f.Name).Append(':').Append(f.FieldType.Name).Append(' ');
            sb.Append('\n');
            return sb.ToString();
        }

        public static string Dump(object comObj, int typeInfoIndex, string filter)
        {
            StringBuilder sb = new StringBuilder();
            try
            {
                IDi disp = (IDi)comObj;
                uint cnt;
                disp.GetTypeInfoCount(out cnt);
                sb.Append("typeinfocount=").Append(cnt).Append('\n');
                if (cnt == 0) { sb.Append("NO TYPEINFO -> name-only dispatch\n"); return sb.ToString(); }

                object tiObj;
                disp.GetTypeInfo((uint)typeInfoIndex, 0, out tiObj);
                ITypeInfo ti = (ITypeInfo)tiObj;

                IntPtr pAttr;
                ti.GetTypeAttr(out pAttr);
                ComTypes.TYPEATTR attr = (ComTypes.TYPEATTR)Marshal.PtrToStructure(pAttr, typeof(ComTypes.TYPEATTR));
                sb.Append("TYPEATTR guid=").Append(attr.guid)
                  .Append(" ver=").Append(attr.wMajorVerNum).Append('.').Append(attr.wMinorVerNum)
                  .Append(" cFuncs=").Append(attr.cFuncs)
                  .Append(" cVars=").Append(attr.cVars)
                  .Append(" cImplTypes=").Append(attr.cImplTypes)
                  .Append(" typekind=").Append(attr.typekind).Append('\n');

                for (int i = 0; i < attr.cFuncs; i++)
                {
                    IntPtr pfd;
                    ti.GetFuncDesc(i, out pfd);
                    ComTypes.FUNCDESC fd = (ComTypes.FUNCDESC)Marshal.PtrToStructure(pfd, typeof(ComTypes.FUNCDESC));
                    string[] names = new string[1];
                    int got;
                    ti.GetNames(fd.memid, names, 1, out got);
                    string nm = names[0] ?? "";
                    if (nm.Length == 0)
                    {
                        string[] n2 = new string[3]; int g2;
                        ti.GetNames(fd.memid, n2, 3, out g2);
                        nm = string.Join("|", n2);
                    }
                    bool want = (filter == null || filter.Length == 0) || nm.IndexOf(filter, StringComparison.OrdinalIgnoreCase) >= 0;
                    if (want)
                    {
                        sb.Append("  [").Append(i).Append("] '").Append(nm).Append("' memid=0x").Append(fd.memid.ToString("X"))
                          .Append(" cParams=").Append(fd.cParams)
                          .Append(" cParamsOpt=").Append(fd.cParamsOpt)
                          .Append(" invkind=0x").Append(fd.invkind.ToString("X"))
                          .Append(" callconv=").Append(fd.callconv)
                          .Append('\n');
                    }
                    ti.ReleaseFuncDesc(pfd);
                }
            }
            catch (Exception e) { sb.Append("EX: ").Append(e.GetType().Name).Append(": ").Append(e.Message).Append('\n'); }
            return sb.ToString();
        }

        [ComImport, Guid("00020400-0000-0000-C000-000000000046"),
         InterfaceType(ComInterfaceType.InterfaceIsIDispatch)]
        public interface IDi
        {
            [DispId(-4)] void GetTypeInfoCount(out uint pcTypeInfo);
            [DispId(-3)] void GetTypeInfo(uint iTInfo, uint lcid, [MarshalAs(UnmanagedType.Interface)] out object ppTInfo);
            [DispId(-2)] void GetIDsOfNames([MarshalAs(UnmanagedType.LPArray, ArraySubType = UnmanagedType.LPStr, SizeParamIndex = 0)] string[] rgszNames, [Out] int[] rgDispId, uint cNames, uint lcid);
        }
    }
}
