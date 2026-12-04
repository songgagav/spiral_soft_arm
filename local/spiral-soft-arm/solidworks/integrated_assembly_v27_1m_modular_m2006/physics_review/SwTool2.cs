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
    public static class Tool2
    {
        public static ISldWorks NewSw()
        {
            object o = Activator.CreateInstance(typeof(SldWorksClass));
            return (ISldWorks)o;
        }

        public static void MainEntry(string[] args)
        {
            string outp = args.Length > 0 ? args[0] : "tool2.txt";
            StringBuilder sb = new StringBuilder();
            ISldWorks sw = NewSw();
            try
            {
                try { sw.Visible = false; } catch (Exception e) { sb.AppendLine("visible set EX: " + e.Message); }

                // list of test files: the STEPs + a minimal STEP we generate + an STL
                List<string> tests = new List<string>();
                for (int i = 1; i < args.Length; i++) tests.Add(args[i]);

                // 0) does SolidWorks see ANY open doc capability? try a built-in sample
                try
                {
                    int e = 0;
                    IModelDoc2 d = (IModelDoc2)sw.OpenDocSilent(@"C:\ProgramData\SOLIDWORKS\SOLIDWORKS 2026\models\generic\bolt.sldprt", 1, ref e);
                    sb.AppendLine("OpenDocSilent(builtin bolt) -> " + (d == null ? "NULL" : "OK") + " errs=" + e);
                    if (d != null) sb.AppendLine("   title=" + d.GetTitle());
                }
                catch (Exception ex) { sb.AppendLine("OpenDocSilent EX: " + ex.GetType().Name + ": " + ex.Message); }

                foreach (string path in tests)
                {
                    sb.AppendLine("### " + Path.GetFileName(path));
                    foreach (string[] variant in new string[][] {
                        new string[]{"OpenDoc6_type1", "0"},
                        new string[]{"OpenDoc6_type1_silent", "1"},
                        new string[]{"OpenDoc6_type1_readonly", "2"},
                        new string[]{"OpenDoc6_type2_silent", "1"},
                        new string[]{"OpenDoc3", "0"},
                        new string[]{"OpenDoc2", "0"},
                        new string[]{"OpenDocSilent", "0"},
                        new string[]{"LoadFile4_r", "0"},
                        new string[]{"LoadFile3", "0"},
                        new string[]{"LoadFile2", "0"},
                        new string[]{"LoadFile", "0"},
                        new string[]{"LoadFile4_import", "0"},
                    })
                    {
                        string name = variant[0];
                        try
                        {
                            object dobj = null;
                            int e = 0, w = 0;
                            if (name == "OpenDoc6_type1") { dobj = sw.OpenDoc6(path, 1, 0, "", ref e, ref w); }
                            else if (name == "OpenDoc6_type1_silent") { dobj = sw.OpenDoc6(path, 1, 1, "", ref e, ref w); }
                            else if (name == "OpenDoc6_type1_readonly") { dobj = sw.OpenDoc6(path, 1, 2, "", ref e, ref w); }
                            else if (name == "OpenDoc6_type2_silent") { dobj = sw.OpenDoc6(path, 2, 1, "", ref e, ref w); }
                            else if (name == "OpenDoc3") { dobj = sw.OpenDoc3(path, 1, false, false, false, false, ref e); }
                            else if (name == "OpenDoc2") { dobj = sw.OpenDoc2(path, 1, false, false, false, ref e); }
                            else if (name == "OpenDocSilent") { dobj = sw.OpenDocSilent(path, 1, ref e); }
                            else if (name == "LoadFile4_r") { dobj = sw.LoadFile4(path, "r", null, ref e); }
                            else if (name == "LoadFile3") { dobj = sw.LoadFile3(path, "r", null); }
                            else if (name == "LoadFile2") { dobj = sw.LoadFile2(path, "r"); }
                            else if (name == "LoadFile") { dobj = sw.LoadFile(path); }
                            else if (name == "LoadFile4_import")
                            {
                                object imp = sw.GetImportFileData(path);
                                dobj = sw.LoadFile4(path, "r", imp, ref e);
                            }
                            IModelDoc2 d = dobj as IModelDoc2;
                            sb.Append("  ").Append(name).Append(" -> ").Append(d == null ? "NULL" : "OK").Append(" errs=").Append(e);
                            if (d != null)
                            {
                                sb.Append(" title=").Append(d.GetTitle()).Append(" type=").Append(d.GetType());
                                try { sw.CloseDoc(d.GetTitle()); } catch { }
                                break;
                            }
                            sb.AppendLine();
                        }
                        catch (Exception ex) { sb.Append("  ").Append(name).Append(" EX: ").Append(ex.GetType().Name).Append(": ").Append(ex.Message).AppendLine(); }
                    }
                }
            }
            catch (Exception ex) { sb.AppendLine("FATAL: " + ex.Message); }
            finally { try { sw.ExitApp(); } catch { } }
            File.WriteAllText(outp, sb.ToString(), new UTF8Encoding(false));
        }
    }
}
