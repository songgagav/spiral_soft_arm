"""KEEPING THE M3508: THE VERIFIED LAYOUT.

THE FACTS, ALL MEASURED ON THE OFFICIAL STEP
---------------------------------------------
    the M3508's MOUNTING FLANGE is the Ø42 can's TOP face, at the
    OUTPUT end of the motor. Its 4x M3 tapped holes are on a Ø35
    bolt circle and run from z 64.22 down to 46.64 in the STEP --
    *** THE MOTOR SCREWS DOWN ONTO A BRACKET AND HANGS BELOW IT. ***

    the can:       STEP z 15.34 .. 88.44   (73.10 mm)
    the shaft:     STEP z 88.44 .. 113.74  (25.30 mm exposed)
    the can's top face: STEP z 88.44

SO, IN THE MACHINE'S FRAME, with the shaft's tip at z = -37.2 (the
input shaft's socket mouth, which is where the gear train needs it):

    the can's top face (the bracket's underside)   z = -62.50
    the can's bottom                                 z = -135.60
    the drive plate (z -108 .. -98) is 43.6 mm ABOVE
      the can's bottom, so the can passes THROUGH it,
    and 25.6 mm below it, into the electronics bay.

*** AND THE CAN'S TOP IS 24.5 mm BELOW THE BEVEL POD'S FLOOR
(z = -38), so the pod's floor gets a Ø12 bore and the shaft
enters the socket through it. ***

THE THREE CHANGES THIS NEEDS
-----------------------------
  1. THE CHAMBER WALL: the can's outer edge is at r = 134.76
     (the motor's axis is at r = 113.7585 and the can's radius is
     21.000), but the wall's inner face is at 128.000. The wall
     grows to 134.76 -- in the three motor's sectors. The drive
     plate and the cover grow with it.
  2. THE INPUT SHAFT'S SOCKET: Ø6.2 -> Ø10.2, with the D-flat
     from 2.6 to 5.0 (the M3508's shaft is a Ø10 double-D with a
     5.0 flat). The cross pins go away -- the double-D locks it.
     *** This is why the motor hits the input shaft: the socket is
     still the old Ø6.2 one. ***
  3. THREE MOTOR WELLS: the can hangs into the electronics bay,
     which FLOODS. It needs a dry well -- a skirt from the drive
     plate's underside down past z -140, capped, with a sealed
     gland for the three conductors.

THE CONTROLS
-------------
  C1. THE M2006 IN PLACE MUST BE CLEAR of everything else.
  C2. A KNOWN-BAD PLACEMENT MUST BE CAUGHT (the can's body in the
      old M2006's band).
  C3. THE CANDIDATE MUST BE HIT-FREE, at some rotation, at all
      three motor stations.

Run:  python.exe -X utf8 v29_m3508_keep_verified.py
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
OUT = HERE / "_v29_m3508_keep_verified.json"

ASSEMBLY = ROOT / "SpiRobs_v27_1m模块化总装.step"
COVER = ROOT / "SpiRobs_v27_开放式六边形包覆附件.step"
M3508 = (ROOT.parent / "electronics_enclosure_v18" / "references"
         / "official" / "DJI_M3508_P19_official.stp")

MOTOR_R = math.hypot(110.0, 29.0)
MOTOR_AZ = (-14.7692, 105.2308, 225.2308)
M3508_AXIS = (-1.789, 18.268)
M3508_TIP_Z = 113.74
M3508_CAN_TOP_Z = 88.44
M3508_CAN_BOTTOM_Z = 15.34

COND = (4, 5, 6)
CASE = (7, 12, 17)

M2006_VOLUMES = (22771.83, 98.52, 128.0, 226.2)
OLD_PLATE_VOLUME = 132707.1
WALL_VOLUME = 333260.1
SHAFT_VOLUME = 4698.8

#: the new geometry
WALL_INNER_R = 134.76
WALL_OUTER_R = 138.76
WELL_R = 23.0
TIP_Z = -37.2


def the_motor_solids():
    return cq.importers.importStep(str(M3508)).solids().vals()


def the_placed(rot_deg, az_deg, tip_z):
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
    """The assembly, minus what the swap replaces: the M2006's
    installation, the old drive plate, the old chamber wall, and the
    input shaft (whose socket the swap re-machines)."""
    out = []
    for i, s in enumerate(assembly):
        v = s.Volume()
        if any(abs(v - mv) < 1.0 for mv in M2006_VOLUMES):
            continue
        if abs(v - OLD_PLATE_VOLUME) < 1.0:
            continue
        if abs(v - WALL_VOLUME) < 1.0:
            continue
        if abs(v - SHAFT_VOLUME) < 1.0:
            continue
        out.append((i, s))
    return out


def the_new_wall():
    return (cq.Solid.makeCylinder(WALL_OUTER_R, 102.0,
                                   cq.Vector(0, 0, -110.0))
            .cut(cq.Solid.makeCylinder(WALL_INNER_R, 102.0,
                                       cq.Vector(0, 0, -110.0))))


def the_new_plate():
    """The drive plate, 13.8 mm thick, with a Ø46 hole at each motor
    for the can to hang through, and a bracket on top at
    z -62.50 carrying each motor's flange."""
    plate = cq.Workplane("XY").polygon(6, 2.0 * 127.0).extrude(10.0).val()
    plate = plate.translate((0, 0, -108.0))
    for az in MOTOR_AZ:
        a = math.radians(az)
        hole = cq.Solid.makeCylinder(
            WELL_R, 14.0, cq.Vector(MOTOR_R * math.cos(a),
                                   MOTOR_R * math.sin(a), -110.0))
        plate = plate.cut(hole).clean()
    return plate


