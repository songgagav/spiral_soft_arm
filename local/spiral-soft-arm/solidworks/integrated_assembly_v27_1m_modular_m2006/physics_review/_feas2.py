import math
import _v29_cad as cad
import v29_arm, v29_print_segments as ps

lay = v29_arm.solve_with_core(verbose=False)
plan, _, _ = ps.the_segments(lay)
prof = cad.lay_section_profile()
n = len(prof)

def sec_r(az, r_max):
    th = az % 360.0; i = int(th); f = th - i
    r0 = prof[i][1]; r1 = prof[(i+1) % n][1]
    return (r0 + f*(r1-r0)) * r_max

FLAT = (60.0, 180.0, 300.0)
for jt in ps.the_joints(lay, plan):
    seg = [s for s in plan if abs(s.x_end-jt["the_x_mm"])<1e-6][0]
    u = lay.unit(seg.unit_last)
    x = jt["the_x_mm"]
    core_r = lay.core_radius_at(x)
    rate = jt["the_taper_rate_mm_per_mm"]
    flat_r = min(sec_r(a, u.r_out_max) for a in FLAT)
    surf30 = sec_r(30.0, u.r_out_max)
    # the cavity's root end, if the drum is hollowed
    span = cad.the_cavity_span(lay, seg.unit_last)
    cav_end = span[1] if span else None
    # the full-radius region: the rebuilt root cylinder + the plateau
    plateau_end_mat = u.cone_b - u.trim_a
    cyl_len = u.length - plateau_end_mat
    if cav_end is not None:
        depth_cap = x - cav_end
        depth_why = "the cavity's root end"
    else:
        depth_cap = u.length - (u.cone_a - u.trim_a)
        depth_why = "the plateau's start (solid drum)"
    # the flat's limit on the socket's mouth
    for wall in (0.5,):
        R_mouth_max = flat_r - wall
        print("joint %s  u=%d" % (jt["the_joint_between"], seg.unit_last))
        print("   core %.3f  flat %.3f  surf@30 %.3f  cyl_len %.3f  depth_cap %.3f (%s)"
              % (core_r, flat_r, surf30, cyl_len, depth_cap, depth_why))
        # for depth = 5 (the minimum engagement), the ring at the bottom
        for depth in (5.0, min(depth_cap, 8.0)):
            R_mouth = R_mouth_max
            R_far = R_mouth - rate*depth
            ring = R_far - 0.3 - core_r
            bite = ring - 1.0
            print("      depth %.2f: R_mouth %.3f R_far %.3f ring %.3f bite %.3f %s"
                  % (depth, R_mouth, R_far, ring, bite,
                     "OK" if bite >= 3.0 else ("thin" if bite > 0 else "IMPOSSIBLE")))
