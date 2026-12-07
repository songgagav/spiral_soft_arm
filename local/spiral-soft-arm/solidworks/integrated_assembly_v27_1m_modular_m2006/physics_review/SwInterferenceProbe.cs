using System;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

namespace SwI
{
    /// <summary>
    /// WHAT THE INTERFERENCE MANAGER ACTUALLY OFFERS, AND WHICH
    /// COMBINATION OF SETTINGS SEES A KNOWN OVERLAP.
    ///
    /// The manager reports zero on an assembly with a known 4000 mm^3
    /// overlap, so either the count needs a call this build does not
    /// have, or the settings need a different combination.  This lists
    /// the manager's members from the interop assembly -- so no name is
    /// guessed -- and then runs the count under every combination of
    /// the three settings that scope it.
    ///
    /// A count that is zero under EVERY combination is not a pass; it
    /// means the route does not work on this build, and the check must
    /// say so rather than report a clean assembly.
    /// </summary>
    public static class SwInterferenceProbe
    {
        private static void AppendLine(StringBuilder sb, string line)
        {
            sb.AppendLine(line);
            Console.WriteLine(line);
        }

        public static string Run()
        {
            StringBuilder sb = new StringBuilder();
            try
            {
                object running = Marshal.GetActiveObject("SldWorks.Application");
                ISldWorks sw = (ISldWorks)Marshal.GetTypedObjectForIUnknown(
                    Marshal.GetIUnknownForObject(running), typeof(ISldWorks));
                AppendLine(sb, "SOLIDWORKS_ACTIVATED the revision = " + sw.RevisionNumber());

                object[] docs = sw.GetDocuments() as object[];
                AppendLine(sb, "the document count = " + (docs == null ? 0 : docs.Length));
                if (docs == null) { return sb.ToString(); }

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
                    if (type != 2) { continue; }   // only the assemblies
                    AppendLine(sb, "=== the assembly " + title);

                    object[] comps = null;
                    try { comps = (object[])((IAssemblyDoc)doc).GetComponents(false); }
                    catch (Exception ex) { AppendLine(sb, "  the components raised " + ex.Message); }
                    if (comps == null || comps.Length == 0) { continue; }
                    AppendLine(sb, "  the component count = " + comps.Length);

                    // ---- THE MEMBERS, LISTED RATHER THAN GUESSED ----
                    IInterferenceDetectionMgr probe =
                        ((IAssemblyDoc)doc).InterferenceDetectionManager;
                    if (probe == null)
                    {
                        AppendLine(sb, "  IDM_NULL on this document");
                        continue;
                    }
                    AppendLine(sb, "  === THE MANAGER's MEMBERS ===");
                    foreach (MemberInfo mi in probe.GetType().GetMembers())
                    {
                        if (mi.DeclaringType == typeof(object)) { continue; }
                        AppendLine(sb, "    " + mi.MemberType + " " + mi.Name);
                    }

                    // ---- THE COUNT, UNDER EVERY COMBINATION ----
                    AppendLine(sb, "  === THE COUNT UNDER EVERY COMBINATION ===");
                    bool[] booleans = new bool[] { false, true };
                    foreach (bool coincident in booleans)
                    foreach (bool subassemblies in booleans)
                    foreach (bool multibody in booleans)
                    {
                        IInterferenceDetectionMgr mgr =
                            ((IAssemblyDoc)doc).InterferenceDetectionManager;
                        if (mgr == null) { continue; }
                        try
                        {
                            mgr.TreatCoincidenceAsInterference = coincident;
                            mgr.TreatSubAssembliesAsComponents = subassemblies;
                            mgr.IncludeMultibodyPartInterferences = multibody;
                            mgr.IgnoreHiddenBodies = false;
                            mgr.ShowIgnoredInterferences = false;
                            int n = mgr.GetInterferenceCount();
                            AppendLine(sb, string.Format(
                                "    coincident={0} subassemblies={1} multibody={2} -> the count = {3}",
                                coincident, subassemblies, multibody, n));
                            if (n > 0)
                            {
                                object[] ints = mgr.GetInterferences() as object[];
                                AppendLine(sb, "      the interferences = "
                                               + (ints == null ? 0 : ints.Length));
                                if (ints != null)
                                {
                                    for (int i = 0; i < ints.Length; i++)
                                    {
                                        try
                                        {
                                            IInterference it = (IInterference)ints[i];
                                            AppendLine(sb, string.Format(
                                                "        [{0}] the volume = {1:F4} mm3  the possible = {2}  the fastener = {3}",
                                                i, it.Volume, it.IsPossibleInterference, it.IsFastener));
                                            int nc = it.GetComponentCount();
                                            for (int k = 0; k < nc; k++)
                                            {
                                                try
                                                {
                                                    IComponent2 c = it.IGetComponents(k + 1);
                                                    AppendLine(sb, "          the part: " + c.Name2);
                                                }
                                                catch { }
                                            }
                                        }
                                        catch (Exception ex)
                                        {
                                            AppendLine(sb, "        [" + i + "] raised " + ex.Message);
                                        }
                                    }
                                }
                            }
                            try { mgr.Done(); } catch { }
                        }
                        catch (Exception ex)
                        {
                            AppendLine(sb, string.Format(
                                "    coincident={0} subassemblies={1} multibody={2} -> raised {3}",
                                coincident, subassemblies, multibody, ex.Message));
                        }
                    }

                    // ---- AND THE COMPONENTS' OWN BODIES ----
                    AppendLine(sb, "  === EACH COMPONENT's BODIES ===");
                    foreach (object c in comps)
                    {
                        try
                        {
                            IComponent2 comp = (IComponent2)c;
                            object[] bodies = comp.GetBodies2((int)swBodyType_e.swSolidBody) as object[];
                            AppendLine(sb, "    " + comp.Name2 + " the bodies = "
                                           + (bodies == null ? 0 : bodies.Length));
                            double vol = 0.0;
                            if (bodies != null)
                            {
                                foreach (object b in bodies)
                                {
                                    try
                                    {
                                        IBody2 body = (IBody2)b;
                                        // *** AND **THE **MASS **PROPERTIES **COME **BACK **AS **AN
                                        // *** *** *** *** *** **OBJECT **ON **THIS **INTEROP**, *** **SO **THE
                                        // *** *** *** *** *** **ARRAY **IS **READ **THROUGH **THE **BASE **TYPE** *** *** *** *** ***.
                                        object raw = body.GetMassProperties(1);
                                        Array arr = raw as Array;
                                        if (arr != null && arr.Length > 3)
                                        {
                                            vol += Convert.ToDouble(arr.GetValue(3));
                                        }
                                    }
                                    catch { }
                                }
                            }
                            AppendLine(sb, "      the volume = " + vol.ToString("F3") + " mm3");
                        }
                        catch (Exception ex)
                        {
                            AppendLine(sb, "    a component raised " + ex.Message);
                        }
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
            string outDir = args.Length > 0 ? args[0] : Path.GetTempPath();
            string result = Run();
            string outFile = Path.Combine(outDir, "sw_interference_probe.txt");
            File.WriteAllText(outFile, result, new UTF8Encoding(false));
            Console.WriteLine("WROTE " + outFile);
        }
    }
}
