"""KEEPING THE M3508: THE CANDIDATE LAYOUT, MEASURED.

WHAT THE OFFICIAL STEP ACTUALLY SAYS (all measured, not assumed)
---------------------------------------------------------------
    the M3508's CASING (r = 21) spans z 15.34 .. 86.44  -> 71.10 mm
    its OUTPUT SHAFT (Ø10) spans z 88.44 .. 113.74    -> 25.30 mm
    its MOUNTING FACE (the Ø42 top face, 4x M4 tapped on a
      Ø35 bolt circle) is at z = 86.44, i.e. AT THE OUTPUT END

    the M2006's casing (r = 12.2) spans 47.80 mm
    its output shaft (Ø6) spans 17.00 mm
    and ITS mounting face is at its BACK (it sits on the plate)

*** SO THE TWO MOTORS MOUNT ON OPPOSITE FACES. *** The M3508 can
only be bolted to a bracket that is ABOVE it -- the 4x M4 screws
enter from the bracket side, and the Ø42 body hangs 71.10 mm below
the bracket while the shaft points 27.30 mm above it.

*** AND THE CASING IS NOT THE PROBLEM. *** The M3508's casing is
71.10 mm against the M2006's 47.80 mm, but the M3508's shaft is
25.30 against 17.00. **The M3508's body hangs 71.10 mm below its
mounting face, and the machine has exactly the room for it.**

THE CANDIDATE
-------------
Keep the gear train where it is (the motor's shaft tip at z -37.2),
so:

    the mounting face  F = -37.2 - 27.30 = -64.50
    the body hangs to   -64.50 - 71.10 = -135.60
    the drive plate becomes the BRACKET, at z -64.50 .. -54.50
    the input shaft's socket grows to take the Ø10 shaft

This script MEASURES that candidate against the machine's own
assembly STEP, with the M2006's installation and the old drive
plate removed (they are what the swap replaces).

THE CONTROLS
------------
  C1. THE M2006, IN PLACE, MUST BE CLEAR of everything else. If it
      is not, the obstacle set is contaminated.
  C2. THE CANDIDATE M3508, PLACED WHERE THE M2006'S CASING WAS
      (i.e. with its body at z -102 .. -31, which is where a motor
      body must NOT be, because the drive plate is there), MUST BE
      CAUGHT. A test that cannot fail proves nothing.
  C3. The candidate must be hit-free. If it is not, the script says
      exactly what it hits.

Run:  python.exe -X utf8 v29_m3508_keep_layout.py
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
OUT = HERE / "_v29_m3508_keep_layout.json"

ASSEMBLY = ROOT / "SpiRobs_v27_1m模块化总装.step"
M3508 = (ROOT.parent / "electronics_enclosure_v18" / "references"
         / "official" / "DJI_M3508_P19_official.stp")

MOTOR_R = math.hypot(110.0, 29.0)
MOTOR_AZ = (-14.7692, 105.2308, 225.2308)
M3508_AXIS = (-1.789, 18.268)

#: the M3508's measured features, in the STEP's own frame
M3508_FACE_Z = 86.44        # the Ø42 mounting face
M3508_TIP_Z = 113.74        # the shaft tip
M3508_BACK_Z = 15.34        # the back of the body
M3508_SHAFT_FACE_Z = 88.44  # where the shaft leaves the housing

COND = (4, 5, 6)            # the three conductors
CASE = (7, 12, 17)          # the casing

#: the M2006's own installation, which the swap removes
M2006_VOLUMES = (22771.83, 98.52, 128.0, 226.2)

#: the OLD drive plate, which becomes the new bracket
OLD_PLATE_VOLUME = 132707.1


def the_motor_solids():
    return cq.importers.importStep(str(M3508)).solids().vals()


def the_placed(rot_deg, az_deg, tip_z):
    """The official M3508, output up, its shaft tip at `tip_z`."""
    dz = tip_z - M3508_TIP_Z
    a = math.radians(az_deg)
    out = []
    for s in the_motor_solids():
        t = s.translate((-M3508_AXIS[0], -M3508_AXIS[1], 0.0))
        t = t.translate((0, 0, dz))
        t = t.rotate((0, 0, 0), (0, 0, 1), rot_deg)
        out.append(t.translate((MOTOR_R * math.cos(a),
                                MOTOR_R * math.sin(a), 0.0)))
    return out


def the_obstacles(assembly):
    """The assembly, minus the M2006's installation and the OLD
    drive plate (which the candidate replaces)."""
    out = []
    for i, s in enumerate(assembly):
        v = s.Volume()
        if any(abs(v - mv) < 1.0 for mv in M2006_VOLUMES):
            continue
        if abs(v - OLD_PLATE_VOLUME) < 1.0:
            continue
        out.append((i, s))
    return out


def the_hits(shapes, obstacles):
    hits = {}
    total = 0.0
    for i, ms in enumerate(shapes):
        mb = ms.BoundingBox()
        for j, ob in obstacles:
            bb = ob.BoundingBox()
            if (mb.xmax < bb.xmin or mb.xmin > bb.xmax
                    or mb.ymax < bb.ymin or mb.ymin > bb.ymax
                    or mb.zmax < bb.zmin or mb.zmin > bb.zmax):
                continue
            try:
                v = ms.intersect(ob).Volume()
            except Exception:
                continue
            if v > 0.01:
                hits.setdefault(i, []).append((j, round(v, 2)))
                total += v
    return hits, total


def the_new_bracket(az_deg, face_z):
    """The drive plate, moved UP to become the motor's bracket: a
    hexagonal plate, z face_z .. face_z + 10, with a Ø18 hole at
    each motor for the input shaft's sleeve."""
    plate = cq.Workplane("XY").polygon(6, 2.0 * 127.0).extrude(10.0).val()
    plate = plate.translate((0, 0, face_z))
    for az in MOTOR_AZ:
        a = math.radians(az)
        hole = cq.Solid.makeCylinder(
            18.0, 14.0, cq.Vector(MOTOR_R * math.cos(a),
                                   MOTOR_R * math.sin(a), face_z - 2.0))
        plate = plate.cut(hole).clean()
    return plate


