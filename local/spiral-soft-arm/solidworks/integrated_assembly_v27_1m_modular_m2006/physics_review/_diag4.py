"""Where are the hexagonal flats, measured?"""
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
u = arm.arm2d.units[30]
x = (u.x_start + u.x_end) / 2.0
body = arm.unit_bodies[30]
bb = body.BoundingBox()
size = max(bb.xlen, bb.ylen, bb.zlen) * 4
box = cq.Workplane("XY").box(size, size, size, centered=(True,)*3).translate((x, 0, 0))
sec = body.intersect(box.val())
print("section volume %.2f  solids %d" % (sec.Volume(), len(sec.Solids())))
# outer radius vs azimuth, by ray casting: intersect a thin wedge
print("\n  az    vol(mm3)   r_max")
for i in range(72):
    az0 = i * 5.0
    w = (cq.Workplane("XY").polyline([
            (60*math.cos(math.radians(az0)), 60*math.sin(math.radians(az0))),
            (60*math.cos(math.radians(az0+5)), 60*math.sin(math.radians(az0+5))),
            (0.05*math.cos(math.radians(az0+5)), 0.05*math.sin(math.radians(az0+5))),
            (0.05*math.cos(math.radians(az0)), 0.05*math.sin(math.radians(az0))),
        ]).close().extrude(0.6).val()
         .rotate((0,0,0),(0,1,0),90).translate((x-0.3,0,0)))
    inter = sec.intersect(w)
    v = inter.Volume()
    rm = 0.0
    for f in inter.Faces():
        for vv in f.Vertices():
            rm = max(rm, math.hypot(vv.Y, vv.Z))
    print("  %5.1f  %9.2f  %7.3f" % (az0, v, rm))