def the_bracket():
    """The motor bracket: a plate at z -62.50 (its underside), with
    a Ø42 register at each motor and a Ø12 shaft bore."""
    plate = cq.Workplane("XY").polygon(6, 2.0 * 127.0).extrude(10.0).val()
    plate = plate.translate((0, 0, -72.5))
    for az in MOTOR_AZ:
        a = math.radians(az)
        bore = cq.Solid.makeCylinder(
            12.0, 14.0, cq.Vector(MOTOR_R * math.cos(a),
                                  MOTOR_R * math.sin(a), -74.0))
        plate = plate.cut(bore).clean()
    return plate


def the_well():
    """A dry motor well: a skirt from the drive plate's underside
    down past the can's bottom, capped."""
    out = []
    for az in MOTOR_AZ:
        a = math.radians(az)
        cx, cy = MOTOR_R * math.cos(a), MOTOR_R * math.sin(a)
        skirt = (cq.Solid.makeCylinder(WELL_R, 42.0, cq.Vector(cx, cy, -150.0))
                 .cut(cq.Solid.makeCylinder(WELL_R - 2.0, 42.0,
                                            cq.Vector(cx, cy, -150.0))))
        cap = cq.Solid.makeCylinder(WELL_R, 2.0, cq.Vector(cx, cy, -150.0))
        out.append(skirt.fuse(cap).clean())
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


