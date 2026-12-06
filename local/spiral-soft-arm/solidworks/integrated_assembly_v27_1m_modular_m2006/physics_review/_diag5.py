"""Where exactly is the axial gap between consecutive units?"""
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
units = arm.unit_bodies

print("=== the unit polygon's own x extent vs the arm2d unit's x extent ===")
for j in (0, 1, 21, 42):
    u = arm2d.units[j]
    px = [p[0] for p in u.poly]
    print("  j=%2d arm2d x %8.3f..%8.3f   polygon x %8.3f..%8.3f" %
          (j, u.x_start, u.x_end, min(px), max(px)))

print("\n=== the unit polygon's radial profile ===")
for j in (0, 21, 42):
    u = arm2d.units[j]
    print("  j=%2d poly (x,r):" % j)
    for p in u.poly:
        print("      x=%9.4f  y=%9.4f" % (p[0], p[1]))

print("\n=== the core column radius actually built, per unit ===")
for j in (0, 1, 21, 42):
    u = arm2d.units[j]
    # sample the body's radius along the axis near the unit's ends
    for tag, x in (("start", u.x_start + 0.05), ("end", u.x_end - 0.05)):
        cyl = (cq.Workplane("XY").circle(3.0).extrude(0.1).val()
               .rotate((0,0,0),(0,1,0),90).translate((x-0.05,0,0)))
        inter = units[j].intersect(cyl)
        print("  j=%2d %-5s x=%8.3f  material within r=3: %8.4f mm3"
              % (j, tag, x, inter.Volume()))
