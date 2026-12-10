"""THE **ARM's **FIVE **PRINT **SEGMENTS**, *** **REBUILT **UNDER **THE
**REPO's **CURRENT **LAWS** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** AND **THE **DELIVERED **FILES **WERE **EXPORTED **ON **2026-11-25**, *** **AND
*** **THE **BORE **LAW **WAS **CORRECTED **ON **12-03** *** **-- **SO **THE
*** **DELIVERED **DRUMS **CARRY **A **BORE **THE **REPO **HAS **SINCE
*** **REPLACED** *** *** *** *** ***.

*** AND **THE **CONSEQUENCE **IS **NOT **ONLY **"SOME **DRUMS **ARE
*** **SOLID"**: *** **THE **DELIVERED **BORE **SHORTENS **THE **CAVITY's
*** **AXIAL **SPAN**, *** **SO **THE **ROOT's **THREE **DRUMS **ARE **22 **TO
*** **24 **PER **CENT **HEAVIER **THAN **THE **REPO's **OWN **REBUILD**
*** *** *** *** ***.

*** AND **THE **SEGMENTATION **HAS **NOT **MOVED**: *** **THE **PLAN's **FIVE
*** **BOUNDARIES **ARE **THE **SAME **UNITS **AS **THE **DELIVERED **FILES'
*** *** *** *** ***.

| the segment | the units | the delivered |
| --- | --- | --- |
| 0 | 0 to 23 | the tip, all solid |
| 1 | 24 to 31 | all solid |
| 2 | 32 to 36 | 32 to 36 hollow |
| 3 | 37 to 39 | hollow, and 22 to 24 % heavy |
| 4 | 40 to 41 | hollow |

*** AND **THIS **SCRIPT **REBUILDS **ONLY **THE **ARM**: *** **IT **DOES
*** **NOT **TOUCH **THE **FLANGE, **THE **BASE **OR **THE **BAY**, *** **AND
*** **IT **WRITES **INTO **ITS **OWN **DIRECTORY**, *** **SO **THE
*** **DELIVERED **FILES **ARE **NOT **OVERWRITTEN** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import cadquery as cq

import v29_arm
import v29_print_segments as segments_mod
import _v29_cad as cad
import v29_joint_design_a_final as joints_mod

#: THE **DIRECTORY **THE **REBUILD **GOES **INTO** *** *** *** *** ***.
THE_OUT = HERE.parent / "_v29_hollow_rebuild"

#: THE **ROTATION **THAT **TAKES **THE **V29's **DRUMS (*** **AXIS **X,
#: *** **SECTION **YZ*** **) **INTO **THE **ASSEMBLY's **FRAME (*** **AXIS
#: *** **Z, **SECTION **XY*** **), *** **WITH **THE **ARM **STANDING **UP
#: *** **FROM **THE **FLANGE** *** *** *** *** ***.
THE_ROTATIONS = [
    (cq.Vector(1, 1, 1), cq.Vector(0, 0, 0), 120.0),
    (cq.Vector(0, 0, 1), cq.Vector(0, 0, 0), 90.0),
]


def the_arm_placed(solid):
    """THE **ROTATION **AND **THE **SHIFT **THAT **PUT **THE **ARM **IN
    *** **THE **ASSEMBLY's **FRAME** *** *** *** *** ***."""
    out = solid
    for axis, pivot, angle in THE_ROTATIONS:
        out = out.rotate(cq.Vector(*axis), cq.Vector(*pivot), angle)
    return out


def main() -> int:
    print("=" * 78)
    print("THE ARM REBUILT UNDER THE CURRENT LAWS")
    print("=" * 78)
    print("")

    THE_OUT.mkdir(parents=True, exist_ok=True)

    lay = v29_arm.solve_with_core(verbose=False)
    plan, bed_x, bed_y = segments_mod.the_segments(lay)
    joints = segments_mod.the_joints(lay, plan)

    # *** AND **WHICH **DRUMS **ARE **THE **BOUNDARY **ONES** *** *** *** *** ***.
    the_boundary_units = {}
    the_tip_units = {}
    the_joint_by_unit = {}
    for jt in joints:
        seg = [e for e in plan
               if abs(e.x_end - jt["the_x_mm"]) < 1e-6][0]
        the_boundary_units[seg.unit_last] = jt
        the_joint_by_unit[seg.unit_last] = jt
        nxt = [e for e in plan if e.index == seg.index + 1][0]
        the_tip_units[nxt.unit_first] = jt
        the_joint_by_unit[nxt.unit_first] = jt

    segments = {}
    for entry in plan:
        name = "arm_segment_%02d" % (entry.index + 1)
        solids = []
        for j in range(entry.unit_first, entry.unit_last + 1):
            if j in the_boundary_units:
                jt = the_joint_by_unit[j]
                joint = joints_mod.Joint(lay, jt, plan)
                drum, spigot = joint.the_solids()
                solids.append(drum)
            elif j in the_tip_units:
                jt = the_joint_by_unit[j]
                joint = joints_mod.Joint(lay, jt, plan)
                drum, spigot = joint.the_solids()
                solids.append(spigot)
            else:
                solids.append(cad.build_drum(lay, j))
        segments[name] = cq.Compound.makeCompound(solids)
        print("  the segment %s: the units %d to %d, %d solids"
              % (name, entry.unit_first, entry.unit_last, len(solids)))

    print("")
    print("  placing the arm in the assembly's frame ...")
    placed = {name: the_arm_placed(segments[name]) for name in segments}
    whole = cq.Compound.makeCompound(list(placed.values()))
    box = whole.BoundingBox()
    print("    the arm spans z = %.1f .. %.1f mm" % (box.zmin, box.zmax))

    # *** AND **THE **ARM **STANDS **UP **FROM **THE **FLANGE** *** *** *** *** ***.
    dz = -box.zmin
    placed = {name: solid.translate(cq.Vector(0.0, 0.0, dz))
              for name, solid in placed.items()}
    box = cq.Compound.makeCompound(list(placed.values())).BoundingBox()
    print("    the root's end is now at z = %.2f, the tip at z = %.1f mm"
          % (box.zmin, box.zmax))
    print("    the arm's span: %.1f x %.1f x %.1f mm"
          % (box.xlen, box.ylen, box.zlen))
    print("")

    print("  exporting the five 3MF's ...")
    manifest = []
    for entry in plan:
        name = "arm_segment_%02d" % (entry.index + 1)
        path = THE_OUT / ("SpiRobs_v29_打印段%d_%s.3mf" % (entry.index, name))
        cq.exporters.export(
            cq.Workplane("XY").newObject([placed[name]]),
            str(path), exportType="3MF")
        print("    written: %s  (%.2f MB)"
              % (path.name, path.stat().st_size / 1e6))
        manifest.append({"the_segment": path.name,
                         "the_units": [entry.unit_first, entry.unit_last]})

    (THE_OUT / "_rebuild_manifest.json").write_text(
        json.dumps({"the_segments": manifest}, indent=1, ensure_ascii=False),
        encoding="utf-8")
    print("")
    print("  WROTE %d segments into %s" % (len(manifest), THE_OUT.name))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
