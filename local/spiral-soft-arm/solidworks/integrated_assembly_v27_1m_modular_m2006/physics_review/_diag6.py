"""Unambiguous cross-section map: point-in-solid on a polar grid.

A small sphere is placed at (x, r*cos(az), r*sin(az)) and tested against
the unit's solid. az is measured from +Y toward +Z, which is the same
convention as the cable holes and the flats.
"""
import math, sys
import cadquery as cq
from v28_build import CORE_SCALE, Dovetail, build_arm
from v28_design import core_profile_uniform_curl, solve_for_target

FROZEN = dict(length_mm=1000.0, root_drum_radius_mm=60.0, tip_drum_radius_mm=2.5,
              dtheta_deg=30, p=0.5, elastic_percent=1.0)

lay = solve_for_target(**FROZEN)
dw = Dovetail(width_mm=12.0, height_mm=4.0, length_mm=16.0, clearance_mm=0.2)
core_radii = core_profile_uniform_curl(lay, scale=CORE_SCALE)
armb = build_arm(layout=lay, segment_target_mm=250.0, wall_thickness_mm=1.2,
                 dovetail=dw, core_radii=core_radii)
arm = armb.arm
arm2d = arm.arm2d

probe = cq.Workplane("XY").sphere(0.05).val()

def inside(solid, x, r, az):
    s = probe.translate((x, r*math.cos(math.radians(az)), r*math.sin(math.radians(az))))
    try:
        return solid.intersect(s).Volume() > 1e-9
    except Exception:
        return False

for j in (30, 42):
    u = arm2d.units[j]
    x = (u.x_start + u.x_end)/2.0
    body = arm.unit_bodies[j]
    rmax = 0.0
    for az in range(0,360,3):
        r = 60.0
        while r > 0.1 and not inside(body, x, r, az):
            r -= 0.5
        rmax = max(rmax, r)
    print("\n=== unit j=%d at x=%.2f (outer radius ~%.1f) ===" % (j, x, rmax))
    print("      " + "".join("%3d" % ((a//10)%10) for a in range(0,360,6)))
    print("      " + "".join("%3d" % (a%10) for a in range(0,360,6)))
    for r in [x*0.5 for x in []]:
        pass
    rr = rmax
    while rr > 0.2:
        row = ""
        for az in range(0,360,6):
            row += "  #" if inside(body, x, rr, az+3) else "  ."
        print("r=%5.1f %s" % (rr, row))
        rr -= max(1.0, rmax/28.0)
