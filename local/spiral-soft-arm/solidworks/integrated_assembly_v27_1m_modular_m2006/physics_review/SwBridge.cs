using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;

namespace SwI
{
    public static class Bridge
    {
        public static Assembly _sld = null;
        public static Assembly _const = null;

        public static void Init(string sldDll, string constDll)
        {
            _sld = Assembly.LoadFrom(sldDll);
            _const = Assembly.LoadFrom(constDll);
        }

        public static object GetTypeByName(Assembly a, string n) { return a.GetType(n, true); }

        // Cast a raw __ComObject to a typed interop interface (vtable dispatch, bypasses IDispatch typeinfo)
        public static object CastTo(object comObj, Type ifaceType)
        {
            IntPtr unk = Marshal.GetIUnknownForObject(comObj);
            try
            {
                object typed = Marshal.GetTypedObjectForIUnknown(unk, ifaceType);
                return typed;
            }
            finally { Marshal.Release(unk); }
        }

        public static object Call(object o, string name, params object[] args)
        {
            try
            {
                Type t = o.GetType();
                // prefer the interface's own method (vtable dispatch)
                MethodInfo mi = null;
                foreach (Type it in t.GetInterfaces())
                {
                    mi = it.GetMethod(name);
                    if (mi != null) break;
                }
                if (mi == null) mi = t.GetMethod(name);
                if (mi == null) throw new MissingMethodException(name + " not found on " + t.FullName);
                return mi.Invoke(o, args);
            }
            catch (TargetInvocationException tie)
            {
                throw new Exception("Call " + name + " failed: " + (tie.InnerException == null ? tie.Message : tie.InnerException.GetType().Name + ": " + tie.InnerException.Message), tie);
            }
        }

        public static object CallTry(object o, string name, params object[] args)
        {
            try { return Call(o, name, args); }
            catch (Exception ex) { return "ERR|" + ex.Message; }
        }

        public static object Prop(object o, string name)
        {
            try
            {
                Type t = o.GetType();
                PropertyInfo pi = null;
                foreach (Type it in t.GetInterfaces()) { pi = it.GetProperty(name); if (pi != null) break; }
                if (pi == null) pi = t.GetProperty(name);
                if (pi == null) throw new MissingMemberException(name);
                return pi.GetValue(o, null);
            }
            catch (Exception ex) { return "ERR|" + ex.Message; }
        }

        public static void SetProp(object o, string name, object value)
        {
            try
            {
                Type t = o.GetType();
                PropertyInfo pi = null;
                foreach (Type it in t.GetInterfaces()) { pi = it.GetProperty(name); if (pi != null) break; }
                if (pi == null) pi = t.GetProperty(name);
                if (pi == null) throw new MissingMemberException(name);
                pi.SetValue(o, value, null);
            }
            catch (Exception ex) { throw new Exception("SetProp " + name + " failed: " + ex.Message, ex); }
        }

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

        public static List<object> List(object o)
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

        public static double Num(object o)
        {
            if (o == null) return 0.0;
            try { return Convert.ToDouble(o); } catch { return 0.0; }
        }

        public static string S(object o)
        {
            if (o == null) return "";
            try
            {
                if (o is string) return (string)o;
                if (o is double) return ((double)o).ToString("R", System.Globalization.CultureInfo.InvariantCulture);
                return Convert.ToString(o, System.Globalization.CultureInfo.InvariantCulture);
            }
            catch { return "<err>"; }
        }
    }
}
