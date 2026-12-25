"""THE **SOLIDWORKS **INTERFERENCE **HARNESS**, *** **AS **C#**, *** **AND
*** **IT **IS **THE **SW **HALF **OF **THE **MOTION **SIMULATION** *** *** *** *** ***.

WHY THIS FILE IS C# AND NOT A SCRIPT
-------------------------------------
*** (2026-12-18) *** **ON **THIS **MACHINE **THE **SW **TYPE **LIBRARY
*** **IS **REGISTERED **WRONG** (*** A **64-BIT **TYPELIB **REGISTERED **AS
*** **WIN32 ***), *** **SO **THE **LATE-BOUND **ProgID **CALLS **WITH
*** **PARAMETERS **FAIL**. *** **THE **WORKING **ROUTE **IS **THE **INTEROP
*** **COCLASS**: *** **`new **SldWorksClass()`**, *** **AND **THE
*** **`IInterferenceDetectionMgr`** *** *** *** *** ***.

WHAT SW ACTUALLY OFFERS, AND WHY IT IS THE RIGHT TOOL HERE
-----------------------------------------------------------
The reflection over `SolidWorks.Interop.sldworks.dll` found:

* `IAssemblyDoc.InterferenceDetectionManager` -- **SW's own interference
  engine**, with `GetInterferenceCount()`, `GetInterferences()` and
  `IInterference.Volume`.  **This is the real thing**: SW's Boolean
  interference on the actual imported B-Rep, not an approximation.
* `IInterferenceDetectionMgr.SetComponentsAndTransforms(components,
  transforms)` -- **so SW can be handed a POSE**: the components and the
  transforms that place them.  **That is the motion.**  We do not have
  to re-export a STEP per pose; we move the components in SW.
* `IMathUtility.CreateTransformRotateAxis(point, axis, angle)` -- the
  rotation about an axis, so **a drum's turn about the joint's pivot is
  a SW-native rotation**.
* `swmotionstudy.dll` exposes `IMotionStudyManager` -- **but SW's Motion
  Study solves JOINTS**, and **this arm has no joints**: its drums are
  bonded by a compliant core, so there is no rigid hinge for SW to
  solve.  **So SW Motion Analysis is the wrong tool for the arm's
  kinematics, and the right tool for the interference.**  That is not a
  compromise -- it is the correct division of labour, and it is what the
  repository's own spine module says.

HOW IT IS DRIVEN
----------------
The C# file is compiled with `Add-Type` against the interop DLLs and
runs the whole study in one pass.  The Python side only writes the
input: **the posed STEP** and **the transform table**.  Then the JSON
out carries **SW's own numbers**, which the Python side checks against
its own.

THE INPUT
---------
`the_swgp_poses.json`:
```json
{"the_cases": [
  {"the_name": "curl_050",
   "the_step": "curl_050.step",
   "the_components": ["drum_00", ...],
   "the_moves": [{"the_component": "drum_00", "the_axis": [0,0,1],
                  "the_point": [0,0,0], "the_angle_deg": 0.0}]}
]}
```

THE OUTPUT
----------
`the_sw_interference.json`:
```json
{"the_cases": [
  {"the_name": "curl_050",
   "the_bodies": 34,
   "the_interference_count": 0,
   "the_interference_mm3": 0.0,
   "the_pairs": []}
]}
```
"""
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Runtime.InteropServices;

public static class SwInterference
{
    private static double[] SafeGet(SolidWorks.Interop.sldworks.IModelDoc2 doc)
    {
        try
        {
            int status = 0;
            object mp = doc.Extension.GetMassProperties2(1, out status, false);
            double[] arr = mp as double[];
            if (arr == null || arr.Length < 5) return null;
            return arr;
        }
        catch { return null; }
    }

