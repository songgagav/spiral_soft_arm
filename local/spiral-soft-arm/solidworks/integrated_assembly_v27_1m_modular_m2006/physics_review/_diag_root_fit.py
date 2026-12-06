"""DOES THE CORE FIT IN THE ROOT DRUM?

*** (2026-12-01) *** THE CORRECTED MEASUREMENT SAYS: *** the layout's
*** profile is ADEQUATE at every drum (the margin runs +0.37 mm at the
*** tip to +1.23 mm at the drum 49) **except the drum 50, which is
*** 22.21 mm SHORT**. *** So the defect is LOCAL, not global -- and my
*** earlier "too thin everywhere" was my own arithmetic error, since
*** `the_arc_envelope` already includes `r_core`. ***

*** AND THE MEASUREMENT OF THE CORE's DEPARTURE SAYS: *** the
*** departure grows monotonically along the arm -- 1.78 mm at the drum
*** 0's root face, 25.07 mm at the drum 50's -- because each drum's
*** drums are LONGER toward the root, and the sag is `R*(1-cos a1)`
*** with `R` set by the drum's length. *** And the root drum is
*** modelled as "no span, so no sag, straight core ON ITS OWN AXIS". ***

*** *** SO THE QUESTION IS: *** the core's centreline arrives at the
*** root joint 25.07 mm off the drum 50's axis -- and the root drum's
*** bore is only 15.29 mm. *** DOES THE CORE FIT IN THE ROOT DRUM? ***
*** This measures the core's centreline's distance from the ROOT
*** DRUM's own AXIS LINE, at the root drum's tip face, and compares it
*** with the root drum's bore. *** If the core does not fit, then the
*** root drum's profile is 40 mm too thin there, and the V30's root
*** assembly cannot accept the arm's core at all. *** See
*** [[the-bore-law-was-sized-for-the-core-straight]].
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_drum as vd
import v29_arm
from v30_spine import Spine


def the_perp(px, py, ax, ay, dx, dy):
    vx, vy = px - ax, py - ay
    t = vx * dx + vy * dy
    cx, cy = ax + t * dx, ay + t * dy
    return math.hypot(px - cx, py - cy), t


def the_run():
    lay = vl.the_layout()
    spine = Spine(lay)
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    D = [spine.the_drum(j) for j in range(n)]

    print("DOES THE CORE FIT IN THE ROOT DRUM?")
    print("=" * 96)
    print()

    # the root drum's axis and its tip face
    droot = D[n - 1]
    p_root = (droot["p_tip"][0], droot["p_tip"][1])
    ang_root = droot["ang"]
    dxr, dyr = math.cos(ang_root), math.sin(ang_root)
    u_root = lay.unit(n - 1)
    lb = lay.bore_radius_at(u_root.mid)
    rc_root = radii[n - 1]

    print("THE ROOT DRUM (the drum %d):" % (n - 1))
    print("   the tip face's centre %11.4f %11.4f" % p_root)
    print("   the axis's heading %11.4f deg" % math.degrees(ang_root))
    print("   the length %11.4f mm, r_out_max %11.4f mm"
          % (u_root.length, u_root.r_out_max))
    print("   the bore %11.4f mm, the core's radius %11.4f mm"
          % (lb, rc_root))
    print()

    # the core's centreline: the polyline through the tip-face centres
    print("THE CORE's CENTRELINE vs THE ROOT DRUM's AXIS")
    print()
    print("  %3s %14s %14s %14s %10s" %
          ("j", "the centre", "the offset", "the core's", "the fit"))
    print("  %3s %14s %14s %14s %10s" %
          ("", "line's pt", "from the root", "outer radius", ""))
    print()
    worst = 0.0
    for j in range(n):
        p = (D[j]["p_tip"][0], D[j]["p_tip"][1])
        off, t = the_perp(p[0], p[1], p_root[0], p_root[1], dxr, dyr)
        outer = off + radii[j]
        fit = "OK" if outer <= lb else "*** NO FIT"
        if outer > worst:
            worst = outer
        if j % 8 == 0 or j >= n - 4:
            print("  %3d %14.4f %14.4f %14.4f %10s"
                  % (j, t, off, outer, fit))
    print()
    print("*** THE CORE's OUTERMOST POINT vs THE ROOT DRUM's BORE "
          "(%.4f mm): the worst %.4f mm ***" % (lb, worst))
    print("*** THE CORE OVERHANGS THE ROOT DRUM's BORE BY %.4f mm. ***"
          % (worst - lb))
    print()

    # the ROOT JOINT: the drum 50's core arrives at the root face
    p50 = (D[n - 2]["p_tip"][0], D[n - 2]["p_tip"][1])
    L50 = lay.unit(n - 2).length
    seg = math.hypot(p_root[0] - p50[0], p_root[1] - p50[1])
    f = min(1.0, max(0.0, L50 / max(1e-9, seg)))
    px = p50[0] + f * (p_root[0] - p50[0])
    py = p50[1] + f * (p_root[1] - p50[1])
    off50, t50 = the_perp(px, py, p_root[0], p_root[1], dxr, dyr)
    print("THE ROOT JOINT: the drum %d's core's centreline at the root "
          "face" % (n - 2))
    print("   the centre %11.4f %11.4f" % (px, py))
    print("   the offset from the ROOT DRUM's axis %11.4f mm" % off50)
    print("   the core's outer radius there %11.4f mm"
          % (off50 + radii[n - 2]))
    print("   the root drum's bore %11.4f mm" % lb)
    print("   *** %s ***"
          % ("IT FITS" if off50 + radii[n - 2] <= lb
             else "IT DOES NOT FIT -- the overhang is %.4f mm"
             % (off50 + radii[n - 2] - lb)))
    print()

    # -- and what the root drum's profile actually is
    print("THE ROOT DRUM's PROFILE, STATION BY STATION")
    print()
    print("  %12s %12s %12s %12s" %
          ("x_local", "the profile", "the bore", "the material"))
    print()
    for xl in u_root.stations():
        prof = u_root.outer_radius(xl)
        print("  %12.4f %12.4f %12.4f %12.4f"
              % (xl, prof, lb, prof - lb))
    print()


if __name__ == "__main__":
    the_run()
