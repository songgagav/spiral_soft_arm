using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

namespace SwI
{
    public static class Tool
    {
        static StringBuilder LOG = new StringBuilder();
        public static void L(string s) { LOG.AppendLine(s); }

        public static string DumpMembers(Assembly a, params string[] typeNames)
        {
            StringBuilder sb = new StringBuilder();
            foreach (string tn in typeNames)
            {
                Type t = a.GetType(tn, false);
                sb.AppendLine("=== " + tn + " ===");
                if (t == null) { sb.AppendLine("  TYPE NOT FOUND"); continue; }
                foreach (MemberInfo mi in t.GetMembers(BindingFlags.Public | BindingFlags.Instance | BindingFlags.DeclaredOnly))
                {
                    MethodInfo m = mi as MethodInfo;
                    if (m != null)
                    {
                        sb.Append("  M ").Append(mi.Name).Append('(');
                        ParameterInfo[] ps = m.GetParameters();
                        for (int i = 0; i < ps.Length; i++)
                        {
                            if (i > 0) sb.Append(", ");
                            string inner = ps[i].ParameterType.IsByRef ? ps[i].ParameterType.GetElementType().Name : ps[i].ParameterType.Name;
                            sb.Append(inner).Append(' ').Append(ps[i].Name);
                            if (ps[i].IsOut) sb.Append("[out]");
                        }
                        sb.Append(") -> ").Append(m.ReturnType.Name).AppendLine();
                    }
                    else
                    {
                        PropertyInfo p = mi as PropertyInfo;
                        if (p != null) sb.Append("  P ").Append(mi.Name).Append(" : ").Append(p.PropertyType.Name).AppendLine();
                    }
                }
            }
            return sb.ToString();
        }

        // ---------- open strategies ----------
        public class OpenAttempt
        {
            public string Strategy;
            public bool Ok;
            public int Errors;
            public int Warnings;
            public string Message;
            public IModelDoc2 Doc;
        }

        public static List<OpenAttempt> TryOpen(ISldWorks sw, string path)
        {
            List<OpenAttempt> res = new List<OpenAttempt>();

            for (int opts = 0; opts <= 1; opts++)
            {
                for (int dt = 1; dt <= 2; dt++)
                {
                    OpenAttempt a = new OpenAttempt();
                    a.Strategy = "OpenDoc6 type=" + dt + " opts=" + opts;
                    try
                    {
                        int e = 0, w = 0;
                        a.Doc = sw.OpenDoc6(path, dt, opts, "", ref e, ref w);
                        a.Errors = e; a.Warnings = w; a.Ok = a.Doc != null;
                        if (a.Ok) { res.Add(a); return res; }
                    }
                    catch (Exception ex) { a.Message = ex.GetType().Name + ": " + ex.Message; }
                    res.Add(a);
                }
            }

            string[] argStrings = new string[] { "r", "i", "d", "" };
            foreach (string argStr in argStrings)
            {
                OpenAttempt a = new OpenAttempt();
                a.Strategy = "LoadFile4 arg='" + argStr + "' importData=null";
                try
                {
                    int e = 0;
                    a.Doc = sw.LoadFile4(path, argStr, null, ref e);
                    a.Errors = e; a.Ok = a.Doc != null;
                    if (a.Ok) { res.Add(a); return res; }
                }
                catch (Exception ex) { a.Message = ex.GetType().Name + ": " + ex.Message; }
                res.Add(a);
            }

            OpenAttempt b = new OpenAttempt();
            b.Strategy = "LoadFile4 arg='r' with GetImportFileData";
            try
            {
                object imp = sw.GetImportFileData(path);
                int e = 0;
                b.Doc = sw.LoadFile4(path, "r", imp, ref e);
                b.Errors = e; b.Ok = b.Doc != null;
            }
            catch (Exception ex) { b.Message = ex.GetType().Name + ": " + ex.Message; }
            res.Add(b);
            return res;
        }

