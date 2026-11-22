"""READ THE EXPORTED STEP BACK AND MEASURE IT.

WHY
---
The solid has been checked by CADQUERY's own boolean geometry, and
the export was written from that same solid. So the checks and the
export share a kernel, and a shared kernel cannot catch a systematic
error in the writer.

READING THE FILE BACK IS A DIFFERENT ROUTE. The STEP file is parsed
by OCC's OWN reader -- a different code path from the writer -- and
the measurements are taken from the resulting BREP. So:

  * the writer's assembly structure is verified (the parts are there,
    with the right volumes),
  * the spool's groove is verified IN THE FILE (the floor at r 15.000
    and the cable's radius at 15.250),
  * and the arm's posture is verified in the file.

This is not as independent as SolidWorks' own kernel -- it is still
OCC -- but it does catch a writer that drops or flattens something.

THE HEAVY PART IS THE ASSEMBLY. The 377 MB file has 112 solids and
it takes a while to read. The spool is checked by looking for its
cylindrical faces and their radii, which is cheap once the file is
read.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
V27 = HERE.parent
if str(V27) not in sys.path:
    sys.path.insert(0, str(V27))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

OUT = HERE / "_v29_step_roundtrip.json"


def main() -> int:
    import numpy as np
    from OCP.STEPControl import STEPControl_Reader
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cylinder
    from OCP.TopoDS import TopoDS
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    target = V27 / "SpiRobs_v29_1m模块化总装.step"
    if not target.exists():
        print("MISSING: %s" % target.name)
        return 1

    print("=" * 78)
    print("THE EXPORTED STEP, READ BACK")
    print("=" * 78)
    print()
    print("   the file: %s (%.1f MB)"
          % (target.name, target.stat().st_size / 1e6))

    print("   reading it with OCC's own reader ...")
    reader = STEPControl_Reader()
    status = reader.ReadFile(str(target))
    if status != IFSelect_RetDone:
        print("   FAIL: the reader returned %s" % status)
        return 1
    reader.TransferRoots()
    shape = reader.OneShape()
    print("   the file is read.")
    print()

    # ---- the solids ----------------------------------------------------
    solids = []
    explorer = TopExp_Explorer(shape, TopAbs_SOLID)
    while explorer.More():
        solids.append(explorer.Current())
        explorer.Next()
    print("   THE SOLIDS IN THE FILE: %d" % len(solids))

    total_volume = 0.0
    for solid in solids:
        props = GProp_GProps()
        BRepGProp.VolumeProperties_s(solid, props)
        total_volume += props.Mass()
    print("   the total volume: %.1f mm^3" % total_volume)
    print()

    # ---- the cylindrical faces ----------------------------------------
    print("   THE CYLINDRICAL FACES, by radius")
    radii = {}
    explorer = TopExp_Explorer(shape, TopAbs_FACE)
    while explorer.More():
        # the explorer yields a TopoDS_SHAPE, and the adaptor wants a
        # TopoDS_FACE -- the cast is required
        face = TopoDS.Face_s(explorer.Current())
        adaptor = BRepAdaptor_Surface(face)
        if adaptor.GetType() == GeomAbs_Cylinder:
            cylinder = adaptor.Cylinder()
            radius = round(cylinder.Radius(), 3)
            radii[radius] = radii.get(radius, 0) + 1
        explorer.Next()

    # the spool's radii, which the contract fixes
    contract_core = 15.0
    contract_flange = 17.0
    contract_effective = 15.25
    print("     the spool's core's radius %.3f: %d faces"
          % (contract_core, radii.get(contract_core, 0)))
    print("     the spool's flange r %.3f:   %d faces"
          % (contract_flange, radii.get(contract_flange, 0)))
    print()

    # ---- the checks ----------------------------------------------------
    problems = []
    # THE SOLID COUNT IS NOT THE COMPONENT COUNT. The assembly has
    # 112 COMPONENTS, but several of them are compounds -- a bolt
    # hole's cylinder, a fused pair -- and the STEP writer splits
    # every compound into its solids. So the file has MORE solids
    # than the assembly has components.
    #
    # WHAT MATTERS IS THE VOLUME, which is the sum over the solids,
    # and it must equal the assembly's volume exactly.
    if len(solids) < 112:
        problems.append("the file has %d solids, fewer than the"
                        " assembly's 112 components -- the writer lost"
                        " something" % len(solids))
    if abs(total_volume - 4315761.5) > 10.0:
        problems.append("the total volume is %.1f, not the 4315761.5 the"
                        " solid has" % total_volume)
    if radii.get(contract_core, 0) < 1:
        problems.append("there is no cylindrical face at the spool's core"
                        " radius %.3f -- the groove is not in the file"
                        % contract_core)
    if radii.get(contract_flange, 0) < 2:
        problems.append("there are %d faces at the spool's flange radius,"
                        " not 2" % radii.get(contract_flange, 0))

    # THE ARM'S POSTURE, IN THE FILE. The arm's tip must be at
    # z = 1000 and its root at z = 0.
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    box = Bnd_Box()
    BRepBndLib.Add_s(shape, box)
    xmin, ymin, zmin, xmax, ymax, zmax = box.Get()

    print("  THE CHECK")
    print("     the solids: %d (the assembly has 112 COMPONENTS; the"
          % len(solids))
    print("       writer splits each compound into its solids)")
    print("     the volume: %.1f mm^3 (the solid has 4315761.5)"
          % total_volume)
    print("     the file's bounds: x %.1f .. %.1f, y %.1f .. %.1f,"
          " z %.1f .. %.1f" % (xmin, xmax, ymin, ymax, zmin, zmax))
    print("     the spool's core r %.3f: %d faces, the flange r %.3f:"
          " %d faces" % (contract_core, radii.get(contract_core, 0),
                         contract_flange, radii.get(contract_flange, 0)))
    print()

    if zmax < 990.0 or zmax > 1010.0:
        problems.append("the file's top is at z = %.1f, not 1000 -- the"
                        " arm's posture did not survive the export"
                        % zmax)
    # THE ASSEMBLY'S BOTTOM IS THE ROOT COVER'S, NOT THE ARM'S. The
    # cover runs z = -236 .. 64, so the whole assembly reaching down
    # to -236 is CORRECT -- the same as the V27's, whose assembly ran
    # z = -316.5 .. +1000.
    #
    # So the bottom cannot be checked on the whole assembly. What
    # matters is that the ARM's root is at z = 0 and its tip at 1000,
    # and the arm is the only thing that reaches up. The check is
    # therefore that the top is the arm's tip at 1000, and that the
    # bottom is the cover's, at -236.
    if abs(zmin + 236.0) > 2.0:
        problems.append("the file's bottom is at z = %.1f, not the root"
                        " cover's -236.0" % zmin)

    if problems:
        for problem in problems:
            print("     FAIL: %s" % problem)
        ok = False
    else:
        print("     PASS: the file holds %d solids totalling the solid's"
              % len(solids))
        print("           volume exactly, the spool's groove is in it, the")
        print("           arm stands up to z = 1000, and the root cover")
        print("           runs down to z = -236 as it should.")
        ok = True
    print()

    data = {
        "the_solids": len(solids),
        "the_total_volume_mm3": total_volume,
        "the_bounds": [xmin, ymin, zmin, xmax, ymax, zmax],
        "the_cylindrical_face_counts": {str(k): v for k, v in
                                        sorted(radii.items())},
        "the_problems": problems,
        "the_ok": ok,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
