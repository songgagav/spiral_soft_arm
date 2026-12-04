import math
import _v29_cad as cad
import v29_arm, v29_print_segments as ps

lay = v29_arm.solve_with_core(verbose=False)
plan, _, _ = ps.the_segments(lay)
prof = cad.lay_section_profile()

def sec_radius(az, r_max):
    th = az % 360.0; i = int(th); f = th - i
    r0 = prof[i][1]; r1 = prof[(i+1) % 360][1]
    return (r0 + f*(r1-r0)) * r_max

for jt in ps.the_joints(lay, plan):
    seg = [s for s in plan if abs(s.x_end-jt["the_x_mm"])<1e-6][0]
    u = lay.unit(seg.unit_last)
    x = jt["the_x_mm"]
    core_r = lay.core_radius_at(x)
    bore = lay.bore_radius_at(x)
    chan_in = ps.the_channel_axis(lay,x)-ps.the_channel_radius(lay,x)
    r_flat = min(sec_radius(a,u.r_out_max) for a in (60,180,300))
    r_lobe = min(sec_radius(a,u.r_out_max) for a in (0,120,240))
    print("joint %s  u=%d" % (jt["the_joint_between"], seg.unit_last))
    print("   r_max %.3f  flat %.3f  lobe %.3f  core %.3f  bore %.3f  chan_in %.3f"
          % (u.r_out_max, r_flat, r_lobe, core_r, bore, chan_in))
    # the pin needs: a bite into the spigot of 3 mm, so the pin's inner
    # end at r = spigot_r - 3, and it must clear the core: r_in >= core+1
    # so spigot_r >= core + 4 = the ring must be at least 4 mm wide
    print("   the spigot's ring must be >= 4 mm wide -> socket_r >= %.3f (core+4+0.3)" % (core_r+4.3))
    print("   but the flat is only %.3f  -> CONFLICT: %s" % (r_flat, "YES" if core_r+4.3 > r_flat else "no"))
