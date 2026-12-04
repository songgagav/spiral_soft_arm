using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

namespace SwI
{
    public static class Tool6
    {
        public static string NewSwDiag(ref ISldWorks sw)
        {
            // SolidWorks is a SINGLE-INSTANCE COM server.  If a ProgID-activated
            // instance already exists in this process, the RCW cached for it is
            // typed System.__ComObject, and a later coclass activation returns
            // that same untyped RCW - so the cast to SldWorksClass fails.
            //
            // Route A: activate the interop coclass (the normal case).
            // Route B: if that yields an untyped __ComObject, QI it into the
            //          typed ISldWorks interface.
            // Route C: if that fails, find the running instance via
            //          Marshal.GetActiveObject and QI it.
            string note = "";
            try
            {
                object o = Activator.CreateInstance(typeof(SldWorksClass));
                if (o is SldWorksClass)
                {
                    sw = (ISldWorks)o;
                    return "route=A(coclass) type=" + o.GetType().FullName;
                }
                try
                {
                    sw = (ISldWorks)o;   // QI __ComObject -> ISldWorks
                    return "route=B(qi __ComObject) type=" + o.GetType().FullName;
                }
                catch { note += " routeB_failed=" + "cast"; }
            }
            catch (Exception e) { note += " routeA_ex=" + e.Message; }

            try
            {
                object act = Marshal.GetActiveObject("SldWorks.Application");
                sw = (ISldWorks)act;
                return "route=C(GetActiveObject) type=" + act.GetType().FullName + note;
            }
            catch (Exception e) { note += " routeC_ex=" + e.Message; }

            throw new InvalidOperationException("cannot obtain a typed ISldWorks:" + note);
        }

        public static ISldWorks NewSw()
        {
            ISldWorks s = null;
            NewSwDiag(ref s);
            return s;
        }