        public static string RunOpenMatrix(string path)
        {
            StringBuilder sb = new StringBuilder();
            ISldWorks sw = NewSw();
            try
            {
                sw.Visible = false;
                List<OpenAttempt> atts = TryOpen(sw, path);
                foreach (OpenAttempt a in atts)
                {
                    sb.Append("  ").Append(a.Strategy).Append(" -> ok=").Append(a.Ok)
                      .Append(" errs=").Append(a.Errors).Append(" warns=").Append(a.Warnings);
                    if (!String.IsNullOrEmpty(a.Message)) sb.Append(" msg=").Append(a.Message);
                    sb.AppendLine();
                    if (a.Ok)
                    {
                        try { sb.Append("     title=").Append(a.Doc.GetTitle()).Append(" type=").Append(a.Doc.GetType()).AppendLine(); }
                        catch (Exception ex) { sb.Append("     title EX: ").Append(ex.Message).AppendLine(); }
                        break;
                    }
                }
            }
            catch (Exception ex) { sb.Append("FATAL: ").Append(ex.Message).AppendLine(); }
            finally { try { sw.ExitApp(); } catch { } }
            return sb.ToString();
        }

        public static ISldWorks NewSw()
        {
            object o = Activator.CreateInstance(typeof(SldWorksClass));
            return (ISldWorks)o;
        }

        public static void MainEntry(string[] args)
        {
            string mode = args.Length > 0 ? args[0] : "dump";
            string outp = args.Length > 1 ? args[1] : "dump.txt";

            Assembly sld = Assembly.LoadFrom(@"D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist\SolidWorks.Interop.sldworks.dll");
            Assembly swc = Assembly.LoadFrom(@"D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist\SolidWorks.Interop.swconst.dll");

            StringBuilder sb = new StringBuilder();
            if (mode == "dump")
            {
                sb.Append(DumpMembers(sld,
                    "SolidWorks.Interop.sldworks.IModelDocExtension",
                    "SolidWorks.Interop.sldworks.IMassProperty",
                    "SolidWorks.Interop.sldworks.IMassProperty2",
                    "SolidWorks.Interop.sldworks.IAssemblyDoc",
                    "SolidWorks.Interop.sldworks.IInterferenceDetection",
                    "SolidWorks.Interop.sldworks.IInterference",
                    "SolidWorks.Interop.sldworks.IComponent2",
                    "SolidWorks.Interop.sldworks.IBody2",
                    "SolidWorks.Interop.sldworks.IModelDoc2"));
                sb.AppendLine("=== swconst enums ===");
                foreach (string en in new string[] { "swOpenDocOptions_e", "swFileLoadError_e", "swSaveAsOptions_e", "swSaveAsVersion_e", "swMassPropertyDensity_e", "swBodyType_e", "swConstrainedSymbol_e" })
                {
                    Type t = swc.GetType("SolidWorks.Interop.swconst." + en, false);
                    if (t == null) { sb.AppendLine("  " + en + " NOT FOUND"); continue; }
                    sb.AppendLine("--- " + en + " ---");
                    foreach (object v in Enum.GetValues(t))
                    {
                        try { sb.AppendLine("  " + v.ToString() + " = " + Convert.ToInt64(v)); } catch { }
                    }
                }
                sb.AppendLine("=== sldworks enums ===");
                foreach (string en in new string[] { "swDocumentTypes_e", "swBodyType_e", "swMassPropertyType_e", "swInterferenceDetectionTreatCoincidenceAsInterference_e" })
                {
                    Type t = sld.GetType("SolidWorks.Interop.sldworks." + en, false);
                    if (t == null) { sb.AppendLine("  " + en + " NOT FOUND"); continue; }
                    sb.AppendLine("--- " + en + " ---");
                    foreach (object v in Enum.GetValues(t))
                    {
                        try { sb.AppendLine("  " + v.ToString() + " = " + Convert.ToInt64(v)); } catch { }
                    }
                }
            }
            else if (mode == "open")
            {
                for (int i = 2; i < args.Length; i++)
                {
                    sb.AppendLine("### " + args[i]);
                    sb.Append(RunOpenMatrix(args[i]));
                }
            }
            File.WriteAllText(outp, sb.ToString(), new UTF8Encoding(false));
        }
    }
}
