using System;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

namespace SwI
{
    public static class Api2
    {
        public static ISldWorks NewSw()
        {
            object o = Activator.CreateInstance(typeof(SldWorksClass));
            return (ISldWorks)o;
        }

        public static string EnumVal(Assembly a, string typeName, long value)
        {
            Type t = a.GetType(typeName, false);
            if (t == null) return "TYPE NOT FOUND " + typeName;
            foreach (object o in Enum.GetValues(t))
            {
                try { if (Convert.ToInt64(o) == value) return typeName + "." + o.ToString() + " = " + value; } catch { }
            }
            return typeName + ": no member with value " + value;
        }

        public static List<string> EnumMembers(Assembly a, string typeName)
        {
            List<string> res = new List<string>();
            Type t = a.GetType(typeName, false);
            if (t == null) { res.Add("TYPE NOT FOUND " + typeName); return res; }
            foreach (object o in Enum.GetValues(t))
            {
                try { res.Add(o.ToString() + " = " + Convert.ToInt64(o)); } catch { res.Add(o.ToString()); }
            }
            return res;
        }

        public static List<string> Search(Assembly a, string keyword)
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
                        if (m2 != null)
                        {
                            extra = "(";
                            ParameterInfo[] ps = m2.GetParameters();
                            for (int i = 0; i < ps.Length; i++)
                            {
                                if (i > 0) extra += ", ";
                                string inner = ps[i].ParameterType.IsByRef ? ps[i].ParameterType.GetElementType().FullName : ps[i].ParameterType.FullName;
                                extra += (ps[i].ParameterType.IsByRef ? "ref " : "") + inner + " " + ps[i].Name + (ps[i].IsOut ? "[out]" : "");
                            }
                            extra += ")";
                        }
                        if (mi is PropertyInfo) extra = " [prop]";
                        res.Add(t.Name + "." + mi.Name + extra);
                    }
                }
            }
            return res;
        }

        // Try multiple ways to open a STEP file. Returns a log.
        public class OpenResult
        {
            public IModelDoc2 Doc;
            public string Method;
            public string Log = "";
        }

        public static OpenResult OpenStep(ISldWorks sw, string path)
        {
            OpenResult r = new OpenResult();
            StringBuilder sb = new StringBuilder();

            // strategy 1: OpenDoc6 docType=1 silent
            try
            {
                int e = 0, w = 0;
                IModelDoc2 d = sw.OpenDoc6(path, 1, (int)swOpenDocOptions_e.swOpenDocOptions_Silent, "", ref e, ref w);
                sb.Append("S1 OpenDoc6(type=1,silent): ").Append(d == null ? "NULL" : "OK").Append(" errs=").Append(e).Append(" warns=").Append(w).Append('\n');
                if (d != null) { r.Doc = d; r.Method = "OpenDoc6_silent_type1"; r.Log = sb.ToString(); return r; }
            }
            catch (Exception ex) { sb.Append("S1 EX: ").Append(ex.Message).Append('\n'); }

            // strategy 2: OpenDoc6 docType=1 options=0
            try
            {
                int e = 0, w = 0;
                IModelDoc2 d = sw.OpenDoc6(path, 1, 0, "", ref e, ref w);
                sb.Append("S2 OpenDoc6(type=1,opts=0): ").Append(d == null ? "NULL" : "OK").Append(" errs=").Append(e).Append(" warns=").Append(w).Append('\n');
                if (d != null) { r.Doc = d; r.Method = "OpenDoc6_type1"; r.Log = sb.ToString(); return r; }
            }
            catch (Exception ex) { sb.Append("S2 EX: ").Append(ex.Message).Append('\n'); }

            // strategy 3: OpenDoc6 docType=2 (assembly)
            try
            {
                int e = 0, w = 0;
                IModelDoc2 d = sw.OpenDoc6(path, 2, (int)swOpenDocOptions_e.swOpenDocOptions_Silent, "", ref e, ref w);
                sb.Append("S3 OpenDoc6(type=2,silent): ").Append(d == null ? "NULL" : "OK").Append(" errs=").Append(e).Append(" warns=").Append(w).Append('\n');
                if (d != null) { r.Doc = d; r.Method = "OpenDoc6_silent_type2"; r.Log = sb.ToString(); return r; }
            }
            catch (Exception ex) { sb.Append("S3 EX: ").Append(ex.Message).Append('\n'); }

            // strategy 4: LoadFile4 (FileName, ArgString, ImportData, ref Errors)
            try
            {
                int e = 0;
                IModelDoc2 d = sw.LoadFile4(path, "r", null, ref e);
                sb.Append("S4 LoadFile4('r',null): ").Append(d == null ? "NULL" : "OK").Append(" errs=").Append(e).Append('\n');
                if (d != null) { r.Doc = d; r.Method = "LoadFile4_r"; r.Log = sb.ToString(); return r; }
            }
            catch (Exception ex) { sb.Append("S4 EX: ").Append(ex.Message).Append('\n'); }

            // strategy 5: LoadFile4 with import data
            try
            {
                int e = 0;
                object imp = sw.GetImportFileData(path);
                sb.Append("S5 GetImportFileData: ").Append(imp == null ? "NULL" : "OK").Append('\n');
                if (imp != null)
                {
                    IModelDoc2 d = sw.LoadFile4(path, "r", imp, ref e);
                    sb.Append("S5 LoadFile4(import): ").Append(d == null ? "NULL" : "OK").Append(" errs=").Append(e).Append('\n');
                    if (d != null) { r.Doc = d; r.Method = "LoadFile4_import"; r.Log = sb.ToString(); return r; }
                }
            }
            catch (Exception ex) { sb.Append("S5 EX: ").Append(ex.Message).Append('\n'); }

            // strategy 6: OpenDoc7 with DocumentSpecification
            try
            {
                object spec = null;
                Type specType = typeof(DocumentSpecification);
                spec = Activator.CreateInstance(specType);
                ((DocumentSpecification)spec).DocumentType = (int)swDocumentTypes_e.swDocPART;
                ((DocumentSpecification)spec).FileName = path;
                ((DocumentSpecification)spec).Silent = true;
                IModelDoc2 d = sw.OpenDoc7(spec);
                sb.Append("S6 OpenDoc7(spec): ").Append(d == null ? "NULL" : "OK").Append('\n');
                if (d != null) { r.Doc = d; r.Method = "OpenDoc7_spec"; r.Log = sb.ToString(); return r; }
            }
            catch (Exception ex) { sb.Append("S6 EX: ").Append(ex.GetType().Name).Append(": ").Append(ex.Message).Append('\n'); }

            r.Log = sb.ToString();
            return r;
        }
    }
}
