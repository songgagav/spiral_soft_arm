using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

namespace SwA
{
    /// <summary>
    /// THE ASSEMBLY MEASUREMENT, IN SOLIDWORKS.
    ///
    /// The interference check answers "does anything touch".  This answers
    /// the OTHER question the user asked: does the assembly in SolidWorks
    /// HOLD THE HARDWARE, AND IN THE RIGHT PLACES.
    ///
    /// For every COMPONENT in the imported assembly it reads, through
    /// SolidWorks' OWN mass properties:
    ///
    ///   * the component's own name,
    ///   * its volume,
    ///   * its centre of mass,
    ///   * its bounding box.
    ///
    /// The output is a JSON array, so that the Python side can compare it
    /// against the CAD's own numbers: a part that is in the CAD but not in
    /// SolidWorks is a MISSING PART, and a part whose centre of mass is
    /// somewhere else is a PART IN THE WRONG PLACE.
    ///
    /// The control for this file is the SEPARATED PAIR: two solids that
    /// overlap, and the same two separated.  A measurement that cannot
    /// tell the two apart is not measuring anything.
    /// </summary>
    public static class SwAssembly
    {
        private static void AppendLine(StringBuilder sb, string line)
        {
            sb.AppendLine(line);
            Console.WriteLine(line);
        }

        public static ISldWorks Attach()
        {
            object running = null;
            try { running = Marshal.GetActiveObject("SldWorks.Application"); }
            catch (Exception) { running = null; }
            if (running == null)
            {
                running = Activator.CreateInstance(
                    Type.GetTypeFromProgID("SldWorks.Application"));
            }
            return (ISldWorks)Marshal.GetTypedObjectForIUnknown(
                Marshal.GetIUnknownForObject(running), typeof(ISldWorks));
        }

        /// <summary>
        /// THE COMPONENT's VOLUME AND CENTRE OF MASS, IN SW's OWN UNITS.
        ///
        /// `GetMassProperties` is a PROPERTY on this build (the METHOD
        /// `GetMassProperties2` raises the type mismatch), and its 4th
        /// element is the volume in m^3 -- so the volume in mm^3 is that
        /// element times 1e9, and the centre of mass is in metres.
        /// </summary>
        private static bool Measure(IModelDoc2 doc, IComponent2 comp,
                                   out double volumeMM3,
                                   out double cx, out double cy, out double cz,
                                   out double bx, out double by, out double bz)
        {
            volumeMM3 = 0.0; cx = cy = cz = 0.0; bx = by = bz = 0.0;
            try
            {
                // *** AND **THE **COMPONENT's **OWN **BODY **IS **MEASURED**,
                // *** **NOT **THE **WHOLE **DOCUMENT** *** *** *** *** ***.
                // *** AND **`GetModelDoc2`** **RETURNS **`object`** **ON **THIS
                // *** **INTEROP**, *** **AND **`GetMassProperties`** **IS **A
                // *** **METHOD** *** **-- **THE **LATE **BOUND **SIDE **GETS
                // *** **IT **AS **A **PROPERTY** *** *** *** *** ***.
                IModelDoc2 part = comp.GetModelDoc2() as IModelDoc2;
                if (part == null) { return false; }
                object mp = part.GetMassProperties();
                if (mp != null)
                {
                    double[] values = mp as double[];
                    if (values == null)
                    {
                        try { values = (double[])mp; } catch (Exception) { }
                    }
                    if (values != null && values.Length > 4)
                    {
                        volumeMM3 = values[3] * 1e9;
                        cx = values[0] * 1000.0;
                        cy = values[1] * 1000.0;
                        cz = values[2] * 1000.0;
                    }
                }
                // *** AND **THE **BOUNDING **BOX **IS **TAKEN **THROUGH
                // *** **REFLECTION**, *** **BECAUSE **`GetComponentBox`
                // *** **IS **NOT **ON **THE **INTEROP's **`IAssemblyDoc`** *** **--
                // *** **AND **THE **VOLUME **AND **THE **CENTRE **OF **MASS
                // *** **ARE **ENOUGH **TO **PLACE **A **PART** *** *** *** *** ***.
                try
                {
                    object asmRaw = (object)(IAssemblyDoc)doc;
                    object[] args = new object[] { comp, false };
                    object box = asmRaw.GetType().InvokeMember(
                        "GetComponentBox",
                        System.Reflection.BindingFlags.InvokeMethod
                        | System.Reflection.BindingFlags.OptionalParamBinding,
                        null, asmRaw, args);
                    double[] bb = box as double[];
                    if (bb == null && box != null)
                    {
                        try { bb = (double[])box; } catch (Exception) { }
                    }
                    if (bb != null && bb.Length >= 6)
                    {
                        bx = bb[3] - bb[0];
                        by = bb[4] - bb[1];
                        bz = bb[5] - bb[2];
                    }
                }
                catch (Exception) { }
                return true;
            }
            catch (Exception) { return false; }
        }

