import math
import _v29_cad as cad
import v29_arm, v29_print_segments as ps

lay = v29_arm.solve_with_core(verbose=False)
plan, _, _ = ps.the_segments(lay)
prof = cad.lay_section_profile()
n = len(prof)
def sec_r(az, r_max):
    th = az % 360.0; i = int(th); f = th - i
    return (prof[i][1] + f*(prof[(i+1)%n][1]-prof[i][1])) * r_max

# A TRANSVERSE PIN through two lobes: it crosses the section at an
# azimuth, entering one lobe and exiting the opposite one. But the
# CORE is a continuous rod at the centre, so a pin through the
# centre is forbidden. The pin can cross the FLAT side (the gap
# between two lobes) instead: from the lobe at 0 deg, across the
# flat at 60/180/300, to the lobe at 120 deg. The chord between two
# lobes' centres passes at a distance from the axis.
print("A chord from the lobe at 0 deg to the lobe at 120 deg passes")
print("at a distance of r_lobe*sin(60) = 0.866*r_lobe from the axis.")
print("The core's radius is 3.086..7.921, so the chord clears the core")
print("only if 0.866*r_lobe > core + 1 + pin_r.\n")
for jt in ps.the_joints(lay, plan):
    seg = [s for s in plan if abs(s.x_end-jt["the_x_mm"])<1e-6][0]
    u = lay.unit(seg.unit_last)
    x = jt["the_x_mm"]
    core_r = lay.core_radius_at(x)
    lobe = min(sec_r(a, u.r_out_max) for a in (0,120,240))
    flat = min(sec_r(a, u.r_out_max) for a in (60,180,300))
    d = 0.866*lobe
    need = core_r + 1.0 + 3.0
    print("joint %s: lobe %.3f flat %.3f core %.3f -> the chord is %.3f from the axis, need %.3f  %s"
          % (jt["the_joint_between"], lobe, flat, core_r, d, need, "OK" if d > need else "IMPOSSIBLE"))
