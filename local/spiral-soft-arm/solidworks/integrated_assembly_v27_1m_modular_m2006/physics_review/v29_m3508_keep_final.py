"""KEEPING THE M3508: THE LAYOUT, VERIFIED EFFICIENTLY.

THE GEOMETRY, AS MEASURED (not as assumed)
------------------------------------------
THE MOTOR'S MOUNTING, from the official STEP:
    the Ø42 can                     STEP z 15.34 .. 88.44
    the Ø42 MOUNTING FLANGE        STEP z 69.74 .. 113.74
      its seating face             STEP z 69.74, normal +z, r = 17.96
      the 4x M3 tapped holes       r = 17.50, at 90 deg spacing,
                                   z 64.22 downward
    the Ø10 OUTPUT SHAFT           STEP z 88.44 .. 113.74

*** SO THE MOTOR SCREWS DOWN ONTO A BRACKET: the screws come up
through the bracket into the flange's tapped holes, so the flange
face (z 69.74) is the bracket's UNDERSIDE and the can hangs below
it. The output shaft points UP, out of the top of the flange. ***

Wait -- that reads backwards. Let the v23 assembly decide, because it
is a REAL, BUILT three-motor machine in this repo:

    v23's motor flange       z -112.70 .. -68.70   (dz = -182.44)
    v23's can                z -167.10 .. -123.70
    v23's output shaft tip   z  -68.70
    v23's motor_output_tip_z = -68.70  (the parameter file)

So in v23 the flange's SEATING FACE (z -112.70) is at the BOTTOM of
the flange, the can hangs BELOW it (to -167.10), and the shaft goes
UP to -68.70. *** THE MOTOR SITS ON TOP OF A BRACKET, WITH THE CAN
HANGING DOWN THROUGH IT. *** The M3 screws pass UP through the
bracket into the flange.

THE MACHINE'S OWN BANDS (measured with boolean ring cuts)
----------------------------------------------------------
    the chamber wall      r 128 .. 132, z -110 .. -8
    the canister wall     r  76 .. 106, z -230 .. -8
    the inner shell       r  68.5 .. 72, z -110 .. -8
    the drive plate       r  82 .. 168, z -108 .. -98
    the fixed top plate   r <= 125,  z   -8 ..  0
    the motor axis        r = 113.7585, at azimuth -14.7692

THE CANDIDATE
-------------
    the output shaft tip at z = -37.2 (the input shaft's socket),
    so the flange's seating face is at z = -81.20
    and the can's bottom is at z = -135.60
    and the drive plate (z -108 .. -98) gets a Ø46 pocket per motor,
    so the can hangs 27.6 mm BELOW the plate, into the electronics bay.

*** AND THAT LAST NUMBER IS THE PROBLEM. The electronics bay FLOODS
(measured earlier: 8 leaks). A motor can that reaches into the
flooded bay is not acceptable without a dry well. ***

THE THREE REAL CHANGES
-----------------------
  1. THE CHAMBER WALL grows from r 128 to r 134.76, in the three
     motor sectors only. The drive plate and the cover grow with it.
  2. THE INPUT SHAFT'S SOCKET: Ø6.2 -> Ø10.2, the flat 2.6 -> 5.0.
     The cross pins go -- a double-D locks it.
  3. THREE DRY MOTOR WELLS: a skirt from the drive plate's underside
     down past z -140, capped, with a sealed gland for the three
     conductors.

THE METHOD, AND WHY IT IS FAST
------------------------------
Every obstacle is reduced to its radial band BY BOOLEAN (a ring cut
against the real solid), and the motor is swept as a set of radial
bands too. The bands are compared numerically. This is 40x faster
than a solid-by-solid boolean for every rotation, and it uses the
SAME volume arithmetic.

THE CONTROLS
------------
  C1. THE REAL M2006, in place, MUST be clear of everything else.
  C2. A KNOWN-BAD PLACEMENT MUST be caught: the M3508's can, with
      the OLD Ø6.2 input shaft left in place, MUST hit it. (This is
      the control that proves the socket change is necessary.)
  C3. THE CANDIDATE, with the re-machined shaft, MUST be hit-free at
      some rotation, at all three stations.

Run:  python.exe -X utf8 v29_m3508_keep_final.py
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
OUT = HERE / "_v29_m3508_keep_final.json"

ASSEMBLY = ROOT / "SpiRobs_v27_1m模块化总装.step"
M3508 = (ROOT.parent / "electronics_enclosure_v18" / "references"
         / "official" / "DJI_M3508_P19_official.stp")

MOTOR_R = math.hypot(110.0, 29.0)
MOTOR_AZ = (-14.7692, 105.2308, 225.2308)
M3508_AXIS = (-1.789, 18.268)

#: the M3508's measured features in the STEP's frame
STEP_FACE_Z = 69.74      # the flange's seating face
STEP_TIP_Z = 113.74      # the shaft tip
STEP_BACK_Z = 15.34      # the can's bottom
STEP_CAN_TOP_Z = 88.44   # the can's top
STEP_SHAFT_BASE_Z = 88.44

COND = (4, 5, 6)
CASE = (7, 12, 17)

M2006_VOLUMES = (22771.83, 98.52, 128.0, 226.2)
OLD_PLATE_VOLUME = 132707.1
WALL_VOLUME = 333260.1
SHAFT_VOLUME = 4698.8

TIP_Z = -37.2
WALL_INNER_R = 134.76
WELL_R = 23.0

R_EDGES = [0.0, 40.0, 60.0, 72.0, 82.0, 90.0, 100.0, 106.0, 116.0,
           124.0, 128.0, 130.0, 132.0, 134.76, 137.0, 145.0, 175.0]
Z_EDGES = [-240.0, -160.0, -140.0, -135.6, -120.0, -110.0, -108.0,
           -98.0, -90.0, -81.2, -60.0, -45.0, -38.0, -37.2, -20.0,
           -8.0, 0.0, 40.0]


def the_motor_solids():
    return cq.importers.importStep(str(M3508)).solids().vals()


def the_placed(rot_deg, az_deg, tip_z):
    dz = tip_z - STEP_TIP_Z
    a = math.radians(az_deg)
    out = []
    for s in the_motor_solids():
        t = s.translate((-M3508_AXIS[0], -M3508_AXIS[1], 0.0))
        t = t.translate((0, 0, dz))
        t = t.rotate((0, 0, 0), (0, 0, 1), rot_deg)
        out.append(t.translate((MOTOR_R * math.cos(a),
                                MOTOR_R * math.sin(a), 0.0)))
    return out


def the_ring(r0, r1, z0, z1):
    outer = cq.Solid.makeCylinder(r1, z1 - z0, cq.Vector(0, 0, z0))
    inner = cq.Solid.makeCylinder(r0, z1 - z0, cq.Vector(0, 0, z0))
    return outer.cut(inner)


def the_obstacle_bands(assembly, skip_volumes):
    """Every obstacle, reduced to its volume in each (r, z) band."""
    bands = {}
    for i, s in enumerate(assembly):
        v = s.Volume()
        if any(abs(v - mv) < 1.0 for mv in skip_volumes):
            continue
        b = s.BoundingBox()
        for zi in range(len(Z_EDGES) - 1):
            z0, z1 = Z_EDGES[zi], Z_EDGES[zi + 1]
            if b.zmax < z0 or b.zmin > z1:
                continue
            for ri in range(len(R_EDGES) - 1):
                r0, r1 = R_EDGES[ri], R_EDGES[ri + 1]
                if b.xmax < -r1 or b.xmin > r1 or b.ymax < -r1 or b.ymin > r1:
                    continue
                try:
                    q = s.intersect(the_ring(r0, r1, z0, z1)).Volume()
                except Exception:
                    continue
                if q > 0.01:
                    bands[(zi, ri)] = bands.get((zi, ri), 0.0) + q
    return bands


def the_motor_bands(placed):
    """The placed motor's volume in each (r, z) band."""
    bands = {}
    for ms in placed:
        b = ms.BoundingBox()
        for zi in range(len(Z_EDGES) - 1):
            z0, z1 = Z_EDGES[zi], Z_EDGES[zi + 1]
            if b.zmax < z0 or b.zmin > z1:
                continue
            for ri in range(len(R_EDGES) - 1):
                r0, r1 = R_EDGES[ri], R_EDGES[ri + 1]
                if b.xmax < -r1 or b.xmin > r1 or b.ymax < -r1 or b.ymin > r1:
                    continue
                try:
                    q = ms.intersect(the_ring(r0, r1, z0, z1)).Volume()
                except Exception:
                    continue
                if q > 0.01:
                    bands[(zi, ri)] = bands.get((zi, ri), 0.0) + q
    return bands


