using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
using System.Text;

namespace SwI
{
    // Raw IDispatch with IntPtr-based Invoke so we control VARIANT marshalling exactly.
    [ComImport, Guid("00020400-0000-0000-C000-000000000046"),
     InterfaceType(ComInterfaceType.InterfaceIsIDispatch)]
    public interface IDispatchRaw
    {
        [DispId(-4)] void GetTypeInfoCount(out uint pcTypeInfo);
        [DispId(-3)] void GetTypeInfo(uint iTInfo, uint lcid, [MarshalAs(UnmanagedType.Interface)] out object ppTInfo);
        [DispId(-2)] void GetIDsOfNames([MarshalAs(UnmanagedType.LPArray, ArraySubType = UnmanagedType.LPStr, SizeParamIndex = 0)] string[] rgszNames, [Out] int[] rgDispId, uint cNames, uint lcid);
        [DispId(-1)] void Invoke(uint dispIdMember, ref Guid riid, uint lcid, ushort wFlags, IntPtr pDispParams, IntPtr pVarResult);
    }

    [StructLayout(LayoutKind.Explicit)]
    public struct VARIANT
    {
        [FieldOffset(0)] public ushort vt;
        [FieldOffset(2)] public ushort wReserved1;
        [FieldOffset(4)] public ushort wReserved2;
        [FieldOffset(6)] public ushort wReserved3;
        [FieldOffset(8)] public IntPtr ptr;      // union slot (BSTR / I4 / BYREF ptr / IDispatch*)
        [FieldOffset(8)] public int intVal;
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct DISPPARAMS
    {
        public IntPtr rgvarg;
        public IntPtr rgdispidNamedArgs;
        public int cArgs;
        public int cNamedArgs;
    }

    public static class Raw
    {
        public const int VT_I4 = 3;
        public const int VT_BSTR = 8;
        public const int VT_DISPATCH = 9;
        public const int VT_ERROR = 10;
        public const int VT_UNKNOWN = 13;
        public const int VT_BYREF = 0x4000;
        public const int VT_ARRAY = 0x2000;

        public static IDispatchRaw AsDispatch(object comObj)
        {
            return (IDispatchRaw)comObj;
        }

        // ---------- typeinfo enumeration ----------
        public static string DumpTypeInfo(object comObj, int typeInfoIndex, string filter)
        {
            StringBuilder sb = new StringBuilder();
            try
            {
                IDispatchRaw d = AsDispatch(comObj);
                uint cnt;
                d.GetTypeInfoCount(out cnt);
                sb.Append("typeinfocount=").Append(cnt).Append('\n');
                if (cnt == 0) return sb.ToString();
                object tiObj;
                d.GetTypeInfo((uint)typeInfoIndex, 0, out tiObj);
                ITypeInfo ti = (ITypeInfo)tiObj;
                IntPtr pAttr = ti.GetTypeAttr();
                TYPEATTR attr = (TYPEATTR)Marshal.PtrToStructure(pAttr, typeof(TYPEATTR));
                sb.Append("guid=").Append(attr.guid).Append(" ver=").Append(attr.wMajorVerNum).Append('.').Append(attr.wMinorVerNum)
                  .Append(" funcs=").Append(attr.cFuncs).Append(" vars=").Append(attr.cVars).Append('\n');
                for (int i = 0; i < attr.cFuncs; i++)
                {
                    IntPtr pfd = ti.GetFuncDesc(i);
                    FUNCDESC fd = (FUNCDESC)Marshal.PtrToStructure(pfd, typeof(FUNCDESC));
                    string[] names = new string[1];
                    int got = 0;
                    ti.GetNames(fd.memid, names, 1, out got);
                    string nm = names[0] ?? "";
                    if (nm.Length == 0)
                    {
                        string[] n2 = new string[3]; int g2 = 0;
                        ti.GetNames(fd.memid, n2, 3, out g2);
                        nm = string.Join("|", n2);
                    }
                    if (filter != null && nm.IndexOf(filter, StringComparison.OrdinalIgnoreCase) < 0) { ti.ReleaseFuncDesc(pfd); continue; }
                    sb.Append("  [").Append(i).Append("] '").Append(nm).Append("' memid=0x").Append(fd.memid.ToString("X"))
                      .Append(" nParams=").Append(fd.cParams).Append(" retVt=0x").Append(fd.invkind.ToString("X")).Append('\n');
                    if (fd.lpParams != IntPtr.Zero)
                    {
                        int stride = Marshal.SizeOf(typeof(PARAMDESC));
                        for (int p = 0; p < fd.cParams; p++)
                        {
                            IntPtr pp = Marshal.ReadIntPtr(fd.lpParams, p * stride);
                            PARAMDESC pd = (PARAMDESC)Marshal.PtrToStructure(pp, typeof(PARAMDESC));
                            sb.Append("        p").Append(p).Append(" vt=0x").Append(((ushort)pd.vt).ToString("X"))
                              .Append(" byref=").Append((pd.vt & PARAMFLAG) != 0 ? (ushort)pd.vt : (ushort)0)
                              .Append(" name='").Append(pd.lpstrName == null ? "" : Marshal.PtrToStringAnsi(pd.lpstrName)).Append("'").Append('\n');
                        }
                    }
                    ti.ReleaseFuncDesc(pfd);
                }
            }
            catch (Exception e) { sb.Append("EX: ").Append(e.GetType().Name).Append(": ").Append(e.Message).Append('\n'); }
            return sb.ToString();
        }

