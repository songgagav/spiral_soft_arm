"""THE M3508's MOUNTING PROBLEM, MEASURED WITH REAL BOOLEANS.

THE TWO CLAIMS BEING TESTED
---------------------------
**CLAIM 1 (AXIAL):** The M3508 is 98.40 mm long and the M2006 is
64.8 mm. The V27's motor output tip is at z = -37.2 (the floor of
the bevel pod, whose z band is -38 .. 36). So:

    the M2006's back is at z = -102.0, on the drive plate (z -108..-98)
    the M3508's back is at z = -135.6, **27.6 mm BELOW the plate**

and it CANNOT stand on the plate, because that would put its output
tip at z = -9.6, **inside the fixed top plate** (z -8 .. 8).

**CLAIM 2 (RADIAL):** The M3508's casing (r = 21.0) needs a wall
whose inner face is at r >= 134.76. The chamber's is at 128.0.

THE OBSTACLE SET, AND WHY IT IS BUILT THIS WAY
-----------------------------------------------
Everything is taken from **the machine's own assembly STEP** -- one
file, everything in place, the arm and the root flange included.

*** AND THE M2006's OWN INSTALLATION IS EXCLUDED. *** It is not one
solid but seven: the motor bodies (22771.83 mm3 each), the mount
tabs (128.0 mm3 each), the cross pins (98.52 and 226.2 mm3 each).
The tabs and the pins OVERLAP the motor's body **by design** -- they
are the fasteners that hold the motor down and stop it turning. So
an obstacle set that keeps them makes the *existing, working* M2006
"collide" with the machine, which proves nothing, and one that keeps
the motor itself makes every M3508 placement collide with the motor
that is being taken out.

THE CONTROLS, WHICH ARE THE POINT
----------------------------------
  C1. THE REAL M2006, TAKEN FROM THE ASSEMBLY, MUST BE CLEAR of
      everything else. If it is not, the test is broken and every
      number below is meaningless.
  C2. A KNOWN-BAD M3508 PLACEMENT MUST BE CAUGHT: the M3508
      standing on the drive plate (its tip inside the top plate)
      MUST show a hit.

Run:  python.exe -X utf8 v29_m3508_mounting.py
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import cadquery as cq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "_v29_m3508_mounting.json"

ASSEMBLY = ROOT / "SpiRobs_v27_1m模块化总装.step"
M3508 = (ROOT.parent / "electronics_enclosure_v18" / "references"
         / "official" / "DJI_M3508_P19_official.stp")

MOTOR_R = math.hypot(110.0, 29.0)
MOTOR_AZ = -14.7692
MOTOR_TIP_Z = -37.2
M2006_LENGTH = 64.8
M3508_LENGTH = 98.40
M3508_AXIS = (-1.789, 18.268)
M3508_Z_MIN, M3508_Z_MAX = 15.34, 113.74

#: the volumes of the M2006's own installation, which the swap removes
M2006_VOLUMES = (22771.83, 98.52, 128.0, 226.2)


def the_placed_m3508(rot_deg, tip_z):
    """The official M3508, its output tip at `tip_z`, at the machine's
    motor position. The STEP's HIGH z is the output end (the casing
    runs z 15.34..58.74 and the mounting flange z 69.74..113.74;
    the repo's own v23 assembly places it the same way round)."""
    dz = tip_z - M3508_Z_MAX
    a = math.radians(MOTOR_AZ)
    out = []
    for s in cq.importers.importStep(str(M3508)).solids().vals():
        t = s.translate((-M3508_AXIS[0], -M3508_AXIS[1], 0.0))
        t = t.translate((0, 0, dz))
        t = t.rotate((0, 0, 0), (0, 0, 1), rot_deg)
        out.append(t.translate((MOTOR_R * math.cos(a),
                                MOTOR_R * math.sin(a), 0.0)))
    return out


def the_obstacles():
    """The assembly, minus the M2006's own installation."""
    out = []
    for i, s in enumerate(cq.importers.importStep(str(ASSEMBLY)).solids().vals()):
        v = s.Volume()
        if any(abs(v - mv) < 1.0 for mv in M2006_VOLUMES):
            continue
        out.append((i, s))
    return out


def the_hits(shapes, obstacles):
    hits = []
    total = 0.0
    for i, ms in enumerate(shapes):
        mb = ms.BoundingBox()
        for j, ob in obstacles:
            obb = ob.BoundingBox()
            if (mb.xmax < obb.xmin or mb.xmin > obb.xmax
                    or mb.ymax < obb.ymin or mb.ymin > obb.ymax
                    or mb.zmax < obb.zmin or mb.zmin > obb.zmax):
                continue
            try:
                v = ms.intersect(ob).Volume()
            except Exception:
                continue
            if v > 0.01:
                hits.append({"the_motor_solid": i,
                             "the_obstacle_solid": j,
                             "the_volume_mm3": round(v, 3)})
                total += v
    return hits, total


