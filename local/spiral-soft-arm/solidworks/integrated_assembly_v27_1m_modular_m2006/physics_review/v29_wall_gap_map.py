"""WHERE IS THE 5.0006 mm? AND IS THE WALL FREE TO BULGE?

THE SITUATION, AS MEASURED
---------------------------
`v29_motor_chamber_measure.py` established, on the real solids:

    the chamber's wall          a ring, r 128.0 .. 132.0, z -110 .. -8
    the wall's nearest neighbour in the base   5.0006 mm away
    the motor's centre          r 113.759
    the M3508's casing edge     r 134.759
    -> the wall's inner face must move out by 7.759 mm (with 1 mm of
       clearance) and only 5.00 mm is there.

*** BUT 5.00 mm IS THE MINIMUM OVER THE WHOLE PERIMETER. *** The
question that decides the design is: **where** is it? If the 5 mm
gap is at an azimuth where no motor sits, then the wall can be made
LOCAL -- a bulge at the three motor azimuths -- and the cover never
has to change.

*** AND THE MOTOR'S RADIAL POSITION IS NOT FREE. *** From
`drive_and_base.py`:

    motor_center = radial * tendon_tangent_radius_mm
                 + tangent * (-motor_tangent_offset_mm)
                = radial * 110.0 + tangent * (-29.0)

The motor's RADIAL coordinate is exactly the tendon tangent radius
(110.0). That is what the bevel gear pair needs: the motor's vertical
axis must pass through the apex, which lies ON the wet shaft's axis,
and the wet shaft's axis is at radial 110. So:

    the motor's radius = hypot(110, offset) >= 110  for ANY offset

*** THERE IS NO OFFSET THAT PUTS THE MOTOR INSIDE r = 113.759. *** The
motor cannot be moved inboard. The wall MUST move out. The only
question is how far, and what pays for it.

THIS SCRIPT ANSWERS:
  1. WHERE is the 5.00 mm gap -- at which azimuth and Z, and to which
     solid?
  2. For each of the three motor azimuths, how much radial room is
     there in the motor's Z band?
  3. Could the wall be made LOCAL (bulging only at the motors)?
  4. What would the whole thing cost if the cover had to grow?

Run:  python.exe -X utf8 v29_motor_chamber_measure.py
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
from OCP.BRepExtrema import BRepExtrema_DistShapeShape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "_v29_wall_gap_map.json"

BASE = ROOT / "SpiRobs_v27_固定传动密封基座.step"
DRIVE = ROOT / "SpiRobs_v27_M2006三电机驱动模块.step"

MOTOR_ANGLES = (0.0, 120.0, 240.0)
MOTOR_Z0, MOTOR_Z1 = -102.0, -54.2      # the motor's real Z band
WALL_INNER, WALL_OUTER = 128.0, 132.0
R_CENTRE = 113.759
R_M3508 = 21.0


def the_ring(inner_r, outer_r, z0, z1):
    outer = cq.Solid.makeCylinder(outer_r, z1 - z0, cq.Vector(0, 0, z0))
    inner = cq.Solid.makeCylinder(inner_r, z1 - z0 + 2.0,
                                  cq.Vector(0, 0, z0 - 1.0))
    return outer.cut(inner)


def the_gap_and_point(wall, other):
    """The distance and the closest point's coordinates."""
    d = BRepExtrema_DistShapeShape(wall.wrapped, other.wrapped)
    d.Perform()
    dist = d.Value()
    pt = None
    try:
        p = d.PointOnShape2(1)
        pt = [round(p.X(), 3), round(p.Y(), 3), round(p.Z(), 3)]
    except Exception:
        pass
    return dist, pt


