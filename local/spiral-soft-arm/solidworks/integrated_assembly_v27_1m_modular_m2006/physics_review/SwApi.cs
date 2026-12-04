using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

namespace SwI
{
    public static class Api
    {
        public static ISldWorks App()
        {
            Type t = Type.GetTypeFromProgID("SldWorks.Application");
            object o = Activator.CreateInstance(t);
            ISldWorks sw = (ISldWorks)o;
            sw.Visible = true;
            return sw;
        }

        public static IModelDoc2 Open(ISldWorks sw, string path, int docType, out int errs, out int warns)
        {
            errs = 0; warns = 0;
            return sw.OpenDoc6(path, docType, (int)swOpenDocOptions_e.swOpenDocOptions_Silent, "", ref errs, ref warns);
        }

        // ---- member discovery (reflection over interop assembly) ----
        public static List<string> SearchAllTypes(Assembly a, string keyword)
        {
            List<string> res = new List<string>();
            foreach (Type t in a.GetTypes())
            {
                if (!t.IsPublic) continue;
                foreach (MemberInfo mi in t.GetMembers(BindingFlags.Public | BindingFlags.Instance | BindingFlags.DeclaredOnly))
                {
                    if (mi.Name.IndexOf(keyword, StringComparison.OrdinalIgnoreCase) >= 0)
                    {
                        string extra = "";
                        MethodInfo m2 = mi as MethodInfo;
                        if (m2 != null) extra = "(" + m2.GetParameters().Length + "p)";
                        if (mi is PropertyInfo) extra = " [prop]";
                        res.Add(t.Name + "." + mi.Name + extra);
                    }
                }
            }
            return res;
        }

        public static string Sig(Assembly a, string typeName, string name)
        {
            Type t = a.GetType(typeName, false);
            if (t == null) return "TYPE NOT FOUND " + typeName;
            MethodInfo mi = t.GetMethod(name);
            if (mi == null) return typeName + "." + name + ": NOT FOUND";
            System.Text.StringBuilder sb = new System.Text.StringBuilder();
            sb.Append(typeName).Append('.').Append(name).Append('(');
            ParameterInfo[] ps = mi.GetParameters();
            for (int i = 0; i < ps.Length; i++)
            {
                if (i > 0) sb.Append(", ");
                string inner = ps[i].ParameterType.IsByRef ? ps[i].ParameterType.GetElementType().FullName : ps[i].ParameterType.FullName;
                sb.Append(ps[i].ParameterType.IsByRef ? "ref " : "").Append(inner).Append(' ').Append(ps[i].Name);
                if (ps[i].IsOut) sb.Append("[out]");
            }
            sb.Append(") -> ").Append(mi.ReturnType.FullName);
            return sb.ToString();
        }

        public static List<string> SigMany(Assembly a, string typeName, string[] names)
        {
            List<string> res = new List<string>();
            foreach (string n in names) res.Add(Sig(a, typeName, n));
            return res;
        }

        public static List<string> TypeNames(Assembly a)
        {
            List<string> res = new List<string>();
            foreach (Type t in a.GetTypes())
            {
                if (!t.IsPublic) continue;
                res.Add(t.Name);
            }
            return res;
        }

        // ---- generic helpers ----
        public static double[] Dbl(object o)
        {
            if (o == null) return null;
            try
            {
                Array a = o as Array;
                if (a == null) return null;
                double[] d = new double[a.Length];
                for (int i = 0; i < a.Length; i++) d[i] = Convert.ToDouble(a.GetValue(i));
                return d;
            }
            catch { return null; }
        }

        public static List<object> Lst(object o)
        {
            List<object> res = new List<object>();
            if (o == null) return res;
            try
            {
                Array a = o as Array;
                if (a != null) { for (int i = 0; i < a.Length; i++) res.Add(a.GetValue(i)); return res; }
            }
            catch { }
            res.Add(o);
            return res;
        }

        public static string S(object o)
        {
            if (o == null) return "";
            try
            {
                if (o is string) return (string)o;
                if (o is double) return ((double)o).ToString("R", System.Globalization.CultureInfo.InvariantCulture);
                if (o is int) return ((int)o).ToString(System.Globalization.CultureInfo.InvariantCulture);
                return Convert.ToString(o, System.Globalization.CultureInfo.InvariantCulture);
            }
            catch { return "<err>"; }
        }

        public static double Num(object o)
        {
            if (o == null) return 0.0;
            try { return Convert.ToDouble(o); } catch { return 0.0; }
        }

        // Cast a ModelDoc2 to another interop interface via vtable dispatch
        public static object Cast(object o, string ifaceName)
        {
            Type t = o.GetType();
            Assembly a = t.Assembly;
            Type it = a.GetType(ifaceName, true);
            IntPtr unk = Marshal.GetIUnknownForObject(o);
            try { return Marshal.GetTypedObjectForIUnknown(unk, it); }
            finally { Marshal.Release(unk); }
        }
    }
}
