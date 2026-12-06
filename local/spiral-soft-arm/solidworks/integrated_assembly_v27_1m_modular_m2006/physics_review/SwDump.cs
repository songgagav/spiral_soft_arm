using System;
using System.Collections.Generic;
using System.Reflection;
using System.Text;

namespace SwI
{
    public static class Dump
    {
        public static string Sig(Type t, string name)
        {
            MethodInfo mi = t.GetMethod(name);
            if (mi == null) return name + ": NOT FOUND";
            StringBuilder sb = new StringBuilder();
            sb.Append(t.Name).Append('.').Append(name).Append('(');
            ParameterInfo[] ps = mi.GetParameters();
            for (int i = 0; i < ps.Length; i++)
            {
                if (i > 0) sb.Append(", ");
                string pt = ps[i].ParameterType.FullName;
                string byref = ps[i].ParameterType.IsByRef ? "ref " : "";
                string inner = ps[i].ParameterType.IsByRef ? ps[i].ParameterType.GetElementType().FullName : pt;
                sb.Append(byref).Append(inner).Append(' ').Append(ps[i].Name);
                if (ps[i].IsOut) sb.Append(" [out]");
            }
            sb.Append(") -> ").Append(mi.ReturnType.FullName);
            return sb.ToString();
        }

        public static List<string> CoClassLike(Assembly a)
        {
            List<string> res = new List<string>();
            foreach (Type t in a.GetTypes())
            {
                if (!t.IsInterface && !t.IsAbstract)
                {
                    bool coclass = false;
                    object[] attrs = t.GetCustomAttributes(false);
                    foreach (object at in attrs)
                    {
                        if (at.GetType().Name == "CoClassAttribute") coclass = true;
                    }
                    if (coclass) res.Add(t.FullName + "  [CoClass]");
                }
            }
            return res;
        }

        public static List<string> AllTypes(Assembly a)
        {
            List<string> res = new List<string>();
            foreach (Type t in a.GetTypes())
            {
                if (!t.IsPublic) continue;
                string kind = t.IsInterface ? "interface" : (t.IsEnum ? "enum" : (t.IsValueType ? "struct" : "class"));
                res.Add(kind + "  " + t.FullName);
            }
            return res;
        }

        public static List<string> Sigs(Assembly a, string typeName, string[] names)
        {
            List<string> res = new List<string>();
            Type t = a.GetType(typeName, false);
            if (t == null) { res.Add("TYPE NOT FOUND " + typeName); return res; }
            foreach (string n in names) res.Add(Sig(t, n));
            return res;
        }
    }
}
