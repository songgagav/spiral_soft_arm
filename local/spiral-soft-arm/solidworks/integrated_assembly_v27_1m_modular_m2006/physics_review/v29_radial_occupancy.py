"""THE RADIAL OCCUPANCY IN THE MOTOR'S OWN Z BAND. A BOOLEAN SWEEP.

THE PROBLEM WITH THE LAST MEASUREMENT
--------------------------------------
`v29_wall_gap_map.py` found the wall TOUCHED (gap 0.0000) by six
solids at r = 129.086, z = -38.00. But the motor lives at
z = -102.0 .. -54.2. *** z = -38 is ABOVE THE MOTOR. *** Those
contacts do not constrain the motor's radius at all.

A whole-solid closest-point query answers "what is near the wall
ANYWHERE", which is a different question from "what is in the way of
the motor".

*** THIS SCRIPT ASKS THE RIGHT QUESTION, BY SWEEPING. ***

For each azimuth and each radius, build a test solid -- a cylindrical
sector shell at that radius, that azimuth, in the motor's Z band --
and ask the real solids whether they intersect it. Boolean
intersection volume > 0 means OCCUPIED.

That gives the machine's true radial envelope in the motor's band,
and answers the question the user actually asked: **is there room for
a bigger motor, and where does it come from?**

Run:  python.exe -X utf8 v29_radial_occupancy.py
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

import cadquery as cq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "_v29_radial_occupancy.json"

BASE = ROOT / "SpiRobs_v27_固定传动密封基座.step"
COVER = ROOT / "SpiRobs_v27_开放式六边形包覆附件.step"

MOTOR_ANGLES = (0.0, 120.0, 240.0)
MOTOR_Z0, MOTOR_Z1 = -102.0, -54.2
WALL_OUTER = 132.0
R_CENTRE = 113.759
R_M3508 = 21.0
R_M2006 = 12.2

#: the azimuth step of the sweep
D_AZ = 5.0
#: the radii probed, from the wall's outer face outward
R_PROBE = (132.0, 134.0, 136.0, 138.0, 140.0, 142.0, 145.0,
           148.0, 152.0, 156.0, 160.0)


def the_sector_shell(r0, r1, az0, az1, z0, z1):
    """A thin cylindrical sector, used as the probe."""
    outer = cq.Solid.makeCylinder(r1, z1 - z0, cq.Vector(0, 0, z0))
    inner = cq.Solid.makeCylinder(r0, z1 - z0 + 2.0,
                                  cq.Vector(0, 0, z0 - 1.0))
    shell = outer.cut(inner)
    big = 1e4
    poly = [(0.0, 0.0),
            (big * math.cos(math.radians(az0)),
             big * math.sin(math.radians(az0))),
            (big * math.cos(math.radians(az1)),
             big * math.sin(math.radians(az1)))]
    wedge = (cq.Workplane("XY").polyline(poly).close()
             .extrude(z1 - z0).val())
    wedge = cq.Solid.makeSolid(wedge.wrapped).moved(
        cq.Location(cq.Vector(0, 0, z0)))
    return shell.intersect(wedge)


def main() -> int:
    print("=" * 78)
    print("V29: THE RADIAL OCCUPANCY IN THE MOTOR'S OWN Z BAND")
    print("=" * 78)
    print("  the motor's Z band: %.1f .. %.1f mm" % (MOTOR_Z0, MOTOR_Z1))
    print("  the motor's centre radius: %.3f mm" % R_CENTRE)

    base = cq.importers.importStep(str(BASE))
    bsolids = base.solids().vals()
    cover = cq.importers.importStep(str(COVER))
    csolids = cover.solids().vals()

    # the wall, identified and REMOVED from the obstacle set
    wall = None
    for sol in bsolids:
        b = sol.BoundingBox()
        r_max = max(abs(b.xmin), abs(b.xmax), abs(b.ymin), abs(b.ymax))
        if 131.0 < r_max < 133.0 and b.zmin < -100:
            wall = sol
            break
    obstacles = [s for s in bsolids if s is not wall] + list(csolids)
    print("  the obstacles: %d base solids (the wall removed) + %d cover "
          "solids" % (len(obstacles) - len(csolids), len(csolids)))

    # ---- the sweep ------------------------------------------------
    print()
    print("  THE SWEEP (a boolean intersection at each probe)")
    results = {}
    header = "    az  " + "".join("%7.0f" % r for r in R_PROBE)
    print(header)
    print("    " + "-" * (len(header) - 4))
    for az in range(0, 360, int(D_AZ)):
        row = []
        for r in R_PROBE:
            probe = the_sector_shell(r, r + 2.0, az - D_AZ / 2, az + D_AZ / 2,
                                     MOTOR_Z0, MOTOR_Z1)
            vol = 0.0
            for o in obstacles:
                try:
                    vol += probe.intersect(o).Volume()
                except Exception:
                    pass
                if vol > 0.02:
                    break
            row.append(vol > 0.02)
        results[az] = row
        mark = ""
        for m in MOTOR_ANGLES:
            if abs((az - m + 180.0) % 360.0 - 180.0) <= D_AZ:
                mark = "  <== a MOTOR"
        print("  %3d %s%s" % (az, "".join("     X" if v else "     ."
                                         for v in row), mark))

    # ---- the room at each motor -----------------------------------
    print()
    print("  THE ROOM AT EACH MOTOR (the first free radius at ±10 deg)")
    rooms = {}
    for m in MOTOR_ANGLES:
        blocked = []
        for az, row in results.items():
            if abs((az - m + 180.0) % 360.0 - 180.0) <= 10.0:
                for r, occ in zip(R_PROBE, row):
                    if occ:
                        blocked.append(r)
        first_free = None
        for r in R_PROBE:
            if r not in blocked:
                first_free = r
                break
        # the deepest blocked radius = the outermost thing in the way
        deepest = max(blocked) if blocked else None
        rooms[m] = {"the_blocked": sorted(set(blocked)),
                    "the_first_free": first_free,
                    "the_deepest_blocked": deepest}
        print("     the motor at %5.1f deg: the blocked radii %s"
              % (m, sorted(set(blocked))))
        print("                      the first free radius %s"
              % (first_free if first_free else "none probed"))

    # ---- the verdict ----------------------------------------------
    print()
    print("  THE VERDICT")
    need = R_CENTRE + R_M3508
    print("     the M3508's casing edge          r %8.3f mm" % need)
    print("     the M2006's casing edge          r %8.3f mm"
          % (R_CENTRE + R_M2006))
    for m, r in rooms.items():
        ff = r["the_first_free"]
        if ff is None:
            print("     the motor at %5.1f deg: NOTHING IS FREE -- the "
                  "whole annulus is blocked" % m)
        else:
            # the wall's outer face may be at ff; so the inner face may
            # be at ff - 4.0 (a 4 mm wall)
            print("     the motor at %5.1f deg: the wall's outer face may "
                  "reach r %7.3f, so its INNER face may reach %7.3f"
                  % (m, ff, ff - 4.0))
            print("                      the M3508 needs %8.3f -> %s"
                  % (need, "FITS" if ff - 4.0 >= need else "SHORT by %.3f mm"
                     % (need - (ff - 4.0))))

    OUT.write_text(json.dumps({
        "the_motor_z_band": [MOTOR_Z0, MOTOR_Z1],
        "the_probe_radii": list(R_PROBE),
        "the_sweep": {str(k): v for k, v in results.items()},
        "the_rooms": {str(k): v for k, v in rooms.items()},
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print("  written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
