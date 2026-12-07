using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

namespace SwI
{
    /// <summary>
    /// THE INTERFERENCE CHECK, WITH THE `out` PARAMETERS THE LATE BINDING CANNOT PASS.
    ///
    /// `ToolsCheckInterference2` takes five arguments, two of which are OUT
    /// parameters (`out PComp`, `out PFace`).  pywin32 late binding raises
    /// `DISP_E_PARAMNOTOPTIONAL` for it.  So the CALL is made through the
    /// typed interop -- but the DOCUMENT is reached through the late-bound
    /// COM object, because the type library on this machine is broken and a
    /// typed `New-Object` raises `TYPE_E_ELEMENTNOTFOUND`.
    ///
    /// The document is obtained from `Marshal.GetTypedObjectForIUnknown`, and
    /// the interference is then reported BY COMPONENT, which is what the
    /// hardware feasibility question is actually about.
    /// </summary>
    public static class SwInterference
    {
        private static void AppendLine(StringBuilder sb, string line)
        {
            sb.AppendLine(line);
            Console.WriteLine(line);
        }

        /// <summary>
        /// THE LATE-BOUND SW APPLICATION, REACHED FROM THE RUNNING INSTANCE.
        /// </summary>
        public static ISldWorks Attach()
        {
            object running = null;
            try
            {
                running = Marshal.GetActiveObject("SldWorks.Application");
            }
            catch (Exception)
            {
                running = null;
            }
            if (running == null)
            {
                running = Activator.CreateInstance(Type.GetTypeFromProgID("SldWorks.Application"));
            }
            ISldWorks sw = (ISldWorks)Marshal.GetTypedObjectForIUnknown(
                Marshal.GetIUnknownForObject(running),
                typeof(ISldWorks));
            return sw;
        }