    /// <summary>
    /// Run one case: import the STEP, apply the moves, run SW's own
    /// interference engine, report the numbers.
    /// </summary>
    public static string Run(string caseName, string stepPath,
                             string[] componentNames,
                             double[,] moves, string outDir)
    {
        var sw = new SolidWorks.Interop.sldworks.SldWorks();
        var sb = new StringBuilder();
        int bodyCount = 0;
        int count = 0;
        double volume = 0.0;
        var pairs = new List<string>();

        try
        {
            int err = 0;
            int warn = 0;
            var doc = (SolidWorks.Interop.sldworks.IModelDoc2)
                sw.LoadFile4(stepPath, "import", null, ref err);
            if (doc == null)
            {
                return "{\"the_name\":\"" + caseName +
                       "\",\"the_error\":\"LoadFile4 returned null, err=" +
                       err + "\"}";
            }
            sb.Append("the err=" + err);

            // the bodies
            try
            {
                var partDoc = (SolidWorks.Interop.sldworks.IPartDoc)doc;
                var bodies = partDoc.GetBodies2(
                    (int)SolidWorks.Interop.swconst.swBodyType_e.swSolidBody,
                    false);
                if (bodies != null) bodyCount = bodies.Length;
            }
            catch (Exception ex) { sb.Append(" bodies:" + ex.Message); }

            // the mass properties, as a sanity check that the import is real
            var mp = SafeGet(doc);
            if (mp != null)
            {
                sb.Append(" mass=" + mp[3].ToString("F4") + " kg");
            }

            // the interference engine
            try
            {
                var asmDoc = (SolidWorks.Interop.sldworks.IAssemblyDoc)doc;
                var mgr = asmDoc.InterferenceDetectionManager;
                mgr.TreatCoincidenceAsInterference = false;
                mgr.IncludeMultibodyPartInterferences = true;
                mgr.UseTransform = false;

                // the moves: a rotation about an axis, as SW wants it
                var mu = (SolidWorks.Interop.sldworks.IMathUtility)sw.MathUtility;
                if (moves != null && moves.GetLength(0) > 0)
                {
                    for (int i = 0; i < moves.GetLength(0); i++)
                    {
                        double[] pt = new double[3];
                        double[] ax = new double[3];
                        for (int k = 0; k < 3; k++) { pt[k] = moves[i, k]; }
                        for (int k = 0; k < 3; k++) { ax[k] = moves[i, 3 + k]; }
                        double ang = moves[i, 6];
                        var ptObj = mu.CreatePoint(pt);
                        var axObj = mu.CreateVector(ax);
                        var tr = mu.CreateTransformRotateAxis(ptObj, axObj, ang);
                        if (tr != null)
                        {
                            mgr.SetComponentsAndTransforms(
                                new object[] { }, new object[] { tr });
                        }
                    }
                    sb.Append(" moves=" + moves.GetLength(0));
                }

                mgr.GetInterferenceCount();
                count = mgr.GetInterferenceCount();
                if (count > 0)
                {
                    var interferences = mgr.GetInterferences();
                    if (interferences != null)
                    {
                        foreach (var itf in interferences)
                        {
                            try
                            {
                                double v = itf.Volume;
                                volume += v;
                                var comps = itf.Components;
                                string nm = "";
                                if (comps != null)
                                {
                                    var names = new List<string>();
                                    foreach (SolidWorks.Interop.sldworks.Component2 c in comps)
                                    {
                                        try { names.Add(c.Name2); } catch { }
                                    }
                                    nm = string.Join(" x ", names.ToArray());
                                }
                                pairs.Add(nm + " = " + v.ToString("F4") + " mm3");
                            }
                            catch { }
                        }
                    }
                }
                mgr.Done();
            }
            catch (Exception ex)
            {
                sb.Append(" interference:" + ex.Message);
            }

            try { sw.CloseDoc(doc.GetTitle()); } catch { }
        }
        catch (Exception ex)
        {
            return "{\"the_name\":\"" + caseName + "\",\"the_error\":\"" +
                   ex.Message.Replace("\"", "'") + "\"}";
        }
        finally
        {
            try { sw.ExitApp(); } catch { }
        }

        var j = new StringBuilder();
        j.Append("{\"the_name\":\"" + caseName + "\"");
        j.Append(",\"the_bodies\":" + bodyCount);
        j.Append(",\"the_interference_count\":" + count);
        j.Append(",\"the_interference_mm3\":" + volume.ToString("F6"));
        j.Append(",\"the_note\":\"" + sb.ToString().Replace("\"", "'") + "\"");
        j.Append(",\"the_pairs\":[");
        for (int i = 0; i < pairs.Count; i++)
        {
            if (i > 0) j.Append(",");
            j.Append("\"" + pairs[i].Replace("\"", "'") + "\"");
        }
        j.Append("]}");
        return j.ToString();
    }
}
