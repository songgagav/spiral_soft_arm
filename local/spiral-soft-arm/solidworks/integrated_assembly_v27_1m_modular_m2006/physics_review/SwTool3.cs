using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using SolidWorks.Interop.sldworks;

namespace SwI
{
    public static class Tool3
    {
        public static ISldWorks NewSw()
        {
            object o = Activator.CreateInstance(typeof(SldWorksClass));
            return (ISldWorks)o;
        }

        static string Dir(IEnumerable<string> paths)
        {
            StringBuilder sb = new StringBuilder();
            foreach (string p in paths) sb.Append(p).Append('\n');
            return sb.ToString();
        }

        public static void MainEntry(string[] args)
        {
            string outp = args.Length > 0 ? args[0] : "tool3.txt";
            StringBuilder sb = new StringBuilder();
            ISldWorks sw = NewSw();
            try
            {
                try { sw.Visible = true; } catch (Exception e) { sb.AppendLine("visible EX: " + e.Message); }
                sb.AppendLine("revision=" + sw.RevisionNumber());

                // 1. native part open
                string native = args.Length > 1 ? args[1] : null;
                if (native != null)
                {
                    try
                    {
                        int e = 0;
                        object d = sw.OpenDoc6(native, 1, 1, "", ref e, ref e);
                        sb.AppendLine("native OpenDoc6 -> " + (d == null ? "NULL" : "OK") + " errs=" + e);
                        if (d != null) sb.AppendLine("   title=" + ((IModelDoc2)d).GetTitle());
                    }
                    catch (Exception ex) { sb.AppendLine("native OpenDoc6 EX: " + ex.GetType().Name + ": " + ex.Message); }
                }

                // 2. NewDocument
                try
                {
                    object d = sw.NewDocument("", (int)0, 0, 0);
                    sb.AppendLine("NewDocument -> " + (d == null ? "NULL" : "OK"));
                    if (d != null)
                    {
                        IModelDoc2 md = (IModelDoc2)d;
                        sb.AppendLine("   title=" + md.GetTitle());
                        sb.AppendLine("   type=" + md.GetType());
                        // Can we add a body? (proves modelling kernel works)
                        try
                        {
                            sb.AppendLine("   FeatureManager -> " + (md.FeatureManager == null ? "NULL" : "OK"));
                        }
                        catch (Exception ex) { sb.AppendLine("   FeatureManager EX: " + ex.Message); }
                        try { sw.CloseDoc(md.GetTitle()); } catch { }
                    }
                }
                catch (Exception ex) { sb.AppendLine("NewDocument EX: " + ex.GetType().Name + ": " + ex.Message); }

                // 3. ActiveDoc after LoadFile (maybe the doc opens but the return is null)
                string step = args.Length > 2 ? args[2] : null;
                if (step != null)
                {
                    try
                    {
                        object d = sw.LoadFile(step);
                        sb.AppendLine("LoadFile -> " + (d == null ? "NULL" : "OK"));
                    }
                    catch (Exception ex) { sb.AppendLine("LoadFile EX: " + ex.GetType().Name + ": " + ex.Message); }
                    try
                    {
                        object ad = sw.ActiveDoc;
                        sb.AppendLine("ActiveDoc after LoadFile -> " + (ad == null ? "NULL" : ((IModelDoc2)ad).GetTitle()));
                    }
                    catch (Exception ex) { sb.AppendLine("ActiveDoc EX: " + ex.Message); }
                    try
                    {
                        int n = sw.GetDocumentCount();
                        sb.AppendLine("GetDocumentCount -> " + n);
                    }
                    catch (Exception ex) { sb.AppendLine("GetDocumentCount EX: " + ex.Message); }
                }

                // 4. environment / paths
                sb.AppendLine("--- paths ---");
                try { sb.AppendLine("UserPreferenceStringValue(11)=" + sw.GetUserPreferenceStringValue(11)); } catch (Exception e) { sb.AppendLine("up1 EX " + e.Message); }
                try { sb.AppendLine("UserPreferenceStringValue(12)=" + sw.GetUserPreferenceStringValue(12)); } catch (Exception e) { sb.AppendLine("up2 EX " + e.Message); }
                try { sb.AppendLine("UserPreferenceStringValue(13)=" + sw.GetUserPreferenceStringValue(13)); } catch (Exception e) { sb.AppendLine("up3 EX " + e.Message); }
                sb.AppendLine("TEMP=" + System.Environment.GetEnvironmentVariable("TEMP"));
                sb.AppendLine("TMP =" + System.Environment.GetEnvironmentVariable("TMP"));
                sb.AppendLine("APPDATA=" + System.Environment.GetEnvironmentVariable("APPDATA"));
                sb.AppendLine("LOCALAPPDATA=" + System.Environment.GetEnvironmentVariable("LOCALAPPDATA"));

                // 5. list candidate native part files
                try
                {
                    string gen = Path.Combine(System.Environment.GetEnvironmentVariable("PUBLIC"), "Documents", "SOLIDWORKS");
                    sb.AppendLine("--- native parts under " + gen + " ---");
                    if (Directory.Exists(gen))
                    {
                        foreach (string f in Directory.GetFiles(gen, "*.sldprt", SearchOption.AllDirectories))
                            sb.AppendLine("   " + f);
                    }
                    else sb.AppendLine("   (missing)");
                    string gen2 = @"C:\ProgramData\SOLIDWORKS";
                    if (Directory.Exists(gen2))
                    {
                        foreach (string f in Directory.GetFiles(gen2, "*.sldprt", SearchOption.AllDirectories))
                            sb.AppendLine("   [PD] " + f);
                    }
                }
                catch (Exception ex) { sb.AppendLine("list EX: " + ex.Message); }
            }
            catch (Exception ex) { sb.AppendLine("FATAL: " + ex.Message); }
            finally { try { sw.ExitApp(); } catch { } }
            File.WriteAllText(outp, sb.ToString(), new UTF8Encoding(false));
        }
    }
}
