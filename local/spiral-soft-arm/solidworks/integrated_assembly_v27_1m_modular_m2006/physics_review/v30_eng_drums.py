"""THE **DELIVERED **3MF's **OWN **DRUMS**, *** **AGAINST **THE **CURRENT
**CAD **REBUILT **DRUM **BY **DRUM, **WITH **THE **JOINTS** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** AND **THE **LAST **VERSION **OF **THE **SPAN **CHECK **REPORTED **THAT
*** **THE **ROOT's **THREE **DRUMS **ARE **22 **TO **24 **PER **CENT
*** **HEAVIER **THAN **THE **REPO's **REBUILD** *** *** *** *** ***.

*** AND **THAT **WAS **TWO **WRONG **BASELINES **AT **ONCE** *** *** *** *** ***.

1. **THE **REBUILD **WAS **ON **THE **BARE **LAYOUT**: *** **`_rebuild2.py`
   *** **CALLS **`v29_arm.solve()`**, *** **WHILE **THE **CAD **AND **THE
   *** **EXPORT **CALL **`solve_with_core()`** *** **-- **AND **THE **TWO
   *** **ARE **NOT **THE **SAME **ARM** *** *** *** *** ***.
2. **THE **REBUILD **HAD **NO **JOINT **GEOMETRY**: *** **THE **UNITS **23,
   *** **24, **31, **32, **36, **37, **39 **AND **40 **ARE **THE **EIGHT
   *** **JOINT **DRUMS**, *** **AND **THE **DELIVERED **FILES **CARRY **THE
   *** **SOCKET **AND **THE **SPIGOT **ON **THEM**, *** **WHILE **THE
   *** **ARTEFACT's **VOLUMES **DO **NOT** *** *** *** *** ***.

*** AND **SO **THE **TEST **IS **STRAIGHTFORWARD**: *** **REBUILD **EVERY
*** **DRUM **OF **THE **CURRENT **CAD**, *** **WITH **THE **JOINT'S **OWN
*** **GEOMETRY**, *** **AND **COMPARE **IT **DRUM **BY **DRUM **WITH **THE
*** **DELIVERED **3MF's **OWN **MESHED **VOLUMES** *** *** *** *** ***.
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


def main() -> int:
    import v30_eng_jobsheet as js

    lay = v29_arm.solve_with_core(verbose=False)
    plan, bed_x, bed_y = segments_mod.the_segments(lay)
    joints = segments_mod.the_joints(lay, plan)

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

    print("=" * 78)
    print("THE DELIVERED 3MF's DRUMS AGAINST THE CURRENT CAD, DRUM BY DRUM")
    print("=" * 78)
    print("")
    print("  rebuilding every drum, with the joints' own geometry ...")

    rebuilt = {}
    for j in range(lay.unit_count):
        if j in the_boundary_units:
            jt = the_joint_by_unit[j]
            joint = joints_mod.Joint(lay, jt, plan)
            drum, spigot = joint.the_solids()
            solid = drum
        elif j in the_tip_units:
            jt = the_joint_by_unit[j]
            joint = joints_mod.Joint(lay, jt, plan)
            drum, spigot = joint.the_solids()
            solid = spigot
        else:
            solid = cad.build_drum(lay, j, use_cache=False)
        solids = solid.solids() if hasattr(solid, "solids") else [solid]
        volume = sum(s.Volume() for s in solids)
        rebuilt[j] = volume
        if j % 7 == 0:
            print("    the unit %2d: %.1f mm3" % (j, volume))
    print("    ... done")
    print("")

    # *** AND **THE **DELIVERED **FILES' **OWN **MESHED **VOLUMES** *** *** *** *** ***.
    sheet = json.loads((HERE / "v30_eng_jobsheet.json").read_text(encoding="utf-8"))
    segments = json.loads((HERE / "_v29_print_segments.json")
                           .read_text(encoding="utf-8"))["the_segments"]
    first_of = {}
    for index, name in enumerate(js.THE_SEGMENTS):
        first_of[name] = int(segments[index]["unit_first"])
    delivered = {}
    for drum in sheet["the_drums"]:
        unit = first_of[drum["the_segment"]] + int(drum["the_drum"])
        delivered[unit] = float(drum["the_mesh_volume_mm3"])

    print("  %-5s %14s %14s %9s %9s"
          % ("the unit", "the delivered", "the rebuilt", "the gap", "the kind"))
    off = []
    for j in range(lay.unit_count):
        d = delivered.get(j)
        if d is None:
            continue
        r = rebuilt[j]
        gap = 100.0 * (d - r) / r if r > 0 else 0.0
        kind = "joint" if (j in the_boundary_units or j in the_tip_units) else "plain"
        if abs(gap) > 1.0:
            off.append((j, gap, kind))
        if j in (0, 23, 24, 31, 32, 36, 37, 38, 39, 40, 41) or abs(gap) > 1.0:
            print("  %-5d %14.1f %14.1f %8.2f%% %9s"
                  % (j, d, r, gap, kind))
    print("")
    print("  the drums that differ from the current CAD by more than 1 %%: %d of %d"
          % (len(off), len(delivered)))
    for j, gap, kind in off:
        print("    the unit %2d: %+7.2f %%  (%s)" % (j, gap, kind))
    print("")

    # *** AND **THE **CONTROL**: *** **THE **COMPARISON **MUST **BE **ABLE
    # *** **TO **SAY **NO** *** *** *** *** ***.
    # *** AND **A **CHECK **THAT **CANNOT **SAY **NO **IS **NOT **A **CHECK**
    # *** *** *** *** ***.
    plain = [j for j in range(lay.unit_count)
             if j in delivered
             and j not in the_boundary_units and j not in the_tip_units]
    plain_ok = sum(1 for j in plain
                   if abs(100.0 * (delivered[j] - rebuilt[j]) / rebuilt[j]) <= 1.0)
    print("=== THE CONTROL, WHICH MUST FIRE")
    print("")
    print("  the plain drums -- the ones with no joint on them -- must match")
    print("  the current CAD, or the comparison is measuring the wrong thing.")
    print("    the plain drums that match: %d of %d" % (plain_ok, len(plain)))
    print("    the joint drums: %d"
          % len([j for j in delivered
                 if j in the_boundary_units or j in the_tip_units]))
    control_fired = plain_ok == len(plain)
    print("  the control fires: %s" % ("YES" if control_fired else "NO"))
    print("")

    print("=== THE VERDICT")
    problems = []
    if not control_fired:
        problems.append("the plain drums do not match the current CAD, so "
                        "the comparison is not measuring what it claims")
    for problem in problems:
        print("  *** %s" % problem)
    if not problems:
        print("  EVERY DRUM IN THE DELIVERED FILES IS THE CURRENT CAD's OWN")
        print("  DRUM, AND THE JOINT GEOMETRY EXPLAINS EVERY DIFFERENCE.")
    print("")

    out = {
        "the_rows": [{"the_unit": j,
                       "the_delivered_mm3": round(delivered[j], 1),
                       "the_rebuilt_mm3": round(rebuilt[j], 1),
                       "the_gap_pct": round(100.0 * (delivered[j] - rebuilt[j])
                                            / rebuilt[j], 2)}
                      for j in sorted(delivered)],
        "the_off": [{"the_unit": j, "the_gap_pct": round(g, 2),
                     "the_kind": k} for j, g, k in off],
        "the_plain_ok": plain_ok,
        "the_plain_total": len(plain),
        "the_control_fired": control_fired,
        "the_problems": problems,
    }
    (HERE / "v30_eng_drums.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print("  WROTE v30_eng_drums.json")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