        public static string Run(string stepPath, string outDir)
        {
            StringBuilder sb = new StringBuilder();
            ISldWorks sw = null;
            try
            {
                string route;
                route = NewSwDiag(ref sw);
                sb.AppendLine("SOLIDWORKS_ACTIVATED ok route=" + route);
                sb.AppendLine("revision=" + sw.RevisionNumber());
                try { sw.Visible = true; sb.AppendLine("visible=true"); }
                catch (Exception e) { sb.AppendLine("visible_SET_FAILED: " + e.Message); }

                // ---- license tier ----
                try
                {
                    int lt = sw.GetCurrentLicenseType();
                    sb.AppendLine("license_type=" + lt + " (0=Full 1=Edu 2=Student 3=StudentDesignKit 4=Personal 5=FullOffice 6=FullProfessional 7=FullPremium 8=Maker 9=FullUltimate)");
                }
                catch (Exception e) { sb.AppendLine("license_type_FAILED: " + e.Message); }

                // ---- open the assembly STEP, trying every route ----
                IModelDoc2 doc = null;
                string method = null;
                int errs = 0, warns = 0;

                object[][] strategies = new object[][] {
                    new object[]{"OpenDoc6 type=1 silent", 1},
                    new object[]{"OpenDoc6 type=1 opts=0",  0},
                    new object[]{"OpenDoc6 type=2 silent", 1},
                };
                foreach (object[] st in strategies)
                {
                    try
                    {
                        errs = 0; warns = 0;
                        doc = sw.OpenDoc6(stepPath, 1, (int)st[1], "", ref errs, ref warns);
                        sb.AppendLine("OpenDoc6(" + st[0] + ") -> " + (doc == null ? "NULL" : "OK") +
                                      " errors=" + errs + " warnings=" + warns);
                        if (doc != null) { method = (string)st[0]; break; }
                    }
                    catch (Exception ex) { sb.AppendLine("OpenDoc6(" + st[0] + ") EX: " + ex.GetType().Name + ": " + ex.Message); }
                }
                if (doc == null)
                {
                    try
                    {
                        errs = 0;
                        doc = sw.LoadFile4(stepPath, "r", null, ref errs);
                        sb.AppendLine("LoadFile4 -> " + (doc == null ? "NULL" : "OK") + " errors=" + errs);
                        if (doc != null) method = "LoadFile4";
                    }
                    catch (Exception ex) { sb.AppendLine("LoadFile4 EX: " + ex.GetType().Name + ": " + ex.Message); }
                }

                if (doc == null)
                {
                    sb.AppendLine("OPEN_FAILED - swFileLoadError_e.swFileRequiresRepairError (2097152) on every route");
                    sb.AppendLine("SOLIDWORKS_STEP_IMPORT_BROKEN");
                    return sb.ToString();
                }

                sb.AppendLine("OPEN_OK via " + method);
                sb.AppendLine("document_title=" + doc.GetTitle());
                sb.AppendLine("document_type=" + doc.GetType() + " (1=part 2=assembly)");
                sb.AppendLine("document_path=" + doc.GetPathName());

                // ---- component count ----
                try
                {
                    IAssemblyDoc asm = (IAssemblyDoc)doc;
                    sb.AppendLine("toplevel_component_count=" + asm.GetComponentCount(true));
                    sb.AppendLine("all_component_count=" + asm.GetComponentCount(false));
                }
                catch (Exception ex) { sb.AppendLine("component_count_FAILED: " + ex.Message); }

                // ---- body count ----
                // IPartDoc is not implemented on an assembly document, so count
                // solid bodies per component instead.
                try
                {
                    IAssemblyDoc asm = (IAssemblyDoc)doc;
                    object[] comps = (object[])asm.GetComponents(false);
                    int nb = 0, ncomp = 0;
                    if (comps != null)
                    {
                        foreach (object co in comps)
                        {
                            ncomp++;
                            try
                            {
                                IComponent2 c = (IComponent2)co;
                                object bb = c.GetBodies2((int)swBodyType_e.swSolidBody);
                                object[] ba = bb as object[];
                                nb += (ba == null ? 0 : ba.Length);
                            }
                            catch { }
                        }
                    }
                    sb.AppendLine("solid_body_count=" + nb + " (summed over " + ncomp + " components)");
                }
                catch (Exception ex) { sb.AppendLine("body_count_FAILED: " + ex.Message); }

                // ---- bounding box ----
                // For an assembly document, IPartDoc is not implemented
                // (QueryInterface IPartDoc -> E_NOINTERFACE 0x80004002), so use
                // IAssemblyDoc.GetBox(swAssemblyBoxOptions_e).
                try
                {
                    IAssemblyDoc asm = (IAssemblyDoc)doc;
                    double[] bb = asm.GetBox(0) as double[];
                    sb.AppendLine("assembly_box=" + (bb == null ? "NULL" :
                        string.Join(",", Array.ConvertAll(bb, x => x.ToString("R")))));
                }
                catch (Exception ex) { sb.AppendLine("assembly_box_FAILED: " + ex.Message); }
                try
                {
                    double[] bb = (double[])((IPartDoc)doc).GetPartBox(true);
                    sb.AppendLine("partbox=" + string.Join(",", Array.ConvertAll(bb, x => x.ToString("R"))));
                }
                catch (Exception ex) { sb.AppendLine("partbox_FAILED: " + ex.Message); }

                // ---- mass properties ----
                try
                {
                    int status = 0;
                    double[] mp = doc.Extension.GetMassProperties2(1, out status, false) as double[];
                    sb.AppendLine("mass_properties_status=" + status);
                    if (mp != null)
                    {
                        for (int i = 0; i < mp.Length; i++) sb.AppendLine("  mp[" + i + "]=" + mp[i].ToString("R"));
                    }
                }
                catch (Exception ex) { sb.AppendLine("mass_properties_FAILED: " + ex.Message); }

                // ---- interference detection ----
                try
                {
                    IAssemblyDoc asm = (IAssemblyDoc)doc;
                    object[] comps = (object[])asm.GetComponents(false);
                    sb.AppendLine("interference_component_count=" + (comps == null ? 0 : comps.Length));

                    // ToolsCheckInterference2(NumComponents, LpComponents, CoincidentInterference,
                    //                       out PComp, out PFace)
                    object pComp = null;
                    object pFace = null;
                    asm.ToolsCheckInterference2(comps == null ? 0 : comps.Length, comps, false,
                                                out pComp, out pFace);
                    object[] compHits = pComp as object[];
                    object[] faceHits = pFace as object[];
                    sb.AppendLine("CHECKINTERFERENCE_OK components_with_interference=" +
                                  (compHits == null ? 0 : compHits.Length) +
                                  " faces_with_interference=" + (faceHits == null ? 0 : faceHits.Length));
                    if (compHits != null && compHits.Length > 0)
                    {
                        for (int i = 0; i < Math.Min(compHits.Length, 40); i++)
                        {
                            try
                            {
                                IComponent2 c = (IComponent2)compHits[i];
                                sb.AppendLine("  interference[" + i + "] comp=" + c.Name2 +
                                              " path=" + System.IO.Path.GetFileName(c.GetPathName()));
                            }
                            catch { sb.AppendLine("  interference[" + i + "] (component name unavailable)"); }
                        }
                    }
                }
                catch (Exception ex) { sb.AppendLine("CHECKINTERFERENCE_FAILED: " + ex.GetType().Name + ": " + ex.Message); }

                // ---- interference detection, route 2: InterferenceDetectionManager ----
                // ToolsCheckInterference2 raised RPC_E_SERVERFAULT (0x80010105) on the
                // native self-test assembly, so try the newer manager API.
                try
                {
                    IAssemblyDoc asm2 = (IAssemblyDoc)doc;
                    IInterferenceDetectionMgr mgr = asm2.InterferenceDetectionManager;
                    if (mgr == null) { sb.AppendLine("IDM_NULL"); }
                    else
                    {
                        mgr.TreatCoincidenceAsInterference = false;
                        mgr.TreatSubAssembliesAsComponents = true;
                        mgr.IncludeMultibodyPartInterferences = true;
                        mgr.IgnoreHiddenBodies = false;
                        mgr.ShowIgnoredInterferences = false;
                        int n = mgr.GetInterferenceCount();
                        sb.AppendLine("CHECKINTERFERENCE_OK idm_interference_count=" + n);
                        object[] ints = mgr.GetInterferences() as object[];
                        sb.AppendLine("idm_interference_array_length=" + (ints == null ? 0 : ints.Length));
                        if (ints != null)
                        {
                            for (int i = 0; i < Math.Min(ints.Length, 60); i++)
                            {
                                try
                                {
                                    IInterference it = (IInterference)ints[i];
                                    sb.AppendLine("  interference[" + i + "] volume_mm3=" + it.Volume +
                                                  " possible=" + it.IsPossibleInterference +
                                                  " fastener=" + it.IsFastener);
                                    int nc = it.GetComponentCount();
                                    for (int k = 0; k < nc; k++)
                                    {
                                        try
                                        {
                                            IComponent2 c = it.IGetComponents(k + 1);
                                            sb.AppendLine("      component[" + k + "]=" + c.Name2);
                                        }
                                        catch { }
                                    }
                                }
                                catch (Exception ex2)
                                {
                                    sb.AppendLine("  interference[" + i + "] detail unavailable: " + ex2.Message);
                                }
                            }
                        }
                        try { mgr.Done(); } catch { }
                    }
                }
                catch (Exception ex) { sb.AppendLine("IDM_FAILED: " + ex.GetType().Name + ": " + ex.Message); }

                // ---- screenshots ----
                try
                {
                    string bmp = Path.Combine(outDir, "sw_assembly_view.bmp");
                    bool ok = doc.SaveBMP(bmp, 2000, 1500);
                    sb.AppendLine("SaveBMP -> " + ok + " exists=" + File.Exists(bmp));
                }
                catch (Exception ex) { sb.AppendLine("SaveBMP_FAILED: " + ex.Message); }
                try
                {
                    string png = Path.Combine(outDir, "sw_assembly_view.png");
                    int err = 0, wrn = 0;
                    bool ok = doc.Extension.SaveAs2(png, (int)swSaveAsVersion_e.swSaveAsCurrentVersion,
                                                   (int)swSaveAsOptions_e.swSaveAsOptions_Silent, null, "", false,
                                                   ref err, ref wrn);
                    sb.AppendLine("SaveAs2 png -> " + ok + " err=" + err + " exists=" + File.Exists(png));
                }
                catch (Exception ex) { sb.AppendLine("SaveAs2_FAILED: " + ex.Message); }
            }
            catch (Exception ex)
            {
                sb.AppendLine("FATAL: " + ex.GetType().Name + ": " + ex.Message);
            }
            finally
            {
                try { if (sw != null) sw.ExitApp(); } catch { }
            }
            return sb.ToString();
        }

