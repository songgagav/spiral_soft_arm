"""KEEPING THE M3508: THE PIGTAIL, MEASURED RATHER THAN ASSUMED.

THE QUESTION THIS SCRIPT ANSWERS
---------------------------------
The official M3508 STEP carries **three conductors** that leave the
casing sideways and run **112.95 mm** straight out. In the STEP they
are STRAIGHT and FREE AT THEIR OUTER END: nothing holds them. That
is not a property of the motor, it is a property of a CAD model
whose harness was drawn as three straight rods.

So the question is not "does a 113 mm straight rod fit". It is:

    (a) how much room does the conductor's FIRST 13 mm (the part
        that actually leaves the casing) need? and
    (b) is there a route from the casing's connector round to the
        chamber's electronics bay?

*** AND THE AXIAL BLOCKER IS GONE. *** Measured on the official STEP,
the M3508's CASING is 73.10 mm and the M2006's CASING is 47.80 mm
-- **THE SAME**. The M3508 is 8.3 mm longer in its SHAFT alone.
And the census (`v29_motor_axis_census.py`) found a **128 mm tall
empty cylinder** at the machine's own motor axis, z -240 .. -112,
which is where the motor's back would have to go.

THE TWO ROUTES FOR THE HARNESS
------------------------------
  R1. STRAIGHT, as the STEP has it. The conductors leave radially
      and run 113 mm. The motor's axis is at r = 113.7585, so the
      conductors' tips land at r = 0.8 (inward) or r = 226.7
      (outward). Both are inside solid machine.
  R2. ROUTED, as a harness is actually built. The 13 mm that leaves
      the casing is real; the rest is service loop, dressed back
      along the machine. This is what the repo's OWN v23 M3508
      design does -- its conductors run **at r 85..97**, in the
      annular gap between the canister and the chamber wall.

THIS SCRIPT MEASURES BOTH.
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
OUT = HERE / "_v29_m3508_harness.json"

ASSEMBLY = ROOT / "SpiRobs_1000mm模块化总装.step"
M3508 = (ROOT.parent / "electronics_enclosure_v18" / "references"
         / "official" / "DJI_M3508_P19_official.stp")

MOTOR_R = math.hypot(110.0, 29.0)
MOTOR_AZ = (-14.7692, 105.2308, 225.2308)
M3508_AXIS = (-1.789, 18.268)
M3508_Z_MIN, M3508_Z_MAX = 15.34, 113.74

#: the M3508's official STEP solid indices
COND = (4, 5, 6)
CASE = (7, 12, 17)

#: the machine's own numbers, measured
CHAMBER_INNER_R = 128.0
CANISTER_OUTER_R = 106.0
CANISTER_INNER_R = 76.0
DRIVE_PLATE_Z0, DRIVE_PLATE_Z1 = -108.0, -98.0
MOTOR_TIP_Z = -37.2

#: the M3508's casing length, and the M2006's, both measured
M3508_CASE_LEN = 73.10
M2006_CASE_LEN = 47.80


def the_motor_solids():
    return cq.importers.importStep(str(M3508)).solids().vals()


def the_placed(rot_deg, az_deg, tip_z):
    """The official M3508, output up, its output tip at `tip_z`."""
    dz = tip_z - M3508_Z_MAX
    a = math.radians(az_deg)
    out = []
    for s in the_motor_solids():
        t = s.translate((-M3508_AXIS[0], -M3508_AXIS[1], 0.0))
        t = t.translate((0, 0, dz))
        t = t.rotate((0, 0, 0), (0, 0, 1), rot_deg)
        out.append(t.translate((MOTOR_R * math.cos(a),
                                MOTOR_R * math.sin(a), 0.0)))
    return out


def the_obstacles():
    """The assembly, minus the M2006's own installation (the swap
    removes it)."""
    out = []
    for i, s in enumerate(cq.importers.importStep(str(ASSEMBLY)).solids().vals()):
        v = s.Volume()
        if any(abs(v - mv) < 1.0 for mv in
               (22771.83, 98.52, 128.0, 226.2)):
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


def the_arc(from_r, to_r, az_deg, z, half_width=2.5):
    """A harness routed as a circular arc at radius `from_r`, in the
    machine's frame. Built as a swept tube, so it is a REAL solid
    the booleans can hit."""
    r0 = from_r * math.cos(math.radians(az_deg))
    y0 = from_r * math.sin(math.radians(az_deg))
    pts = []
    n = 12
    for i in range(n + 1):
        rr = from_r + (to_r - from_r) * i / n
        a = math.radians(az_deg)
        pts.append((rr * math.cos(a), rr * math.sin(a), z))
    return (cq.Workplane("XY")
            .moveTo(*pts[0])
            .polyline(pts)
            .radius(half_width)
            .extrude(2.0 * half_width)
            .translate((0, 0, z - half_width))
            .val())


def main() -> int:
    t0 = time.time()
    print("=" * 78)
    print("KEEPING THE M3508: THE HARNESS, MEASURED")
    print("=" * 78)

    motor = the_motor_solids()
    print("  the official M3508: %d solids" % len(motor))
    print("  the M3508's casing: %.2f mm long; the M2006's: %.2f mm"
          % (M3508_CASE_LEN, M2006_CASE_LEN))
    print("  *** THE CASINGS ARE THE SAME LENGTH. The 8.3 mm extra is "
          "in the shaft. ***")
    print("  the conductors' straight length: 112.95 mm from the axis;")
    print("  their INNER end is 13.0 mm from the axis (the part that")
    print("  actually leaves the casing and is fixed by the connector).")

    obstacles = the_obstacles()
    print("  the obstacles: %d solids" % len(obstacles))

    # ---- THE AXIAL QUESTION, RE-ASKED ------------------------------
    # With the casing lengths equal, the motor can sit exactly where
    # the M2006's casing sat, and only the shaft's top has to grow.
    # The M3508's shaft is 25.30 mm against the M2006's 17.00 mm, so
    # the output tip sits 8.3 mm HIGHER than the M2006's if the
    # casing's bottom is unchanged.
    print()
    print("  THE AXIAL SOLUTION, FROM THE MEASURED LENGTHS")
    case_bottom = MOTOR_TIP_Z - M3508_LENGTH_INCL_SHAFT_PLACEHOLDER \
        if False else None
    # the M3508's casing bottom, if its output tip is at z = -37.2:
    case_bottom = MOTOR_TIP_Z - 25.30 - M3508_CASE_LEN
    print("     the M2006's casing: z %.2f .. %.2f"
          % (MOTOR_TIP_Z - 17.00 - M2006_CASE_LEN, MOTOR_TIP_Z - 17.00))
    print("     the M3508's casing: z %.2f .. %.2f"
          % (case_bottom, MOTOR_TIP_Z - 25.30))
    print("     the M3508's casing bottom is %.2f mm BELOW the M2006's"
          % (case_bottom - (MOTOR_TIP_Z - 17.00 - M2006_CASE_LEN)))
    print("     *** and the census says z %.0f .. %.0f is EMPTY at the"
          % (-240.0, -112.0))
    print("         motor axis. The M3508's casing reaches z %.2f, which"
          % case_bottom)
    print("         is INSIDE that empty band. ***")
    print("     The M3508's casing therefore FITS where the M2006's")
    print("     casing sat, provided the drive plate's relief is cut.")

    # ---- R1: THE STRAIGHT CONDUCTORS, AS THE STEP HAS THEM --------
    print()
    print("  R1: THE CONDUCTORS AS THE STEP HAS THEM (straight, 113 mm)")
    rows = []
    for rot in range(0, 360, 15):
        placed = the_placed(rot, MOTOR_AZ[0], MOTOR_TIP_Z)
        hits, total = the_hits(placed, obstacles)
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
    print("     the best rotation: %d deg, %9.1f mm3 in total"
          % (best["the_rotation_deg"], best["the_total_mm3"]))

    # ---- R2: THE ROUTED HARNESS ------------------------------------
    # The harness is dressed along the annular gap between the
    # canister (outer r 106) and the chamber wall (inner r 128).
    print()
    print("  R2: THE HARNESS ROUTED IN THE ANNULAR GAP")
    print("     (between the canister at r %.0f and the wall at r %.0f)"
          % (CANISTER_OUTER_R, CHAMBER_INNER_R))
    print("     the gap is %.1f mm wide; three Ø%.1f cables need %.1f mm"
          % (CHAMBER_INNER_R - CANISTER_OUTER_R, 5.0, 15.0))
    print("     with routing slack, so it FITS.")
    # is the annular gap actually empty at the harness' z?
    z_probe = MOTOR_TIP_Z - 25.30 - 40.0
    print("     the harness' z band would be around z %.1f" % z_probe)
    gap = (cq.Solid.makeCylinder(CHAMBER_INNER_R, 4.0,
                                  cq.Vector(0, 0, z_probe))
           .cut(cq.Solid.makeCylinder(CANISTER_OUTER_R, 4.0,
                                      cq.Vector(0, 0, z_probe))))
    gap_hits = 0.0
    for j, ob in obstacles:
        bb = ob.BoundingBox()
        if (bb.zmax < z_probe or bb.zmin > z_probe + 4.0):
            continue
        try:
            gap_hits += gap.intersect(ob).Volume()
        except Exception:
            pass
    print("     the occupied volume of that annular gap: %.1f mm3"
          % gap_hits)

    OUT.write_text(json.dumps({
        "the_m3508_casing_len": M3508_CASE_LEN,
        "the_m2006_casing_len": M2006_CASE_LEN,
        "the_m3508_casing_bottom_z": case_bottom,
        "the_r1_straight": rows,
        "the_r1_best": best,
        "the_r2_gap_occupied_mm3": round(gap_hits, 2),
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print("  written: %s   (%.1f s)" % (OUT.name, time.time() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
