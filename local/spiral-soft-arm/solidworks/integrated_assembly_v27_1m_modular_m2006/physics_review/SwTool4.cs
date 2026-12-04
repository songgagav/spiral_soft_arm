using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

namespace SwI
{
    public static class Tool4
    {
        public static ISldWorks NewSw()
        {
            object o = Activator.CreateInstance(typeof(SldWorksClass));
            return (ISldWorks)o;
        }

        public static void MainEntry(string[] args)
        {
            string outp = args[0];
            StringBuilder sb = new StringBuilder();
            ISldWorks sw = NewSw();
            try
            {
                sb.AppendLine("revision=" + sw.RevisionNumber());
                try { sw.Visible = true; sb.AppendLine("visible=true OK"); }
                catch (Exception e) { sb.AppendLine("visible EX: " + e.GetType().Name + ": " + e.Message); }

                // native part test
                for (int i = 1; i < args.Length; i++)
                {
                    string p = args[i];
                    sb.AppendLine("### " + Path.GetFileName(p));
                    try
                    {
                        int e = 0, w = 0;
                        IModelDoc2 d = sw.OpenDoc6(p, 1, 1, "", ref e, ref w);
                        sb.AppendLine("  OpenDoc6 -> " + (d == null ? "NULL" : "OK") + " errs=" + e + " warns=" + w);
                        if (d != null)
                        {
                            sb.AppendLine("    title=" + d.GetTitle() + " type=" + d.GetType());
                            try { sb.AppendLine("    bodies=" + ((object[])((IPartDoc)d).GetBodies2((int)swBodyType_e.swSolidBody, false)).Length); } catch (Exception ex) { sb.AppendLine("    bodies EX " + ex.Message); }
                            try { sw.CloseDoc(d.GetTitle()); } catch { }
                        }
                    }
                    catch (Exception ex) { sb.AppendLine("  OpenDoc6 EX: " + ex.GetType().Name + ": " + ex.Message); }
                }

                // NewDocument with a real template
                try
                {
                    string tplDir = Path.Combine(System.Environment.GetFolderPath(System.Environment.SpecialFolder.CommonApplicationData), "SOLIDWORKS");
                    sb.AppendLine("--- template search in " + tplDir + " ---");
                    if (Directory.Exists(tplDir))
                        foreach (string t in Directory.GetFiles(tplDir, "*.prtdot", SearchOption.AllDirectories))
                            sb.AppendLine("   " + t);
                }
                catch (Exception ex) { sb.AppendLine("tpl EX " + ex.Message); }
            }
            catch (Exception ex) { sb.AppendLine("FATAL: " + ex.Message); }
            finally { try { sw.ExitApp(); } catch { } }
            File.WriteAllText(outp, sb.ToString(), new UTF8Encoding(false));
        }
    }
}