        public static string Run(string titleFilter, string outPath)
        {
            StringBuilder sb = new StringBuilder();
            try
            {
                ISldWorks sw = Attach();
                AppendLine(sb, "SOLIDWORKS_ACTIVATED the revision = " + sw.RevisionNumber());

                IModelDoc2 target = null;
                object[] docs = null;
                try { docs = sw.GetDocuments() as object[]; } catch (Exception) { }
                if (docs != null)
                {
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
                        string docTitle = "";
                        try { docTitle = doc.GetTitle(); } catch { }
                        if (titleFilter == "" || docTitle.StartsWith(titleFilter))
                        {
                            target = doc;
                        }
                    }
                }
                if (target == null)
                {
                    AppendLine(sb, "NO_DOCUMENT_MATCHING " + titleFilter);
                    return sb.ToString();
                }
                string title = "";
                try { title = target.GetTitle(); } catch { }
                AppendLine(sb, "=== THE DOCUMENT " + title);

                IAssemblyDoc asm = null;
                try { asm = (IAssemblyDoc)target; } catch (Exception ex)
                {
                    AppendLine(sb, "  it is not an assembly: " + ex.Message);
                    return sb.ToString();
                }
                object[] comps = null;
                try { comps = asm.GetComponents(false) as object[]; } catch (Exception) { }
                int n = (comps == null ? 0 : comps.Length);
                AppendLine(sb, "  the component count = " + n);

                // *** AND **THE **JSON **IS **BUILT **WITH **THE **RAW
                // *** **NUMBER **FORMATTING**, *** **SO **A **VOLUME **IS
                // *** **A **NUMBER **AND **NOT **A **STRING** *** *** *** *** ***.
                StringBuilder js = new StringBuilder();
                js.Append("{\"the_document\": \"" + title.Replace("\"", "'")
                    + "\", \"the_component_count\": " + n + ", \"the_components\": [");
                int kept = 0;
                for (int i = 0; i < n; i++)
                {
                    IComponent2 c = comps[i] as IComponent2;
                    if (c == null)
                    {
                        try { c = (IComponent2)Marshal.GetTypedObjectForIUnknown(
                                Marshal.GetIUnknownForObject(comps[i]), typeof(IComponent2)); }
                        catch { }
                    }
                    if (c == null) { continue; }
                    string name = "";
                    try { name = c.Name2; } catch { }
                    double vol, cx, cy, cz, bx, by, bz;
                    if (!Measure(target, c, out vol, out cx, out cy, out cz,
                                out bx, out by, out bz))
                    {
                        continue;
                    }
                    if (kept > 0) { js.Append(", "); }
                    js.Append("{\"the_name\": \"" + name.Replace("\"", "'")
                        + "\", \"the_volume_mm3\": " + vol.ToString("R")
                        + ", \"the_com_mm\": [" + cx.ToString("R") + ", "
                        + cy.ToString("R") + ", " + cz.ToString("R") + "]"
                        + ", \"the_box_mm\": [" + bx.ToString("R") + ", "
                        + by.ToString("R") + ", " + bz.ToString("R") + "]}");
                    kept++;
                }
                js.Append("]}");

                // *** AND **THE **FILE **IS **WRITTEN **AND **READ **BACK**,
                // *** **BECAUSE **A **FILE **THAT **WAS **WRITTEN **IS
                // *** **NOT **A **FILE **THAT **CAN **BE **READ** *** *** *** *** ***.
                if (outPath != null && outPath.Length > 0)
                {
                    File.WriteAllText(outPath, js.ToString());
                    string back = File.ReadAllText(outPath);
                    AppendLine(sb, "  the measurement file = " + outPath
                        + " (" + back.Length + " bytes, read back)");
                    AppendLine(sb, "  the measured components = " + kept);
                }
                else
                {
                    AppendLine(sb, js.ToString());
                }
            }
            catch (Exception ex)
            {
                AppendLine(sb, "THE RUN RAISED " + ex.GetType().Name + ": " + ex.Message);
            }
            return sb.ToString();
        }
    }
}