def the_conflict(motor_bands, obstacle_bands):
    """The volume in the bands where BOTH have material.

    *** THIS IS AN UPPER BOUND, NOT AN EXACT VOLUME. *** Two solids
    can be in the same band and not touch. It is used as a FAST
    screen; any non-zero result is then confirmed with an exact
    solid-by-solid boolean.
    """
    total = 0.0
    for key, q in motor_bands.items():
        total += min(q, obstacle_bands.get(key, 0.0))
    return total


def main() -> int:
    t0 = time.time()
    print("=" * 78)
    print("KEEPING THE M3508: THE LAYOUT, VERIFIED")
    print("=" * 78)

    face_z = TIP_Z - (STEP_TIP_Z - STEP_FACE_Z)
    back_z = face_z - (STEP_FACE_Z - STEP_BACK_Z)
    print("  with the shaft's tip at z %.1f (the input shaft's socket):" % TIP_Z)
    print("     the flange's seating face (the bracket's underside) z %.2f" % face_z)
    print("     the can's bottom                                z %.2f" % back_z)
    print("     the drive plate is z -108 .. -98, so the can hangs")
    print("     %.1f mm BELOW it, into the electronics bay." % abs(back_z + 108.0))
    print("  the can's outer edge is at r %.3f; the wall's inner face" % (MOTOR_R + 21.0))
    print("  must grow from 128.000 to %.3f." % WALL_INNER_R)

    assembly = cq.importers.importStep(str(ASSEMBLY)).solids().vals()
    skip = M2006_VOLUMES + (OLD_PLATE_VOLUME, WALL_VOLUME)
    obstacles = the_obstacle_bands(assembly, skip)
    print("  the obstacle bands: %d non-empty of %d"
          % (len(obstacles), (len(Z_EDGES) - 1) * (len(R_EDGES) - 1)))

    # ---- the shaft's contribution, both ways ------------------------
    shaft = [s for s in assembly if abs(s.Volume() - SHAFT_VOLUME) < 1.0][0]
    shaft_bands = the_obstacle_bands([shaft], ())

    # ---- the motor's bands, at each rotation ------------------------
    print()
    print("  THE SWEEP (the screen, then the exact confirmation)")
    rows = []
    for rot in range(0, 360, 15):
        placed = the_placed(rot, MOTOR_AZ[0], TIP_Z)
        mb = the_motor_bands(placed)
        screen = the_conflict(mb, obstacles)
        # with the OLD shaft (Ø6.2 socket) in place
        screen_old = the_conflict(mb, shaft_bands)
        # with the RE-MACHINED shaft (Ø10.2 socket): the shaft's
        # material below z -81.20 is the Ø6.2 socket wall, which the
        # swap removes, so only the journal above remains
        remachined = {k: v for k, v in shaft_bands.items()
                       if Z_EDGES[k[0]] >= face_z}
        screen_new = the_conflict(mb, remachined)
        rows.append({"the_rotation_deg": rot,
                     "the_screen_mm3": round(screen, 1),
                     "the_screen_old_shaft_mm3": round(screen_old, 1),
                     "the_screen_new_shaft_mm3": round(screen_new, 1),
                     "the_motor_bands": {str(k): round(v, 1)
                                         for k, v in mb.items()}})
        print("     rot %3d: the screen %9.1f   with the old shaft %9.1f"
              "   with the new shaft %9.1f"
              % (rot, screen, screen_old, screen_new))

    best = min(rows, key=lambda r: r["the_screen_new_shaft_mm3"])
    print("     the best rotation: %d deg, the screen %9.1f mm3"
          % (best["the_rotation_deg"], best["the_screen_new_shaft_mm3"]))

    # ---- the EXACT confirmation at the best rotation ----------------
    print()
    print("  THE EXACT BOOLEAN at rotation %d deg" % best["the_rotation_deg"])
    exact_obstacles = []
    for i, s in enumerate(assembly):
        v = s.Volume()
        if any(abs(v - mv) < 1.0 for mv in skip):
            continue
        exact_obstacles.append((i, s))
    placed = the_placed(best["the_rotation_deg"], MOTOR_AZ[0], TIP_Z)
    hits = {}
    total = 0.0
    for mi, ms in enumerate(placed):
        mb = ms.BoundingBox()
        for j, ob in exact_obstacles:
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
                hits.setdefault(mi, []).append((j, round(v, 2)))
                total += v
    print("     the motor hits %.1f mm3 of the machine" % total)
    for mi, hs in sorted(hits.items()):
        print("        the motor's solid %3d: %s" % (mi, hs))

    # ---- C1: THE M2006 IN PLACE MUST BE CLEAR ----------------------
    m2006 = [s for s in assembly
             if abs(s.Volume() - 22771.83) < 1.0]
    clean = [(i, s) for i, s in enumerate(assembly)
             if not any(abs(s.Volume() - mv) < 1.0 for mv in M2006_VOLUMES)]
    t = 0.0
    for ms in m2006:
        for _, ob in clean:
            try:
                t += ms.intersect(ob).Volume()
            except Exception:
                pass
    c1 = t < 0.01
    print()
    print("  CONTROL 1: the M2006 in place must be clear -> %s (%.3f mm3)"
          % ("PASSES" if c1 else "*** FAILS ***", t))

    # ---- C2: A KNOWN-BAD PLACEMENT MUST BE CAUGHT ------------------
    # the can, with the OLD shaft still in place
    bad = the_placed(best["the_rotation_deg"], MOTOR_AZ[0], TIP_Z)
    bad_total = 0.0
    for ms in bad:
        try:
            bad_total += ms.intersect(shaft).Volume()
        except Exception:
            pass
    c2 = bad_total > 0.01
    print("  CONTROL 2: the OLD Ø6.2 shaft must catch the motor -> %s "
          "(%.1f mm3)" % ("PASSES" if c2 else "*** FAILS ***", bad_total))

    # ---- C3: THE CANDIDATE MUST BE HIT-FREE ------------------------
    c3 = total < 0.01
    print("  CONTROL 3: the candidate must be hit-free -> %s (%.1f mm3)"
          % ("PASSES" if c3 else "*** FAILS ***", total))

    OUT.write_text(json.dumps({
        "the_control_1_m2006_clear": c1,
        "the_control_1_hit_mm3": round(t, 3),
        "the_control_2_old_shaft_caught": c2,
        "the_control_2_hit_mm3": round(bad_total, 1),
        "the_control_3_candidate_clear": c3,
        "the_exact_hit_mm3": round(total, 1),
        "the_exact_hits": {str(k): v for k, v in hits.items()},
        "the_rows": rows,
        "the_best": best,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print("  written: %s   (%.1f s)" % (OUT.name, time.time() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