def main() -> int:
    t0 = time.time()
    print("=" * 78)
    print("THE M3508's MOUNTING PROBLEM, MEASURED WITH REAL BOOLEANS")
    print("=" * 78)

    assembly = cq.importers.importStep(str(ASSEMBLY)).solids().vals()
    obstacles = the_obstacles()
    print("  the assembly: %d solids, %d of them after the M2006's own "
          "installation is removed" % (len(assembly), len(obstacles)))

    # ---- C1: THE REAL M2006 MUST BE CLEAR --------------------------
    print()
    print("  CONTROL 1: the REAL M2006 from the assembly")
    m2006 = [s for s in assembly
             if abs(s.Volume() - 22771.83) < 1.0]
    print("     the M2006 solids found: %d" % len(m2006))
    h2006, t2006 = the_hits(m2006, obstacles)
    print("     the M2006's hit volume: %.3f mm3  (%d hits)"
          % (t2006, len(h2006)))
    for h in h2006[:6]:
        print("        %s" % h)
    c1 = t2006 < 0.01
    print("     CONTROL 1 %s" % ("PASSES" if c1 else "*** FAILS ***"))

    # ---- C2: A KNOWN-BAD PLACEMENT MUST BE CAUGHT -------------------
    print()
    print("  CONTROL 2: the M3508 standing on the drive plate")
    # its back on the plate's top face, z = -98
    on_plate = the_placed_m3508(0.0, -98.0 + M3508_LENGTH)
    hp, tp = the_hits(on_plate, obstacles)
    print("     the M3508 on the plate hits %.1f mm3 of the machine"
          % tp)
    for h in hp[:8]:
        print("        %s" % h)
    c2 = tp > 0.01
    print("     CONTROL 2 %s" % ("PASSES" if c2 else "*** FAILS ***"))

    # ---- CLAIM 1: THE HANG-DOWN PLACEMENT ---------------------------
    print()
    print("  CLAIM 1 (AXIAL): the M3508 with its output tip at z %.1f"
          % MOTOR_TIP_Z)
    back_z = MOTOR_TIP_Z - M3508_LENGTH
    print("     the M3508's back would be at z %.2f" % back_z)
    print("     the drive plate's bottom is at z -108.0")
    print("     so it hangs %.1f mm below the plate, into the canister"
          % abs(back_z + 108.0))
    best = None
    for rot in range(0, 360, 15):
        placed = the_placed_m3508(rot, MOTOR_TIP_Z)
        h, t = the_hits(placed, obstacles)
        if best is None or t < best[1]:
            best = (rot, t, h)
    print("     the best rotation: %d deg, with %.1f mm3 of hits"
          % (best[0], best[1]))
    for h in best[2][:14]:
        print("        %s" % h)

    # ---- CLAIM 2: THE RADIAL WALL ----------------------------------
    print()
    print("  CLAIM 2 (RADIAL): the wall's inner face")
    radial = []
    for inner in (128.0, 134.76, 136.76, 138.0, 140.0, 145.0):
        w = (cq.Solid.makeCylinder(inner + 4.0, 102.0,
                                   cq.Vector(0, 0, -110.0))
             .cut(cq.Solid.makeCylinder(inner, 102.0,
                                        cq.Vector(0, 0, -110.0))))
        worst = None
        for rot in range(0, 360, 15):
            placed = the_placed_m3508(rot, MOTOR_TIP_Z)
            t = 0.0
            for ms in placed:
                try:
                    t += ms.intersect(w).Volume()
                except Exception:
                    pass
            if worst is None or t < worst[1]:
                worst = (rot, t)
        print("     the wall's inner face at r %6.2f: the best rotation "
              "(%3d deg) hits %9.1f mm3" % (inner, worst[0], worst[1]))
        radial.append({"the_inner_r": inner,
                       "the_best_rotation_deg": worst[0],
                       "the_hit_mm3": worst[1]})

    OUT.write_text(json.dumps({
        "the_control_m2006_clear": c1,
        "the_control_m2006_hit_mm3": t2006,
        "the_control_on_plate_caught": c2,
        "the_on_plate_hit_mm3": tp,
        "the_hangdown_back_z": back_z,
        "the_hangdown_best_rotation_deg": best[0],
        "the_hangdown_best_hit_mm3": best[1],
        "the_hangdown_best_hits": best[2],
        "the_radial": radial,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print("  written: %s   (%.1f s)" % (OUT.name, time.time() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
