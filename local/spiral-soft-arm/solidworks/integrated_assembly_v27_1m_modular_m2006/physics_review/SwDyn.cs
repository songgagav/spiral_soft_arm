using System;
using System.Collections.Generic;
using System.IO;
using System.Text;

namespace SwPhysReview
{
    public class SwDyn
    {
        public static object OpenDoc6(object swObj, string path, int type, out int errs, out int warns)
        {
            dynamic sw = (dynamic)swObj;
            errs = 0; warns = 0;
            try
            {
                dynamic m = sw.OpenDoc6(path, type, (int)1, "", ref errs, ref warns);
                return (object)m;
            }
            catch (Exception ex) { throw new Exception("OpenDoc6 failed: " + ex.GetType().Name + ": " + ex.Message, ex); }
        }

        public static object LoadFile4(object swObj, string path, out int errs, out int warns)
        {
            dynamic sw = (dynamic)swObj;
            errs = 0; warns = 0;
            try
            {
                dynamic m = sw.LoadFile4(path, "", errs, ref warns, "");
                return (object)m;
            }
            catch (Exception ex) { throw new Exception("LoadFile4 failed: " + ex.GetType().Name + ": " + ex.Message, ex); }
        }

        public static object OpenDoc7(object swObj, string path, int type, out int errs, out int warns)
        {
            dynamic sw = (dynamic)swObj;
            errs = 0; warns = 0;
            try
            {
                dynamic m = sw.OpenDoc7(path, type, (int)1, "", (bool)false, "", ref errs, ref warns);
                return (object)m;
            }
            catch (Exception ex) { throw new Exception("OpenDoc7 failed: " + ex.GetType().Name + ": " + ex.Message, ex); }
        }

        public static string GetProp(object o, string name)
        {
            try
            {
                object v = o.GetType().InvokeMember(name, System.Reflection.BindingFlags.GetProperty, null, o, null);
                return Str(v);
            }
            catch (Exception ex) { return "EX|" + ex.GetType().Name + "|" + ex.Message; }
        }

        public static void SetProp(object o, string name, object value)
        {
            try { o.GetType().InvokeMember(name, System.Reflection.BindingFlags.SetProperty, null, o, new object[] { value }); }
            catch (Exception ex) { throw new Exception("SetProp " + name + " failed: " + ex.Message, ex); }
        }

        public static object Call(object o, string name, params object[] args)
        {
            try { return o.GetType().InvokeMember(name, System.Reflection.BindingFlags.InvokeMethod, null, o, args); }
            catch (Exception ex) { throw new Exception("Call " + name + " failed: " + ex.GetType().Name + ": " + ex.Message, ex); }
        }

        public static object CallTry(object o, string name, params object[] args)
        {
            try { return Call(o, name, args); }
            catch (Exception ex) { return "ERR|" + ex.Message; }
        }

        public static string Str(object o)
        {
            if (o == null) return "";
            try
            {
                if (o is string) return (string)o;
                if (o is double) return ((double)o).ToString("R", System.Globalization.CultureInfo.InvariantCulture);
                if (o is int) return ((int)o).ToString(System.Globalization.CultureInfo.InvariantCulture);
                if (o is bool) return ((bool)o) ? "true" : "false";
                return o.ToString();
            }
            catch { return "<unprintable>"; }
        }

        public static double[] ToDoubles(object o)
        {
            if (o == null) return null;
            try
            {
                System.Array arr = o as System.Array;
                if (arr == null) return null;
                double[] d = new double[arr.Length];
                for (int i = 0; i < arr.Length; i++) d[i] = Convert.ToDouble(arr.GetValue(i));
                return d;
            }
            catch { return null; }
        }

        // Convert an arbitrary COM SAFEARRAY / vector into a List<object>, handling
        // both object[] and a single-element-wrapped collection.
        public static List<object> ToList(object o)
        {
            List<object> res = new List<object>();
            if (o == null) return res;
            try
            {
                System.Array arr = o as System.Array;
                if (arr != null)
                {
                    for (int i = 0; i < arr.Length; i++) res.Add(arr.GetValue(i));
                    return res;
                }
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
    }
}
