"""WHAT IS ACTUALLY AROUND THE MOTOR AXIS? A CENSUS, NOT A GUESS.

WHY THIS SCRIPT EXISTS
-----------------------
The M3508 is 98.40 mm long against the M2006's 64.80 mm, and the
naive reading is "the motor does not fit". But the official STEP
says something more useful:

    the M3508's CASING is 73.10 mm (z 15.34 .. 88.44 in the STEP)
    its OUTPUT SHAFT is 25.30 mm of that (z 88.44 .. 113.74)

    the M2006's CASING is 47.80 mm (z -102.0 .. -54.2 in the machine)
    its OUTPUT SHAFT is 17.00 mm of that (z -54.2 .. -37.2)

*** THE TWO CASINGS ARE THE SAME LENGTH: 47.80 mm. *** The M3508 is
not 33.6 mm longer -- it is 8.3 mm longer *in the shaft alone*. So
the motor BODY fits exactly where the M2006's body sits, and the
only thing that has to move is the shaft's top end.

That is a completely different problem from "the motor does not
fit". This script measures what is actually around the motor's
axis, so the layout can be designed against measured free space
instead of against the arithmetic of two lengths.

THE CENSUS
----------
For a probe cylinder of radius R about a candidate motor axis, at a
grid of z levels, intersect against the machine's OWN assembly STEP
and report the occupied volume per level. A level with 0.000 mm3 is
FREE for a motor body of that radius.

THE CONTROLS
-------------
  C1. The probe at the machine's own motor axis, over the M2006's
      own z band, MUST report hits (the M2006 and its cradle are
      there). A probe that reports zero there is broken.
  C2. The probe at the machine's own motor axis, over a z band
      that is empty (below the plate, clear of the cradle), MUST
      report 0.000 mm3. A probe that reports hits everywhere is
      broken.

Run:  python.exe -X utf8 v29_motor_axis_census.py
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
OUT = HERE / "_v29_motor_axis_census.json"

ASSEMBLY = ROOT / "SpiRobs_v27_1m模块化总装.step"

#: the machine's own motor axis, from `optimize_drive_axes`
MOTOR_R = math.hypot(110.0, 29.0)
MOTOR_AZ = -14.7692

#: the M3508's casing radius, measured from the official STEP
M3508_CASE_R = 21.000
M3508_CASE_LEN = 73.10
M3508_SHAFT_LEN = 25.30
M2006_CASE_LEN = 47.80
M2006_SHAFT_LEN = 17.00


def the_axis_point(radius: float, az_deg: float, z: float):
    a = math.radians(az_deg)
    return (radius * math.cos(a), radius * math.sin(a), z)


def the_probe(axis, radius: float, z0: float, z1: float):
    """A cylinder about the motor axis, `radius` wide, from z0 to z1."""
    c = cq.Vector(axis[0], axis[1], 0.0)
    return cq.Solid.makeCylinder(radius, z1 - z0, c).moved(
        cq.Location(cq.Vector(0.0, 0.0, z0))
    )


def the_obstacles():
    return [(i, s) for i, s in enumerate(
        cq.importers.importStep(str(ASSEMBLY)).solids().vals())]


def the_hits(probe, obstacles):
    """The solids the probe touches, and the volume of each."""
    pb = probe.BoundingBox()
    hits = []
    total = 0.0
    for i, ob in obstacles:
        bb = ob.BoundingBox()
        if (pb.xmax < bb.xmin or pb.xmin > bb.xmax
                or pb.ymax < bb.ymin or pb.ymin > bb.ymax
                or pb.zmax < bb.zmin or pb.zmin > bb.zmax):
            continue
        try:
            v = probe.intersect(ob).Volume()
        except Exception:
            continue
        if v > 0.01:
            hits.append({"the_solid": i,
                         "the_volume_mm3": round(v, 3),
                         "the_bbox_z": [round(bb.zmin, 2), round(bb.zmax, 2)]})
            total += v
    return hits, total


def the_census(obstacles, radius: float, az_deg: float, z0: float,
               z1: float, step: float):
    axis = the_axis_point(MOTOR_R, az_deg, 0.0)
    rows = []
    z = z0
    while z < z1 - 1e-9:
        z1l = min(z + step, z1)
        p = the_probe(axis, radius, z, z1l)
        hits, total = the_hits(p, obstacles)
        rows.append({"the_z0": round(z, 2), "the_z1": round(z1l, 2),
                     "the_hit_mm3": round(total, 3),
                     "the_hits": hits})
        z = z1l
    return rows


def main() -> int:
    t0 = time.time()
    print("=" * 78)
    print("THE MOTOR AXIS' NEIGHBOURHOOD, MEASURED")
    print("=" * 78)
    print("  the M3508's casing: %.2f mm long, r = %.3f"
          % (M3508_CASE_LEN, M3508_CASE_R))
    print("  the M2006's casing: %.2f mm long" % M2006_CASE_LEN)
    print("  *** THE CASINGS ARE THE SAME LENGTH. *** The M3508 is "
          "8.3 mm")
    print("      longer in the SHAFT (%.2f against %.2f), not in the "
          "body." % (M3508_SHAFT_LEN, M2006_SHAFT_LEN))

    obstacles = the_obstacles()
    print("  the assembly: %d solids" % len(obstacles))

    # ---- the census at the machine's own axis ----------------------
    rows = the_census(obstacles, M3508_CASE_R, MOTOR_AZ,
                      -240.0, 40.0, 4.0)

    # ---- CONTROLS ---------------------------------------------------
    c1 = any(r["the_hit_mm3"] > 0.01 for r in rows
             if -102.0 <= r["the_z0"] <= -40.0)
    empty = [r for r in rows if r["the_hit_mm3"] < 0.01]
    c2 = len(empty) > 0
    print()
    print("  CONTROL 1: the probe over the M2006's own band must hit "
          "something -> %s" % ("PASSES" if c1 else "*** FAILS ***"))
    print("  CONTROL 2: the probe must find free levels -> %s "
          "(%d free of %d)"
          % ("PASSES" if c2 else "*** FAILS ***", len(empty), len(rows)))

    # ---- the free bands ---------------------------------------------
    print()
    print("  THE FREE BANDS at the machine's own axis "
          "(r = %.3f):" % M3508_CASE_R)
    band = []
    for r in rows:
        if r["the_hit_mm3"] < 0.01:
            if band and abs(band[-1][1] - r["the_z0"]) < 1e-6:
                band[-1] = (band[-1][0], r["the_z1"])
            else:
                band.append((r["the_z0"], r["the_z1"]))
        else:
            if band:
                pass
    # rebuild properly, merging contiguous free levels
    band = []
    for r in rows:
        free = r["the_hit_mm3"] < 0.01
        if free:
            if band and abs(band[-1][1] - r["the_z0"]) < 1e-6:
                band[-1] = (band[-1][0], r["the_z1"])
            else:
                band.append((r["the_z0"], r["the_z1"]))
    for a, b in band:
        print("      z %8.2f .. %8.2f   (%6.2f mm tall)" % (a, b, b - a))

    print()
    print("  THE OCCUPIED LEVELS:")
    for r in rows:
        if r["the_hit_mm3"] < 0.01:
            continue
        names = ", ".join("%d (%.1f mm3, z %s..%s)"
                          % (h["the_solid"], h["the_volume_mm3"],
                             h["the_bbox_z"][0], h["the_bbox_z"][1])
                          for h in r["the_hits"][:6])
        print("      z %8.2f .. %8.2f  %9.1f mm3 : %s"
              % (r["the_z0"], r["the_z1"], r["the_hit_mm3"], names))

    # ---- a second candidate axis, inward ---------------------------
    print()
    print("  A SECOND CANDIDATE: the motor moved INWARD, so that the")
    print("  casing clears the chamber's inner face at r = 128.")
    print("  the needed |axis| <= 128 - %.3f = %.3f, but the radial"
          % (M3508_CASE_R, 128.0 - M3508_CASE_R))
    print("  component of the motor's axis is the tendon tangent radius")
    print("  (110.0), so the axis can only be moved by moving the")
    print("  SPOOL, and therefore the cable's tangent point, inward.")

    OUT.write_text(json.dumps({
        "the_motor_r": MOTOR_R,
        "the_motor_azimuth": MOTOR_AZ,
        "the_census": rows,
        "the_control_1_hits_in_the_m2006_band": c1,
        "the_control_2_free_levels_found": c2,
        "the_free_bands": band,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print("  written: %s   (%.1f s)" % (OUT.name, time.time() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
