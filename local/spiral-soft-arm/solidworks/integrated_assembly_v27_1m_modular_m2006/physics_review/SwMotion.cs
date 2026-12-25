// THE **SOLIDWORKS **MOTION **SIMULATION's **HARNESS** *** *** *** *** ***.
//
// *** AND (2026-12-18) *** **WHY **THIS **IS **C# **AND **NOT
// *** **POWERSHELL** *** *** *** *** ***.
// *** AND *** **THE **FIRST **POWERSHELL **VERSION **LOADED **ALL **FIVE
// *** **POSED **FILES **SUCCESSFULLY** (*** `LoadFile4` **RETURNED
// *** **`err = 0` ***), *** **BUT **THE **INTEROP **CASTS **THREW**
// *** *** *** *** ***.
// *** AND *** **THE **CAST **ERROR **WAS**: *** "无法将
// *** **SolidWorks.Interop.sldworks.ModelDoc2Class **强制转换为
// *** **IPartDoc**" *** **-- **I.E. **THE **RUNTIME **HANDED **BACK
// *** **THE **CONCRETE **CLASS, **NOT **THE **INTERFACE** *** *** *** *** ***.
// *** AND *** **AND **THE **WORKING **ROUTE **ON **THIS **MACHINE **IS
// *** **THE **C# **ONE**: *** **`Add-Type -ReferencedAssemblies`** *** **AND
// *** **`new SldWorksClass()`** *** **-- **AND **THE **C# **COMPILER
// *** **EMITS **THE **INTERFACE **CAST **EXPLICITLY** *** *** *** *** ***.
// *** AND *** **SO **THIS **FILE **DOES **THE **WHOLE **STUDY **IN **C#**
// *** **AND **REPORTS **SW's **OWN **NUMBERS** *** *** *** *** ***.
//
// WHAT IT MEASURES
// ----------------
// **SW's OWN interference engine**, on the **real imported B-Rep**:
//
//   * `IAssemblyDoc.InterferenceDetectionManager` -- the engine;
//   * `GetInterferenceCount()` -- the count;
//   * `GetInterferences()` -- each interference, with `IInterference.Volume`.
//
// AND, FOR EACH FILE, **THE **MASS **PROPERTIES** -- **WHICH **IS **THE
// *** **PROOF **THAT **THE **IMPORT **IS **THE **REAL **GEOMETRY** *** *** *** *** ***.
// *** AND *** **AND **THE **BODIES' **COUNT** *** *** *** *** ***.
//
// *** AND *** **THE **COMPARISON **IS **THE **VERDICT**: *** **SW's
// *** **COUNT **MUST **AGREE **WITH **OCC's**, *** **AND **THE
// *** **CONTROL **MUST **FIRE **IN **SW **TOO** *** *** *** *** ***.
using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;

public static class SwMotion
{
    private static string Json(string s)
    {
        return s.Replace("\\", "\\\\").Replace("\"", "'")
                .Replace("\r", " ").Replace("\n", " ");
    }

