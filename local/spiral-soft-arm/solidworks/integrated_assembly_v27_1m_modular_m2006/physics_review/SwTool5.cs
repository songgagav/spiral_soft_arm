using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

namespace SwI
{
    public static class Tool5
    {
        public static ISldWorks NewSw()
        {
            object o = Activator.CreateInstance(typeof(SldWorksClass));
            return (ISldWorks)o;
        }

        public static void MainEntry(string[] args)
        {
            string outp = args[0];
            string workDir = args[1];
            string native = args.Length > 2 ? args[2] : null;
            StringBuilder sb = new StringBuilder();
            ISldWorks sw = NewSw();
            try
            {
                sb.AppendLine("revision=" + sw.RevisionNumber());
                try { sw.Visible = true; sb.AppendLine("visible=true"); }
                catch (Exception e) { sb.AppendLine("visible EX: " + e.Message); }

                if (native != null && File.Exists(native))
                {
                    int e = 0, w = 0;
                    IModelDoc2 d = sw.OpenDoc6(native, 1, 1, "", ref e, ref w);
                    sb.AppendLine("native OpenDoc6 -> " + (d == null ? "NULL" : "OK") + " errs=" + e);
                    if (d != null)
                    {
                        sb.AppendLine("  title=" + d.GetTitle() + " type=" + d.GetType());

                        // ---- mass properties (proves the API works) ----
                        try
                        {
                            int status = 0;
                            object mpo = d.Extension.GetMassProperties2(1, out status, false);
                            double[] mp = mpo as double[];
                            sb.AppendLine("  GetMassProperties2 -> status=" + status + " len=" + (mp == null ? -1 : mp.Length));
                            if (mp != null) for (int i = 0; i < mp.Length; i++) sb.Append("  mp[" + i + "]=" + mp[i].ToString("R"));
                            sb.AppendLine();
                        }
                        catch (Exception ex) { sb.AppendLine("  GetMassProperties2 EX: " + ex.GetType().Name + ": " + ex.Message); }

                        try
                        {
                            object mpo = d.GetMassProperties();
                            double[] mp = mpo as double[];
                            sb.AppendLine("  ModelDoc2.GetMassProperties -> len=" + (mp == null ? -1 : mp.Length));
                            if (mp != null) for (int i = 0; i < mp.Length; i++) sb.Append("  mp[" + i + "]=" + mp[i].ToString("R"));
                            sb.AppendLine();
                        }
                        catch (Exception ex) { sb.AppendLine("  ModelDoc2.GetMassProperties EX: " + ex.GetType().Name + ": " + ex.Message); }

                        // ---- export to STEP, then reopen it ----
                        string stepOut = Path.Combine(workDir, "sw_exported.step");
                        try
                        {
                            int err = 0, warn = 0;
                            bool ok = d.Extension.SaveAs(stepOut, (int)swSaveAsVersion_e.swSaveAsCurrentVersion,
                                                      (int)swSaveAsOptions_e.swSaveAsOptions_Silent, null, ref err, ref warn);
                            sb.AppendLine("  Export STEP -> ok=" + ok + " err=" + err + " warn=" + warn +
                                          " exists=" + File.Exists(stepOut) +
                                          (File.Exists(stepOut) ? " size=" + new FileInfo(stepOut).Length : ""));
                        }
                        catch (Exception ex) { sb.AppendLine("  Export STEP EX: " + ex.GetType().Name + ": " + ex.Message); }

                        if (File.Exists(stepOut))
                        {
                            try
                            {
                                int e2 = 0, w2 = 0;
                                IModelDoc2 d2 = sw.OpenDoc6(stepOut, 1, 1, "", ref e2, ref w2);
                                sb.AppendLine("  reopen own STEP -> " + (d2 == null ? "NULL" : "OK") + " errs=" + e2);
                                if (d2 != null) sb.AppendLine("    title=" + d2.GetTitle());
                            }
                            catch (Exception ex) { sb.AppendLine("  reopen EX: " + ex.Message); }
                        }

                        // ---- screenshot via SaveBMP ----
                        try
                        {
                            string bmp = Path.Combine(workDir, "sw_native_part.bmp");
                            bool ok = d.SaveBMP(bmp, 1600, 1200);
                            sb.AppendLine("  SaveBMP -> ok=" + ok + " exists=" + File.Exists(bmp));
                        }
                        catch (Exception ex) { sb.AppendLine("  SaveBMP EX: " + ex.GetType().Name + ": " + ex.Message); }
                        try
                        {
                            string png = Path.Combine(workDir, "sw_native_part.png");
                            int ok = d.SaveAs3(png, (int)swSaveAsVersion_e.swSaveAsCurrentVersion, (int)swSaveAsOptions_e.swSaveAsOptions_Silent);
                            sb.AppendLine("  SaveAs3 png -> ok=" + ok + " exists=" + File.Exists(png));
                        }
                        catch (Exception ex) { sb.AppendLine("  SaveAs3 EX: " + ex.GetType().Name + ": " + ex.Message); }
                    }
                }

                sb.AppendLine("--- translator / install dirs ---");
                foreach (string d in new string[] { "lang", "translations", "api", "plugins" })
                {
                    string p = Path.Combine(@"D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS", d);
                    sb.AppendLine("  " + p + " exists=" + Directory.Exists(p));
                }
                sb.AppendLine("--- solidworks api dir listing (dll count) ---");
                try
                {
                    string api = @"D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api";
                    foreach (string f in Directory.GetFiles(api, "*", SearchOption.AllDirectories))
                        sb.AppendLine("   " + f);
                }
                catch (Exception ex) { sb.AppendLine("api list EX: " + ex.Message); }
            }
            catch (Exception ex) { sb.AppendLine("FATAL: " + ex.Message); }
            finally { try { sw.ExitApp(); } catch { } }
            File.WriteAllText(outp, sb.ToString(), new UTF8Encoding(false));
        }
    }
}