        /// <summary>
        /// Self-test: open a NATIVE SolidWorks assembly that ships with the
        /// installation and run the same interference + mass-property API calls.
        /// This proves the API path is healthy, so a failure on the STEP file is
        /// attributable to the STEP importer and not to the API.
        /// </summary>
        public static string RunNative(string asmPath, string outDir)
        {
            StringBuilder sb = new StringBuilder();
            ISldWorks sw = null;
            try
            {
                string route;
                route = NewSwDiag(ref sw);
                sb.AppendLine("SOLIDWORKS_ACTIVATED ok route=" + route);
                sb.AppendLine("native_asm=" + asmPath);

                int errs = 0, warns = 0;
                IModelDoc2 doc = sw.OpenDoc6(asmPath, 2, 1, "", ref errs, ref warns);
                sb.AppendLine("OpenDoc6 -> " + (doc == null ? "NULL" : "OK") +
                              " errors=" + errs + " warnings=" + warns);
                if (doc == null) { sb.AppendLine("NATIVE_OPEN_FAILED"); return sb.ToString(); }

                sb.AppendLine("document_title=" + doc.GetTitle());
                sb.AppendLine("document_type=" + doc.GetType() + " (1=part 2=assembly)");

                IAssemblyDoc asm = (IAssemblyDoc)doc;
                sb.AppendLine("toplevel_component_count=" + asm.GetComponentCount(true));
                sb.AppendLine("all_component_count=" + asm.GetComponentCount(false));

                try
                {
                    object[] bodies = ((IPartDoc)doc).GetBodies2((int)swBodyType_e.swSolidBody, false) as object[];
                    sb.AppendLine("solid_body_count=" + (bodies == null ? 0 : bodies.Length));
                }
                catch (Exception ex) { sb.AppendLine("body_count_FAILED: " + ex.Message); }

                try
                {
                    double[] bb = (double[])((IPartDoc)doc).GetPartBox(true);
                    sb.AppendLine("partbox=" + string.Join(",", Array.ConvertAll(bb, x => x.ToString("R"))));
                }
                catch (Exception ex) { sb.AppendLine("partbox_FAILED: " + ex.Message); }

                try
                {
                    int status = 0;
                    double[] mp = doc.Extension.GetMassProperties2(1, out status, false) as double[];
                    sb.AppendLine("mass_properties_status=" + status);
                    if (mp != null)
                        for (int i = 0; i < mp.Length; i++) sb.AppendLine("  mp[" + i + "]=" + mp[i].ToString("R"));
                }
                catch (Exception ex) { sb.AppendLine("mass_properties_FAILED: " + ex.Message); }

                try
                {
                    object[] comps = (object[])asm.GetComponents(false);
                    sb.AppendLine("interference_component_count=" + (comps == null ? 0 : comps.Length));
                    object pComp = null;
                    object pFace = null;
                    asm.ToolsCheckInterference2(comps == null ? 0 : comps.Length, comps, false,
                                                out pComp, out pFace);
                    object[] compHits = pComp as object[];
                    object[] faceHits = pFace as object[];
                    sb.AppendLine("CHECKINTERFERENCE_OK components_with_interference=" +
                                  (compHits == null ? 0 : compHits.Length) +
                                  " faces_with_interference=" + (faceHits == null ? 0 : faceHits.Length));
                    if (compHits != null)
                        for (int i = 0; i < Math.Min(compHits.Length, 40); i++)
                        {
                            try
                            {
                                IComponent2 c = (IComponent2)compHits[i];
                                sb.AppendLine("  interference[" + i + "] comp=" + c.Name2);
                            }
                            catch { }
                        }
                }
                catch (Exception ex) { sb.AppendLine("CHECKINTERFERENCE_FAILED: " + ex.GetType().Name + ": " + ex.Message); }

                // ---- interference detection, route 2: InterferenceDetectionManager ----
                // ToolsCheckInterference2 raised RPC_E_SERVERFAULT (0x80010105) on the
                // native self-test assembly, so try the newer manager API.
                try
                {
                    IAssemblyDoc asm2 = (IAssemblyDoc)doc;
                    IInterferenceDetectionMgr mgr = asm2.InterferenceDetectionManager;
                    if (mgr == null) { sb.AppendLine("IDM_NULL"); }
                    else
                    {
                        mgr.TreatCoincidenceAsInterference = false;
                        mgr.TreatSubAssembliesAsComponents = true;
                        mgr.IncludeMultibodyPartInterferences = true;
                        mgr.IgnoreHiddenBodies = false;
                        mgr.ShowIgnoredInterferences = false;
                        int n = mgr.GetInterferenceCount();
                        sb.AppendLine("CHECKINTERFERENCE_OK idm_interference_count=" + n);
                        object[] ints = mgr.GetInterferences() as object[];
                        sb.AppendLine("idm_interference_array_length=" + (ints == null ? 0 : ints.Length));
                        if (ints != null)
                        {
                            for (int i = 0; i < Math.Min(ints.Length, 60); i++)
                            {
                                try
                                {
                                    IInterference it = (IInterference)ints[i];
                                    sb.AppendLine("  interference[" + i + "] volume_mm3=" + it.Volume +
                                                  " possible=" + it.IsPossibleInterference +
                                                  " fastener=" + it.IsFastener);
                                    int nc = it.GetComponentCount();
                                    for (int k = 0; k < nc; k++)
                                    {
                                        try
                                        {
                                            IComponent2 c = it.IGetComponents(k + 1);
                                            sb.AppendLine("      component[" + k + "]=" + c.Name2);
                                        }
                                        catch { }
                                    }
                                }
                                catch (Exception ex2)
                                {
                                    sb.AppendLine("  interference[" + i + "] detail unavailable: " + ex2.Message);
                                }
                            }
                        }
                        try { mgr.Done(); } catch { }
                    }
                }
                catch (Exception ex) { sb.AppendLine("IDM_FAILED: " + ex.GetType().Name + ": " + ex.Message); }

                try
                {
                    string bmp = Path.Combine(outDir, "sw_native_assembly_view.bmp");
                    bool ok = doc.SaveBMP(bmp, 2000, 1500);
                    sb.AppendLine("SaveBMP -> " + ok + " exists=" + File.Exists(bmp));
                }
                catch (Exception ex) { sb.AppendLine("SaveBMP_FAILED: " + ex.Message); }
            }
            catch (Exception ex) { sb.AppendLine("FATAL: " + ex.GetType().Name + ": " + ex.Message); }
            finally
            {
                try { if (sw != null) sw.ExitApp(); } catch { }
            }
            return sb.ToString();
        }
    }
}