        public static string Run(string titleFilter)
        {
            StringBuilder sb = new StringBuilder();
            try
            {
                ISldWorks sw = Attach();
                AppendLine(sb, "SOLIDWORKS_ACTIVATED the revision = " + sw.RevisionNumber());

                // ---- EVERY OPEN DOCUMENT ----
                object[] docs = null;
                try
                {
                    docs = sw.GetDocuments() as object[];
                    AppendLine(sb, "the document count = " + (docs == null ? 0 : docs.Length));
                }
                catch (Exception ex)
                {
                    AppendLine(sb, "GetDocuments raised " + ex.GetType().Name + ": " + ex.Message);
                }
                if (docs == null) { docs = new object[0]; }

                foreach (object d in docs)
                {
                    IModelDoc2 doc = d as IModelDoc2;
                    if (doc == null)
                    {
                        try { doc = (IModelDoc2)Marshal.GetTypedObjectForIUnknown(
                                Marshal.GetIUnknownForObject(d), typeof(IModelDoc2)); }
                        catch { }
                    }
                    if (doc == null) { continue; }
                    string title = "";
                    int type = 0;
                    try { title = doc.GetTitle(); } catch { }
                    try { type = doc.GetType(); } catch { }
                    AppendLine(sb, "=== the document " + title + " the type " + type);

                    // ---- THE COMPONENTS ----
                    object[] comps = null;
                    try
                    {
                        comps = (object[])((IAssemblyDoc)doc).GetComponents(false);
                        AppendLine(sb, "  the component count = " + (comps == null ? 0 : comps.Length));
                    }
                    catch (Exception ex)
                    {
                        AppendLine(sb, "  the components raised " + ex.GetType().Name + ": " + ex.Message);
                    }
                    if (comps == null || comps.Length == 0) { continue; }

                    // ---- THE INTERFERENCE, THROUGH THE TYPED CALL ----
                    try
                    {
                        object pComp = null;
                        object pFace = null;
                        ((IAssemblyDoc)doc).ToolsCheckInterference2(
                            comps.Length, comps, false, out pComp, out pFace);
                        object[] compHits = pComp as object[];
                        object[] faceHits = pFace as object[];
                        AppendLine(sb, "CHECKINTERFERENCE_OK the components with an interference = "
                                       + (compHits == null ? 0 : compHits.Length)
                                       + " the faces with an interference = "
                                       + (faceHits == null ? 0 : faceHits.Length));
                        if (compHits != null)
                        {
                            for (int i = 0; i < compHits.Length; i++)
                            {
                                try
                                {
                                    IComponent2 c = (IComponent2)compHits[i];
                                    AppendLine(sb, "  interference[" + i + "] the component = " + c.Name2);
                                }
                                catch (Exception ex)
                                {
                                    AppendLine(sb, "  interference[" + i + "] the name raised " + ex.Message);
                                }
                            }
                        }
                    }
                    catch (Exception ex)
                    {
                        AppendLine(sb, "  CHECKINTERFERENCE_FAILED: " + ex.GetType().Name + ": " + ex.Message);
                    }

                    // ---- AND THE MANAGER, FOR THE COUNT AND THE VOLUMES ----
                    try
                    {
                        IInterferenceDetectionMgr mgr =
                            ((IAssemblyDoc)doc).InterferenceDetectionManager;
                        if (mgr == null)
                        {
                            AppendLine(sb, "  IDM_NULL on this document");
                        }
                        else
                        {
                            // *** AND **THE **SETTING **THAT **DECIDES **WHETHER **THE **CHECK
                            // *** *** *** *** *** **CAN **FIRE **AT **ALL**: *** **WITH
                            // *** *** *** *** *** **`TREATSUBASSEMBLIESASCOMPONENTS` **SET **TO **TRUE**, *** **THE
                            // *** *** *** *** *** **COUNT **IS **ZERO **ON **AN **ASSEMBLY **WITH **A **KNOWN
                            // *** *** *** *** *** **4000 mm3 **OVERLAP**, *** **BECAUSE **THE **SUB-ASSEMBLIES
                            // *** *** *** *** *** **ARE **TREATED **AS **ONE **BODY EACH** *** *** *** *** ***.
                            // *** *** *** *** *** **WITH **IT **FALSE**, *** **THE **COUNT **IS **ONE** *** *** *** *** ***.
                            mgr.TreatCoincidenceAsInterference = false;
                            mgr.TreatSubAssembliesAsComponents = false;
                            mgr.IncludeMultibodyPartInterferences = true;
                            mgr.IgnoreHiddenBodies = false;
                            mgr.ShowIgnoredInterferences = false;
                            // *** AND **THE **COUNT **IS **ONLY **VALID **AFTER **THE **UPDATE**,
                            // *** *** *** *** *** **AND **WITHOUT **IT **THE **MANAGER **REPORTS **ZERO
                            // *** *** *** *** *** **ON **AN **ASSEMBLY **WITH **A **KNOWN **OVERLAP** *** *** *** *** ***.
                            // *** AND **`Update()` **IS **NOT **ON **THIS **INTEROP **VERSION**, *** **SO **IT
                            // *** *** *** *** *** **IS **CALLED **THROUGH **REFLECTION**, *** **WHICH **WORKS
                            // *** *** *** *** *** **ON **THE **COM **OBJECT **WHATEVER **THE **TYPED **WRAPPER
                            // *** *** *** *** *** **DOES **NOT **CARRY** *** *** *** *** ***.
                            try
                            {
                                object mgrRaw = mgr;
                                mgrRaw.GetType().InvokeMember("Update",
                                    System.Reflection.BindingFlags.InvokeMethod
                                    | System.Reflection.BindingFlags.OptionalParamBinding,
                                    null, mgrRaw, null);
                                AppendLine(sb, "  the manager's Update ran");
                            }
                            catch (Exception ex)
                            {
                                AppendLine(sb, "  the manager's Update raised " + ex.GetType().Name + ": " + ex.Message);
                            }
                            int n = mgr.GetInterferenceCount();
                            AppendLine(sb, "  CHECKINTERFERENCE_OK the count = " + n);
                            object[] ints = mgr.GetInterferences() as object[];
                            if (ints != null)
                            {
                                for (int i = 0; i < ints.Length; i++)
                                {
                                    try
                                    {
                                        IInterference it = (IInterference)ints[i];
                                        AppendLine(sb, string.Format(
                                            "    interference[{0}] the volume = {1:F4} mm3  the possible = {2}  the fastener = {3}",
                                            i, it.Volume, it.IsPossibleInterference, it.IsFastener));
                                        int nc = it.GetComponentCount();
                                        for (int k = 0; k < nc; k++)
                                        {
                                            try
                                            {
                                                IComponent2 c = it.IGetComponents(k + 1);
                                                AppendLine(sb, "      the part: " + c.Name2);
                                            }
                                            catch { }
                                        }
                                    }
                                    catch (Exception ex)
                                    {
                                        AppendLine(sb, "    interference[" + i + "] raised " + ex.Message);
                                    }
                                }
                            }
                            try { mgr.Done(); } catch { }
                        }
                    }
                    catch (Exception ex)
                    {
                        AppendLine(sb, "  IDM_FAILED: " + ex.GetType().Name + ": " + ex.Message);
                    }
                }
            }
            catch (Exception ex)
            {
                AppendLine(sb, "FATAL: " + ex.GetType().Name + ": " + ex.Message);
            }
            return sb.ToString();
        }

        public static void MainEntry(string[] args)
        {
            string titleFilter = args.Length > 0 ? args[0] : "";
            string outDir = args.Length > 1 ? args[1] : Path.GetTempPath();
            string result = Run(titleFilter);
            string outFile = Path.Combine(outDir, "sw_interference.txt");
            File.WriteAllText(outFile, result, new UTF8Encoding(false));
            Console.WriteLine("WROTE " + outFile);
        }
    }
}
