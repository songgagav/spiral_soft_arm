"""WHY IS THE GROOVE's VOLUME ZERO?

*** (2026-12-01) *** The loft now BUILDS but its volume is 0.0 mm3.
*** A loft of valid, non-degenerate circles cannot have zero volume,
*** so the sections must be degenerate -- most likely all at the SAME
*** point, or with a zero radius.

*** THIS MODULE MEASURES THE SECTIONS: *** their centres, their radii,
*** and the distances between consecutive centres. *** And it compares
*** the section's centre with the path's point -- because the section's
*** centre is at `r_c` from the spine, and if `r_c` came out as zero
*** the circle would be degenerate. ***
"""
import sys
import math

sys.path.insert(0, '.')

import cadquery as cq
import v29_arm
import v30_layout as vl
import v30_spine
import _v30_groove as gr


def the_run():
    lay = vl.the_layout()
    spine = v30_spine.Spine(lay)
    n = lay.unit_count
    n_stations = 25

    path = []
    for j in range(n - 1):
        sp = spine.spans[j]
        for k in range(n_stations):
            t = sp["a1"] + sp["a2"] * k / float(n_stations - 1)
            path.append((spine.the_arc_point(j, t),
                         sp["the_heading0"] + t, j, t,
                         k / float(n_stations - 1)))
    _root = spine.the_drum(n - 1)
    for k in range(n_stations):
        f = k / float(n_stations - 1)
        path.append(((_root["p_tip"][0] + _root["the_length"] * f * _root["d"][0],
                      _root["p_tip"][1] + _root["the_length"] * f * _root["d"][1]),
                     spine.tip[2], n - 1, None, f))

    print("THE SECTIONS")
    print("=" * 74)
    print()
    print("  %-5s %-5s %10s %10s %10s %10s" %
          ("i", "j", "r_c", "r_h", "the step", "the rad's L"))
    print()
    prev = None
    zero_steps = 0
    for i, (p, heading, j, t, f) in enumerate(path[:8] + path[700:730]):
        if t is None:
            x = lay.unit(j).x_start + lay.unit(j).length * f
        else:
            x = lay.unit(j).x_start + lay.unit(j).length * t / spine.TH
        r_c = v29_arm.the_channel_axis(lay, x)
        r_h = v29_arm.the_channel_radius(lay, x)
        sp = spine.spans[j] if j < len(spine.spans) else None
        if sp is not None:
            cx, cy = sp["the_centre"]
            rad = (p[0] - cx, p[1] - cy)
            L = math.hypot(*rad)
        else:
            rad = (math.cos(heading + math.pi / 2.0),
                   math.sin(heading + math.pi / 2.0))
            L = 1.0
        step = 0.0 if prev is None else math.hypot(p[0] - prev[0],
                                                   p[1] - prev[1])
        if step == 0.0:
            zero_steps += 1
        print("  %-5d %-5d %10.4f %10.4f %10.6f %10.6f"
              % (i, j, r_c, r_h, step, L))
        prev = p
    print()
    print("  the zero steps in this window: %d" % zero_steps)
    print()

    # ---- the whole path's zero steps ----------------------------------
    print("THE WHOLE PATH's ZERO STEPS")
    print("=" * 74)
    print()
    zs = []
    for i in range(1, len(path)):
        d = math.hypot(path[i][0][0] - path[i - 1][0][0],
                       path[i][0][1] - path[i - 1][0][1])
        if d < 1e-9:
            zs.append(i)
    print("  the sections: %d, the zero steps: %d" % (len(path), len(zs)))
    print("  the first 20: %s" % (zs[:20] if zs else "none"))
    print()

    # ---- the section's own geometry ------------------------------------
    print("THE SECTION's OWN GEOMETRY (the first one)")
    print("=" * 74)
    print()
    p, heading, j, t, f = path[0]
    x = lay.unit(j).x_start + lay.unit(j).length * t / spine.TH
    r_c = v29_arm.the_channel_axis(lay, x)
    r_h = v29_arm.the_channel_radius(lay, x)
    sp = spine.spans[j]
    cx, cy = sp["the_centre"]
    rad = (p[0] - cx, p[1] - cy)
    L = math.hypot(*rad)
    rad = (rad[0] / L, rad[1] / L)
    tan = (math.cos(heading), math.sin(heading))
    centre = (p[0] + r_c * rad[0], p[1] + r_c * rad[1])
    w = gr.the_section(centre, tan, rad, r_h)
    bb = w.BoundingBox()
    print("  the centre: (%.4f, %.4f)" % centre)
    print("  the radius r_h: %.4f" % r_h)
    print("  the wire's bbox: %.4f x %.4f x %.4f"
          % (bb.xlen, bb.ylen, bb.zlen))
    print("  the wire's length: %.4f" % w.Length())
    print()
    print("  *** AND THE LOFT's VOLUME: ***")
    try:
        g = gr.the_groove_solid(lay, spine, 0.0, n_stations=n_stations)
        print("      the volume: %.6f mm3" % g.Volume())
        print("      the solids: %d" % len(g.Solids()))
        bb = g.BoundingBox()
        print("      the bbox: %.3f x %.3f x %.3f"
              % (bb.xlen, bb.ylen, bb.zlen))
    except Exception as exc:
        print("      FAILED: %s" % exc)


if __name__ == "__main__":
    the_run()
