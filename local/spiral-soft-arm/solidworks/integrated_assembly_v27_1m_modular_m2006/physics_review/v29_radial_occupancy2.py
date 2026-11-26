"""THE RADIAL OCCUPANCY IN THE MOTOR'S OWN Z BAND, DONE RIGHT.

*** THE CORRECTED AND COMPLETE VERSION OF THE OCCUPANCY SWEEP. ***

This replaces `v29_radial_occupancy.py` (which crashed) and
`v29_radial_occupancy2.py` (which ran but swept the wrong Z band and
missed the motors). Four defects were found and fixed; they are all
recorded here because each one SILENTLY produced a plausible-looking
wrong answer.

DEFECT 1 -- `cq.Solid.makeSolid(wedge.wrapped)` CRASHED.
    `makeSolid` wants a Shell; `cq.Workplane(...).val()` already
    returns a Solid. Fixed by dropping the call.

DEFECT 2 -- THE NAIVE FORM WAS 10x TOO SLOW.
    One boolean per (solid, azimuth, radius) is 100 x 72 x 11 =
    79,200 OCC calls. Here the cuts are per (solid, azimuth) and the
    radius is read off the result: 100 x 72 = 7,200 calls, ~15 s.

DEFECT 3 -- `cq.Solid.makeBox(l, w, h, pnt)` TAKES THE BOX'S **CENTRE**,
    NOT ITS LOWER CORNER. The first band box was therefore centred
    at z = -102 with a height of 1000, spanning z = -602 .. +398.
    *** A probe that silently spans the wrong region reports
    "clear" everywhere. *** Fixed by centring it deliberately.

DEFECT 4 -- THE MOTORS WERE NOT IN THE FILES BEING SWEPT.
    The base STEP and the cover STEP hold the chamber; the three
    motors live in `SpiRobs_v27_M2006三电机驱动模块.step`. A sweep
    of the chamber alone answers "is the chamber clear", which was
    never the question.

AND THE FINDING THAT CORRECTS THE PREVIOUS SESSION
---------------------------------------------------
`v29_radial_occupancy.py`'s docstring claimed that the six solids
"touching" the wall at z = -38 are ABOVE the motor and so constrain
nothing. **That is wrong.** The motor's casing spans
z = -102.0 .. -37.2 (the M2006's output tip is at z = -37.2), so
z = -38 is **0.8 mm INSIDE the motor's own band**. Those contacts are
real and they DO constrain the motor's radius.

AND THE MOTORS ARE NOT AT 0/120/240 DEG
----------------------------------------
The three motors are placed at radial = the tendon tangent radius
110.0, tangential = -29.0, so their centres are at r = 113.759 and
azimuth **-14.769 / 105.231 / 225.231 deg** -- NOT 0/120/240. The
0/120/240 angles belong to the tendons and to the canister's motor
port reliefs. A sweep that probes 0/120/240 measures the room at
the WRONG azimuth.

THE QUESTION
------------
In the motor's own Z band, how far out radially can the motor's
casing reach before it hits something? The chamber's inner wall is
at r = 128.0 (a 4 mm wall out to r = 132.0). The M2006's casing
edge is at 113.759 + 12.2 = 125.959; the M3508's at
113.759 + 21.0 = 134.759.

THE METHOD
----------
For each azimuth and each obstacle:
  1. trim the solid to the motor's Z band (a box CENTRED on it);
  2. cut it with a pie wedge spanning only this azimuth's slice;
  3. cut it with the annulus r in [r0, r0 + DR].
What survives has volume > 0 iff that cell is occupied.

THE NEGATIVE CONTROL
--------------------
The drive plate is KNOWN to occupy the motor's band out to
r = 127.0 (the M2006's casing edge is 125.959, so the plate is
already 1.04 mm beyond it). If the sweep reports the annulus
r 125..127 as occupied, the sweep can say "occupied" and its
"free" cells mean something.

Run:  python.exe -X utf8 v29_radial_occupancy2.py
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
OUT = HERE / "_v29_radial_occupancy2.json"

BASE = ROOT / "SpiRobs_v27_固定传动密封基座.step"
COVER = ROOT / "SpiRobs_v27_开放式六边形包覆附件.step"
DRIVE = ROOT / "SpiRobs_v27_M2006三电机驱动模块.step"

#: THE MOTOR'S OWN Z BAND. The M2006's casing spans z -102 .. -37.2
#: (the output tip is at z = -37.2). The chamber's wall spans
#: z -110 .. -8, so the whole band is inside the wall.
MOTOR_Z0, MOTOR_Z1 = -102.0, -37.2
CHAMBER_INNER_R = 128.0
CHAMBER_OUTER_R = 132.0
WALL_THICK = 4.0
R_CENTRE = 113.759
R_M3508 = 21.0
R_M2006 = 12.2
#: the motors' REAL azimuths, measured from the exported drive STEP
MOTOR_AZ = (-14.7692, 105.2308, 225.2308)

D_AZ = 5.0
R_PROBE = (132.0, 134.0, 136.0, 138.0, 140.0, 142.0, 145.0,
           148.0, 152.0, 156.0, 160.0)
DR = 2.0


def the_wedge(az0, az1, z0, z1, r=400.0):
    """A pie slice: the azimuth [az0, az1], the radius 0..r, z0..z1."""
    poly = [(0.0, 0.0),
            (r * math.cos(math.radians(az0)),
             r * math.sin(math.radians(az0))),
            (r * math.cos(math.radians(az1)),
             r * math.sin(math.radians(az1)))]
    return (cq.Workplane("XY").polyline(poly).close()
            .extrude(z1 - z0).val()).moved(cq.Location(cq.Vector(0, 0, z0)))


def the_band_box(z0, z1):
    """A box spanning z0..z1, everything in x and y.

    *** `makeBox` takes the box's CENTRE, not its lower corner. ***
    """
    h = z1 - z0
    return cq.Solid.makeBox(1200.0, 1200.0, h, cq.Vector(0, 0, (z0 + z1) / 2.0))


def main() -> int:
    t0 = time.time()
    print("=" * 78)
    print("V29: THE RADIAL OCCUPANCY IN THE MOTOR'S OWN Z BAND")
    print("=" * 78)
    print("  the motor's Z band: %.1f .. %.1f mm" % (MOTOR_Z0, MOTOR_Z1))
    print("  the motor's centre radius: %.3f mm" % R_CENTRE)
    print("  the motors' azimuths: %s"
          % ", ".join("%.3f" % a for a in MOTOR_AZ))

    obstacles = []
    for tag, path in (("base", BASE), ("cover", COVER), ("drive", DRIVE)):
        if not path.exists():
            print("  *** MISSING: %s" % path.name)
            continue
        solids = cq.importers.importStep(str(path)).solids().vals()
        print("  %-5s %s: %d solids" % (tag, path.name, len(solids)))
        obstacles += [(tag, s) for s in solids]
    print("  the obstacles: %d solids in all" % len(obstacles))

    # ---- the prefilter --------------------------------------------
    live = []
    for tag, s in obstacles:
        b = s.BoundingBox()
        if b.zmax < MOTOR_Z0 - 1.0 or b.zmin > MOTOR_Z1 + 1.0:
            continue
        r_max = max(abs(b.xmin), abs(b.xmax), abs(b.ymin), abs(b.ymax))
        if r_max < 100.0:
            continue
        live.append((tag, s))
    print("  after the box prefilter: %d solids reach the motor's band"
          % len(live))
    for tag, s in live:
        b = s.BoundingBox()
        print("     %-5s r_max %8.3f  z %8.2f .. %8.2f  vol %10.1f"
              % (tag, max(abs(b.xmin), abs(b.xmax), abs(b.ymin),
                          abs(b.ymax)), b.zmin, b.zmax, s.Volume()))

    # ---- trim each solid to the band ONCE ------------------------
    band = the_band_box(MOTOR_Z0, MOTOR_Z1)
    banded = []
    for tag, s in live:
        try:
            b = s.intersect(band)
            if b.Volume() > 1e-6:
                banded.append((tag, b))
        except Exception:
            continue
    print("  the solids that survive the Z band: %d" % len(banded))

    # ---- the sweep ------------------------------------------------
    print()
    print("  THE SWEEP (a trimmed boolean per solid per azimuth)")
    results = {}
    header = "    az  " + "".join("%7.0f" % r for r in R_PROBE)
    print(header)
    print("    " + "-" * (len(header) - 4))

    annuli = {}
    for r in R_PROBE:
        annuli[r] = (cq.Solid.makeCylinder(r + DR, MOTOR_Z1 - MOTOR_Z0,
                                           cq.Vector(0, 0, MOTOR_Z0))
                     .cut(cq.Solid.makeCylinder(r, MOTOR_Z1 - MOTOR_Z0,
                                                cq.Vector(0, 0, MOTOR_Z0))))

    for az in range(0, 360, int(D_AZ)):
        wedge = the_wedge(az - D_AZ / 2, az + D_AZ / 2, MOTOR_Z0, MOTOR_Z1)
        row = []
        for r in R_PROBE:
            annulus = annuli[r]
            vol = 0.0
            for tag, s in banded:
                try:
                    v = s.intersect(wedge).intersect(annulus).Volume()
                except Exception:
                    continue
                if v > 0.02:
                    vol += v
            row.append(vol > 0.02)
        results[az] = row
        mark = ""
        for m in MOTOR_AZ:
            if abs((az - m + 180.0) % 360.0 - 180.0) <= D_AZ:
                mark = "  <== A MOTOR"
        print("  %3d %s%s" % (az, "".join("     X" if v else "     ."
                                         for v in row), mark))

    # ---- the room at each motor -----------------------------------
    print()
    print("  THE ROOM AT EACH MOTOR")
    rooms = {}
    need_m3508 = R_CENTRE + R_M3508
    need_m2006 = R_CENTRE + R_M2006
    for m in MOTOR_AZ:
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
        deepest = max(blocked) if blocked else None
        rooms[m] = {"the_blocked": sorted(set(blocked)),
                    "the_first_free": first_free,
                    "the_deepest_blocked": deepest}
        print("     the motor at %8.3f deg: the blocked radii %s"
              % (m, sorted(set(blocked))))
        print("                      the first free radius %s"
              % (first_free if first_free else "none probed"))
        if first_free is not None:
            inner = first_free - WALL_THICK
            print("                      the wall's inner face may reach "
                  "r %7.3f" % inner)
            print("                      the M3508 needs %8.3f -> %s"
                  % (need_m3508, "FITS" if inner >= need_m3508
                     else "SHORT by %.3f mm" % (need_m3508 - inner)))
            print("                      the M2006 needs %8.3f -> %s"
                  % (need_m2006, "FITS" if inner >= need_m2006
                     else "SHORT by %.3f mm" % (need_m2006 - inner)))

    # ---- the NEGATIVE CONTROL ------------------------------------
    print()
    print("  THE NEGATIVE CONTROL")
    plate_band = (cq.Solid.makeCylinder(127.0, MOTOR_Z1 - MOTOR_Z0,
                                        cq.Vector(0, 0, MOTOR_Z0))
                  .cut(cq.Solid.makeCylinder(125.0, MOTOR_Z1 - MOTOR_Z0,
                                             cq.Vector(0, 0, MOTOR_Z0))))
    hits = 0.0
    for az in range(0, 360, 10):
        w = the_wedge(az - 5.0, az + 5.0, MOTOR_Z0, MOTOR_Z1)
        for tag, s in banded:
            try:
                hits += s.intersect(w).intersect(plate_band).Volume()
            except Exception:
                continue
    print("     the sweep's hit volume in the drive plate's own band "
          "r 125..127: %.1f mm3" % hits)
    ctrl_ok = hits > 100.0
    print("     the sweep CAN report an occupied cell: %s" % ctrl_ok)

    OUT.write_text(json.dumps({
        "the_motor_z_band": [MOTOR_Z0, MOTOR_Z1],
        "the_motor_azimuths_deg": list(MOTOR_AZ),
        "the_probe_radii": list(R_PROBE),
        "the_sweep": {str(k): v for k, v in results.items()},
        "the_rooms": {str(k): v for k, v in rooms.items()},
        "the_live_solids": len(live),
        "the_negative_control_hits_mm3": hits,
        "the_negative_control_ok": ctrl_ok,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print("  written: %s   (%.1f s)" % (OUT.name, time.time() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