        // ---------- raw invoke ----------
        public class InvokeResult
        {
            public int Hr;
            public ushort RetVt;
            public int RetInt;
            public string RetBstr;
            public object RetDispatch;
            public string Error;
        }

        // args: null | int | string | bool | double | IntPtr(byref) handled by ByRefInt wrapper
        public class ByRefInt
        {
            public int Value;
            public ByRefInt(int v) { Value = v; }
        }

        public static InvokeResult Invoke(object comObj, int dispId, object[] args)
        {
            InvokeResult res = new InvokeResult();
            IntPtr pV = IntPtr.Zero, pVariant = IntPtr.Zero, pArr = IntPtr.Zero;
            List<IntPtr> frees = new List<IntPtr>();
            try
            {
                int n = args.Length;
                int vsize = Marshal.SizeOf(typeof(VARIANT));
                pArr = Marshal.AllocHGlobal(IntPtr.Size * n);
                for (int i = 0; i < n; i++)
                {
                    object a = args[i];
                    IntPtr pv = Marshal.AllocHGlobal(vsize);
                    ZeroMem(pv, vsize);
                    VARIANT v = new VARIANT();
                    if (a is int)
                    {
                        v.vt = VT_I4; v.intVal = (int)a;
                    }
                    else if (a is string)
                    {
                        IntPtr b = Marshal.StringToBSTR((string)a);
                        frees.Add(b);
                        v.vt = VT_BSTR; v.ptr = b;
                    }
                    else if (a is bool)
                    {
                        v.vt = VT_I4; v.intVal = ((bool)a) ? -1 : 0;
                    }
                    else if (a is double)
                    {
                        v.vt = VT_R8; v.ptr = Marshal.AllocHGlobal(8);
                        Marshal.WriteDouble(v.ptr, (double)a);
                        frees.Add(v.ptr);
                    }
                    else if (a is ByRefInt)
                    {
                        IntPtr ip = Marshal.AllocHGlobal(4);
                        Marshal.WriteInt32(ip, ((ByRefInt)a).Value);
                        frees.Add(ip);
                        v.vt = (ushort)(VT_BYREF | VT_I4); v.ptr = ip;
                    }
                    else if (a == null)
                    {
                        v.vt = VT_ERROR; v.intVal = 0;
                    }
                    Marshal.StructureToPtr(v, pv, false);
                    Marshal.WriteIntPtr(pArr, i * IntPtr.Size, pv);
                    frees.Add(pv);
                }
                DISPPARAMS dp = new DISPPARAMS();
                dp.rgvarg = pArr; dp.rgdispidNamedArgs = IntPtr.Zero; dp.cArgs = n; dp.cNamedArgs = 0;

                pV = Marshal.AllocHGlobal(vsize);
                ZeroMem(pV, vsize);
                VARIANT rv = new VARIANT();
                rv.vt = VT_ERROR; rv.intVal = 0;
                Marshal.StructureToPtr(rv, pV, false);

                Guid iid = new Guid("00020400-0000-0000-C000-000000000046");
                IDispatchRaw d = AsDispatch(comObj);
                d.Invoke((uint)dispId, ref iid, 0, 1 /*DISPATCH_PROPERTYGET|METHOD*/, Marshal.AllocHGlobal(Marshal.SizeOf(typeof(DISPPARAMS))), IntPtr.Zero);
                res.Hr = 0;
            }
            catch (Exception e)
            {
                res.Error = e.GetType().Name + ": " + e.Message;
            }
            finally
            {
                foreach (IntPtr f in frees) { if (f != IntPtr.Zero) Marshal.FreeHGlobal(f); }
                if (pArr != IntPtr.Zero) Marshal.FreeHGlobal(pArr);
                if (pV != IntPtr.Zero) Marshal.FreeHGlobal(pV);
            }
            return res;
        }

        static void ZeroMem(IntPtr p, int len)
        {
            for (int i = 0; i < len; i++) Marshal.WriteByte(p, i, 0);
        }
    }
}