def main() -> int:
    print("=" * 78)
    print("V29: WHERE IS THE GAP? CAN THE WALL BULGE LOCALLY?")
    print("=" * 78)

    base = cq.importers.importStep(str(BASE))
    bsolids = base.solids().vals()

    # the wall: the ring at 128..132, z < -100
    wall = None
    for sol in bsolids:
        b = sol.BoundingBox()
        r_max = max(abs(b.xmin), abs(b.xmax), abs(b.ymin), abs(b.ymax))
        if 131.0 < r_max < 133.0 and b.zmin < -100:
            wall = sol
            break
    if wall is None:
        print("  *** THE WALL WAS NOT FOUND. NO CONCLUSION IS PUBLISHED. ***")
        return 1
    wb = wall.BoundingBox()
    print()
    print("  THE WALL: r 128..132, z %.1f..%.1f, vol %.1f mm3"
          % (wb.zmin, wb.zmax, wall.Volume()))

    # ---- 1. the neighbours, sorted by how close they are ---------
    print()
    print("  1. THE WALL'S NEIGHBOURS, BY GAP")
    others = []
    for sol in bsolids:
        if sol is wall:
            continue
        try:
            d, pt = the_gap_and_point(wall, sol)
        except Exception:
            continue
        if d < 60.0:
            others.append((d, sol, pt))
    others.sort(key=lambda t: t[0])
    for d, sol, pt in others[:10]:
        b = sol.BoundingBox()
        az = None
        if pt:
            az = math.degrees(math.atan2(pt[1], pt[0])) % 360.0
        print("     gap %8.4f mm  at r %8.3f, z %8.2f, az %s  vol %11.1f"
              % (d, math.hypot(pt[0], pt[1]) if pt else -1,
                 pt[2] if pt else -1,
                 ("%7.2f deg" % az) if az is not None else "     -",
                 sol.Volume()))
        print("            %s" % sol.label[:70])

    # ---- 2. the gap as a function of azimuth, in the motor's band -
    print()
    print("  2. THE GAP BY AZIMUTH, IN THE MOTOR'S Z BAND")
    print("     (a wall rotated to each azimuth, then the nearest other "
          "solid)")
    by_az = {}
    for az_deg in range(0, 360, 5):
        rad = math.radians(az_deg)
        # a test wall rotated so that its "closest" direction is the
        # azimuth under test -- but the wall is axisymmetric, so what
        # matters is the OTHER solids' radial extent at that azimuth
        best = None
        for d, sol, pt in others:
            if pt is None:
                continue
            p_az = math.degrees(math.atan2(pt[1], pt[0])) % 360.0
            delta = abs((p_az - az_deg + 180.0) % 360.0 - 180.0)
            if delta <= 12.0:            # within the 10.6 deg motor half-angle
                if best is None or d < best[0]:
                    best = (d, sol)
        by_az[az_deg] = best[0] if best else None

    for az_deg in range(0, 360, 30):
        row = []
        for a in (az_deg, az_deg + 5, az_deg + 10):
            v = by_az.get(a)
            row.append("%8.3f" % v if v is not None else "       -")
        mark = ""
        for m in MOTOR_ANGLES:
            if abs((az_deg - m + 180.0) % 360.0 - 180.0) <= 10:
                mark = "  <== a MOTOR is here"
        print("     az %3d deg: %s %s" % (az_deg, " ".join(row), mark))

    # ---- 3. the decisive number: the radial room AT the motors ----
    print()
    print("  3. THE RADIAL ROOM AT EACH MOTOR'S AZIMUTH")
    motor_results = []
    for m in MOTOR_ANGLES:
        near = []
        for d, sol, pt in others:
            if pt is None:
                continue
            p_az = math.degrees(math.atan2(pt[1], pt[0])) % 360.0
            delta = abs((p_az - m + 180.0) % 360.0 - 180.0)
            if delta <= 10.6:      # the motor's own half-angle
                near.append((d, sol, pt, p_az))
        near.sort(key=lambda t: t[0])
        print("     the motor at %5.1f deg:" % m)
        if not near:
            print("       nothing within 10.6 deg -- the wall is FREE here")
            motor_results.append({"the_angle": m, "the_room_mm": None})
            continue
        for d, sol, pt, p_az in near[:4]:
            print("       gap %8.4f mm  the material at r %8.3f  "
                  "(az %6.2f, z %8.2f)"
                  % (d, math.hypot(pt[0], pt[1]), p_az, pt[2]))
        motor_results.append({
            "the_angle": m,
            "the_room_mm": near[0][0],
            "the_material_r": math.hypot(near[0][2][0], near[0][2][1]),
        })

    # ---- 4. so: can the wall bulge? ------------------------------
    print()
    print("  4. CAN THE WALL BULGE AT THE MOTORS?")
    need_inner = R_CENTRE + R_M3508 + 1.0
    print("     the wall's inner face must reach      r %8.3f mm"
          % need_inner)
    print("     the wall's outer face (a 4 mm wall)   r %8.3f mm"
          % (need_inner + 4.0))
    ok = True
    for mr in motor_results:
        room = mr["the_room_mm"]
        if room is None:
            print("     the motor at %5.1f deg: FREE -- a local bulge works"
                  % mr["the_angle"])
            continue
        avail = WALL_OUTER + room
        fits = avail >= need_inner + 4.0
        ok = ok and fits
        print("     the motor at %5.1f deg: the room is %6.3f mm, so the "
              "wall's outer face may reach r %8.3f -- %s (needs %.3f)"
              % (mr["the_angle"], room, avail,
                 "FITS" if fits else "SHORT", need_inner + 4.0))

    OUT.write_text(json.dumps({
        "the_others": [{"the_gap_mm": round(d, 4),
                        "the_point": pt,
                        "the_label": sol.label}
                       for d, sol, pt in others[:20]],
        "the_by_azimuth": {str(k): v for k, v in by_az.items()},
        "the_motor_rooms": motor_results,
        "the_need_inner_r": need_inner,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print("  written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