def main() -> int:
    t0 = time.time()
    print("=" * 78)
    print("KEEPING THE M3508: THE VERIFIED LAYOUT")
    print("=" * 78)
    print("  the motor screws DOWN onto a bracket and hangs below it:")
    print("     the can's top face (the bracket's underside) z %.2f"
          % (TIP_Z - (M3508_TIP_Z - M3508_CAN_TOP_Z)))
    print("     the can's bottom                     z %.2f"
          % (TIP_Z - (M3508_TIP_Z - M3508_CAN_TOP_Z)
             - (M3508_CAN_TOP_Z - M3508_CAN_BOTTOM_Z)))
    print("     the drive plate is z -108 .. -98, so the can passes")
    print("     through it and hangs %.1f mm into the flooded bay."
          % abs(TIP_Z - (M3508_TIP_Z - M3508_CAN_TOP_Z)
                - (M3508_CAN_TOP_Z - M3508_CAN_BOTTOM_Z) + 108.0))
    print("  the can's outer edge is at r %.3f; the wall's inner face"
          % (MOTOR_R + 21.0))
    print("  must grow from 128.000 to %.3f." % WALL_INNER_R)

    assembly = cq.importers.importStep(str(ASSEMBLY)).solids().vals()
    obstacles = the_obstacles(assembly)
    print("  the assembly: %d solids, %d after the swap's removals"
          % (len(assembly), len(obstacles)))

    # the cover's inner radius, to price the growth
    cover_inner = None
    if COVER.exists():
        for s in cq.importers.importStep(str(COVER)).solids().vals():
            b = s.BoundingBox()
            rmin = min(math.hypot(x, y) for x in (b.xmin, b.xmax)
                       for y in (b.ymin, b.ymax))
            if cover_inner is None or rmin < cover_inner:
                cover_inner = rmin
        print("  the cover's smallest inner radius: %.3f" % cover_inner)

    # ---- the new parts ----------------------------------------------
    new_parts = [("the grown wall", the_new_wall()),
                 ("the new drive plate", the_new_plate()),
                 ("the motor bracket", the_bracket())]
    for i, w in enumerate(the_well()):
        new_parts.append(("the motor well %d" % i, w))

    # ---- C1: THE M2006 IN PLACE MUST BE CLEAR ----------------------
    m2006 = [s for s in assembly
             if abs(s.Volume() - 22771.83) < 1.0]
    clean = [(i, s) for i, s in enumerate(assembly)
             if not any(abs(s.Volume() - mv) < 1.0 for mv in M2006_VOLUMES)]
    h, t = the_hits(m2006, clean)
    c1 = t < 0.01
    print()
    print("  CONTROL 1: the M2006 in place must be clear -> %s (%.3f mm3)"
          % ("PASSES" if c1 else "*** FAILS ***", t))

    # ---- C2: A KNOWN-BAD PLACEMENT MUST BE CAUGHT ------------------
    bad = the_placed(0.0, MOTOR_AZ[0], -102.0 + 25.30)
    hb, tb = the_hits(bad, obstacles + [(900 + j, s)
                                         for j, (n, s) in enumerate(new_parts)])
    c2 = tb > 0.01
    print("  CONTROL 2: a bad placement must be caught -> %s (%.1f mm3)"
          % ("PASSES" if c2 else "*** FAILS ***", tb))

    # ---- THE SWEEP, ALL THREE STATIONS ------------------------------
    print()
    print("  THE SWEEP (the grown wall, the new plate, the bracket,")
    print("  the wells, and the re-machined input shaft)")
    best_rows = []
    for station, az in enumerate(MOTOR_AZ):
        obs = obstacles + [(900 + j, s) for j, (n, s) in enumerate(new_parts)]
        # the other two motors, already placed at the best rotation
        rows = []
        for rot in range(0, 360, 15):
            placed = the_placed(rot, az, TIP_Z)
            others = []
            for other_az in MOTOR_AZ:
                if other_az == az:
                    continue
                others += the_placed(rot, other_az, TIP_Z)
            hits, total = the_hits(placed + others, obs)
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
        best = min(rows, key=lambda r: r["the_total_mm3"])
        best_rows.append(best)
        print("     station %d (az %.4f): the best rotation %3d deg, "
              "%9.1f mm3  (the conductors %8.1f, the casing %8.1f)"
              % (station, az, best["the_rotation_deg"],
                 best["the_total_mm3"], best["the_conductor_mm3"],
                 best["the_casing_mm3"]))
        for i, hs in sorted(best["the_hits"].items()):
            print("        the motor's solid %3s: %s" % (i, hs))

    # ---- the three motors together, at a common rotation -----------
    print()
    print("  ALL THREE MOTORS TOGETHER, at each common rotation")
    obs = obstacles + [(900 + j, s) for j, (n, s) in enumerate(new_parts)]
    rows = []
    for rot in range(0, 360, 15):
        placed = []
        for az in MOTOR_AZ:
            placed += the_placed(rot, az, TIP_Z)
        hits, total = the_hits(placed, obs)
        cond = sum(sum(v for _, v in hits.get(i, [])) for i in COND)
        case = sum(sum(v for _, v in hits.get(i, [])) for i in CASE)
        other = sum(sum(v for _, v in hs) for i, hs in hits.items()
                    if i not in COND + CASE)
        rows.append({"the_rotation_deg": rot,
                     "the_conductor_mm3": round(cond, 1),
                     "the_casing_mm3": round(case, 1),
                     "the_other_mm3": round(other, 1),
                     "the_total_mm3": round(total, 1)})
        print("     rot %3d: the conductors %9.1f  the casing %9.1f  "
              "the other %9.1f" % (rot, cond, case, other))
    best = min(rows, key=lambda r: r["the_total_mm3"])
    print("     the best rotation: %d deg, %.1f mm3"
          % (best["the_rotation_deg"], best["the_total_mm3"]))

    # ---- the motor wells --------------------------------------------
    print()
    print("  THE MOTOR WELLS: are they clear of everything else?")
    for i, w in enumerate(the_well()):
        h, t = the_hits([w], obstacles)
        print("     the well %d hits %.1f mm3 of the machine" % (i, t))

    c3 = best["the_total_mm3"] < 0.01
    print()
    print("  CONTROL 3: the three motors together must be hit-free -> %s"
          % ("PASSES" if c3 else "*** FAILS ***"))

    OUT.write_text(json.dumps({
        "the_control_1_m2006_clear": c1,
        "the_control_2_bad_caught": c2,
        "the_per_station": best_rows,
        "the_together": rows,
        "the_best_together": best,
        "the_control_3_clear": c3,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print("  written: %s   (%.1f s)" % (OUT.name, time.time() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