def main() -> int:
    t0 = time.time()
    print("=" * 78)
    print("KEEPING THE M3508: THE CANDIDATE LAYOUT, MEASURED")
    print("=" * 78)
    print("  the M3508's mounting face (the Ø42 top face) is at the")
    print("  OUTPUT END of the motor: the body hangs below it.")
    print("     the mounting face .. the shaft tip = %.2f mm"
          % (M3508_TIP_Z - M3508_FACE_Z))
    print("     the mounting face .. the body's back = %.2f mm"
          % (M3508_FACE_Z - M3508_BACK_Z))
    print("  the M2006's casing is 47.80 mm and its shaft 17.00 mm,")
    print("  and its mounting face is at its BACK.")

    assembly = cq.importers.importStep(str(ASSEMBLY)).solids().vals()
    obstacles = the_obstacles(assembly)
    print("  the assembly: %d solids, %d after the M2006's installation"
          % (len(assembly), len(obstacles)))
    print("  and the old drive plate are removed")

    # ---- C1: THE M2006 IN PLACE MUST BE CLEAR ----------------------
    m2006 = [s for s in assembly
             if abs(s.Volume() - 22771.83) < 1.0]
    clean_obstacles = [(i, s) for i, s in enumerate(assembly)
                       if not any(abs(s.Volume() - mv) < 1.0
                                  for mv in M2006_VOLUMES)]
    h, t = the_hits(m2006, clean_obstacles)
    c1 = t < 0.01
    print()
    print("  CONTROL 1: the M2006 in place must be clear -> %s (%.3f mm3)"
          % ("PASSES" if c1 else "*** FAILS ***", t))

    # ---- C2: A KNOWN-BAD PLACEMENT MUST BE CAUGHT ------------------
    # the M2006's casing band, with the motor's body there
    bad = the_placed(0.0, MOTOR_AZ[0], -102.0 + 25.30 + 71.10)
    hb, tb = the_hits(bad, obstacles)
    c2 = tb > 0.01
    print("  CONTROL 2: the motor's body in the M2006's band must be "
          "caught -> %s (%.1f mm3)"
          % ("PASSES" if c2 else "*** FAILS ***", tb))

    # ---- THE CANDIDATE ----------------------------------------------
    rows = []
    print()
    print("  THE CANDIDATE: the shaft tip at z -37.2, so the mounting")
    print("  face is at z %.2f and the body's back at z %.2f"
          % (-37.2 - (M3508_TIP_Z - M3508_FACE_Z),
             -37.2 - (M3508_TIP_Z - M3508_FACE_Z)
             - (M3508_FACE_Z - M3508_BACK_Z)))
    for rot in range(0, 360, 15):
        placed = the_placed(rot, MOTOR_AZ[0], -37.2)
        hits, total = the_hits(placed, obstacles)
        cond = sum(sum(v for _, v in hits.get(i, [])) for i in COND)
        case = sum(sum(v for _, v in hits.get(i, [])) for i in CASE)
        other = sum(sum(v for _, v in hs) for i, hs in hits.items()
                    if i not in COND + CASE)
        rows.append({"the_rotation_deg": rot,
                     "the_conductor_mm3": round(cond, 1),
                     "the_casing_mm3": round(case, 1),
                     "the_other_mm3": round(other, 1),
                     "the_total_mm3": round(total, 1),
                     "the_hits": {str(k): v for k, v in hits.items()}})
        print("     rot %3d: the conductors %8.1f  the casing %9.1f  "
              "the other %8.1f" % (rot, cond, case, other))
    best = min(rows, key=lambda r: r["the_total_mm3"])
    print("     the best rotation: %d deg, %.1f mm3 in total"
          % (best["the_rotation_deg"], best["the_total_mm3"]))
    for i, hs in sorted(best["the_hits"].items()):
        print("        the motor's solid %3s: %s" % (i, hs))

    # ---- the new bracket -------------------------------------------
    print()
    print("  THE NEW BRACKET (the drive plate, moved up to z -64.5)")
    bracket = the_new_bracket(MOTOR_AZ[0], -64.5)
    hb, tb = the_hits([bracket], obstacles)
    print("     it hits %.1f mm3 of the machine" % tb)
    for j, v in sorted(hb.items(), key=lambda kv: -kv[1][1])[:10]:
        print("        the obstacle %3d: %s" % (j, v))

    # ---- the radial requirement ------------------------------------
    print()
    print("  THE RADIAL REQUIREMENT (the casing's outer edge)")
    for rot in (best["the_rotation_deg"],):
        placed = the_placed(rot, MOTOR_AZ[0], -37.2)
        rmax = 0.0
        for ms in placed:
            b = ms.BoundingBox()
            for xx, yy in ((b.xmin, b.ymin), (b.xmax, b.ymin),
                           (b.xmin, b.ymax), (b.xmax, b.ymax)):
                rmax = max(rmax, math.hypot(xx, yy))
        print("     the motor's outermost corner is at r %.3f" % rmax)
        print("     the chamber's inner face is at r 128.000")
        print("     so the wall must grow by %.3f mm"
              % (rmax - 128.0))

    c3 = best["the_total_mm3"] < 0.01
    print()
    print("  CONTROL 3: the candidate must be hit-free -> %s"
          % ("PASSES" if c3 else "*** FAILS ***"))

    OUT.write_text(json.dumps({
        "the_control_1_m2006_clear": c1,
        "the_control_1_hit_mm3": round(t, 3),
        "the_control_2_bad_caught": c2,
        "the_control_2_hit_mm3": round(tb, 1),
        "the_candidate": rows,
        "the_best": best,
        "the_bracket_hit_mm3": round(tb, 1),
        "the_control_3_candidate_clear": c3,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print("  written: %s   (%.1f s)" % (OUT.name, time.time() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