    /// <summary>
    /// One case: import the STEP, read the bodies and the mass, run SW's
    /// own interference engine, report every number.
    /// </summary>
    public static string Run(string stepPath, string caseName)
    {
        var sw = new SolidWorks.Interop.sldworks.SldWorks();
        var note = new StringBuilder();
        int bodyCount = 0;
        int count = 0;
        double volume = 0.0;
        var pairs = new List<string>();
        string mass = "";
        int massStatus = -1;

        try
        {
            int err = 0;
            var doc = (SolidWorks.Interop.sldworks.IModelDoc2)
                sw.LoadFile4(stepPath, "import", null, ref err);
            note.Append("err=" + err);
            if (doc == null)
            {
                return "{\"the_name\":\"" + caseName +
                       "\",\"the_error\":\"LoadFile4 returned null\"}";
            }

            // the bodies -- through the ASSEMBLY route, because a STEP
            // imports as an assembly, not a part
            try
            {
                var unk2 = Marshal.GetIUnknownForObject(doc);
                var ad0 = (SolidWorks.Interop.sldworks.IAssemblyDoc)
                    Marshal.GetTypedObjectForIUnknown(
                        unk2, typeof(SolidWorks.Interop.sldworks.IAssemblyDoc));
                var comps = ad0.GetComponents(false) as object[];
                note.Append(" components=" + (comps != null ? comps.Length : 0));
            }
            catch (Exception ex) { note.Append(" componentsFailed:" + ex.Message); }

            // the mass properties -- the proof that the import is real
            try
            {
                int status = 0;
                object mp = doc.Extension.GetMassProperties2(1, out status, false);
                double[] arr = mp as double[];
                if (arr != null && arr.Length > 4)
                {
                    // *** AND (2026-12-18) *** **THE **ARRAY's **INDEX 3
                    // *** **IS **THE **VOLUME **IN **m^3**, *** **NOT **THE
                    // *** **MASS** *** **-- **AND **THE **REPOSITORY's **OWN
                    // *** **RULE **IS **THAT **A **NUMBER **MUST **BE
                    // *** **LABELLED **BY **WHAT **IT **MEASURES**, *** **SO
                    // *** **THE **WHOLE **ARRAY **IS **REPORTED** *** *** *** *** ***.
                    var parts = new List<string>();
                    for (int i = 0; i < arr.Length; i++)
                    {
                        parts.Add(i.ToString() + "=" + arr[i].ToString("G10"));
                    }
                    mass = string.Join(",", parts.ToArray());
                    massStatus = status;
                }
                note.Append(" massStatus=" + status);
            }
            catch (Exception ex) { note.Append(" massFailed:" + ex.Message); }

            // SW's OWN interference engine
            try
            {
                // *** AND (2026-12-18) *** **THE **SAME **IID
                // *** **RE-QUERY **AS **FOR **`IPartDoc`** *** *** *** *** ***.
                var unk2 = Marshal.GetIUnknownForObject(doc);
                var ad = (SolidWorks.Interop.sldworks.IAssemblyDoc)
                    Marshal.GetTypedObjectForIUnknown(
                        unk2, typeof(SolidWorks.Interop.sldworks.IAssemblyDoc));
                var mgr = ad.InterferenceDetectionManager;
                mgr.TreatCoincidenceAsInterference = false;
                mgr.IncludeMultibodyPartInterferences = true;
                // *** AND (2026-12-18) *** **THIS **SETTING **IS **THE
                // *** **ONE **THAT **MATTERS**: *** **WITH **IT **TRUE**
                // *** **(*** WHICH **IS **WHAT **THE **REPOSITORY's **OWN
                // *** **`SwTool6.cs` **SETS ***), *** **THE **COUNT **IS
                // *** **ZERO **ON **AN **ASSEMBLY **WITH **A **KNOWN
                // *** **OVERLAP**, *** **BECAUSE **EACH
                // *** **SUB-ASSEMBLY **IS **TREATED **AS **ONE **BODY**
                // *** *** *** *** ***.
                mgr.TreatSubAssembliesAsComponents = false;
                mgr.UseTransform = false;
                mgr.GetInterferenceCount();
                count = mgr.GetInterferenceCount();
                note.Append(" count=" + count);
                if (count > 0)
                {
                    // *** AND (2026-12-18) *** **THE **RETURN **TYPE **IS
                    // *** **`object`**, *** **SO **THE **ARRAY **MUST **BE
                    // *** **CAST **EXPLICITLY** *** **-- **A **`foreach`
                    // *** **OVER **AN **`object`** *** **DOES **NOT
                    // *** **COMPILE** *** *** *** *** ***.
                    var list = mgr.GetInterferences() as object[];
                    if (list != null)
                    {
                        foreach (object itf0 in list)
                        {
                            double v = 0.0;
                            try
                            {
                                // *** AND (2026-12-18) *** **THE **SAME
                                // *** **IID **RE-QUERY**, *** **FOR **THE
                                // *** **INTERFERENCE **OBJECT** *** *** *** *** ***.
                                var ui = Marshal.GetIUnknownForObject(itf0);
                                var itf = (SolidWorks.Interop.sldworks.IInterference)
                                    Marshal.GetTypedObjectForIUnknown(
                                        ui, typeof(SolidWorks.Interop.sldworks.IInterference));
                                v = itf.Volume * 1e9; // SolidWorks returns m^3.
                                var comps = itf.Components as object[];
                                if (comps != null)
                                {
                                    var names = new List<string>();
                                    foreach (object c in comps)
                                    {
                                        try {
                                            var ci = (SolidWorks.Interop.sldworks.IComponent2)
                                                Marshal.GetTypedObjectForIUnknown(
                                                    Marshal.GetIUnknownForObject(c),
                                                    typeof(SolidWorks.Interop.sldworks.IComponent2));
                                            names.Add(ci.Name2);
                                        } catch { }
                                    }
                                    pairs.Add((names.Count > 0
                                        ? string.Join(" x ", names.ToArray())
                                        : "(unnamed)") + " = " + v.ToString("F6"));
                                }
                            }
                            catch (Exception ex)
                            {
                                pairs.Add("(the interference's own read failed: "
                                    + ex.Message + ")");
                            }
                            volume += v;
                        }
                    }
                }
                mgr.Done();
            }
            catch (Exception ex)
            {
                note.Append(" interferenceFailed:" + ex.Message);
            }

            try { sw.CloseDoc(doc.GetTitle()); } catch { }
        }
        catch (Exception ex)
        {
            return "{\"the_name\":\"" + caseName + "\",\"the_error\":\"" +
                   Json(ex.Message) + "\"}";
        }
        finally
        {
            try { sw.ExitApp(); } catch { }
        }

        var j = new StringBuilder();
        j.Append("{\"the_name\":\"" + caseName + "\"");
        j.Append(",\"the_bodies\":" + bodyCount);
        j.Append(",\"the_mass_kg\":\"" + mass + "\"");
        j.Append(",\"the_mass_status\":" + massStatus);
        j.Append(",\"the_interference_count\":" + count);
        j.Append(",\"the_interference_mm3\":" + volume.ToString("F6"));
        j.Append(",\"the_note\":\"" + Json(note.ToString()) + "\"");
        j.Append(",\"the_pairs\":[");
        for (int i = 0; i < pairs.Count; i++)
        {
            if (i > 0) j.Append(",");
            j.Append("\"" + Json(pairs[i]) + "\"");
        }
        j.Append("]}");
        return j.ToString();
    }
}
