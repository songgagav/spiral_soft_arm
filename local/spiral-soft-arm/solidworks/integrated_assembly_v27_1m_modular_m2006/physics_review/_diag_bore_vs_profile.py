"""WHY DOES THE BORE SPLIT THE DRUM 50?

*** (2026-12-01) *** The bore cut splits the drum 50 into two pieces:
*** a 103388 mm^3 drum and a 48 mm^3 sliver. *** The bore's radius is
*** `r_core + sag + CLEAR`, and at the root the sag is 24.2 mm -- so
*** the bore is 38.95 mm while the layout's own profile was sized for a
*** bore WITHOUT the sag. *** So the bore cuts THROUGH the drum's end
*** faces and shears off a piece. ***

*** THIS MEASURES THE CONFLICT: *** the layout's profile at every
*** station against the V30's bore, and where exactly the sliver came
*** from (its bounding box). ***

*** *** AND THE FIX MUST NOT BE "MAKE THE DRUM BIGGER": *** the drum's
*** outer radius is the layout's taper law, and the moment arm -- and
*** so the whole core law -- is set by the channel at 0.89 r_out. *** So
*** the fix has to be to the BORE, not to the drum. *** And the bore's
*** own law is wrong in kind: *** the core is a CURVE inside a STRAIGHT
*** bore, and the law compensates with a CONSTANT sag added to the
*** radius everywhere -- so the tip-ward face, where the sag is zero,
*** is drilled by the sag's full amount. *** The bore should FOLLOW the
*** core's curve.
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_drum as vd
import v29_arm
from v30_spine import Spine


def the_run():
    lay = vl.the_layout()
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(lay.unit_count)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)

    print("THE BORE vs THE LAYOUT's PROFILE")
    print("=" * 100)
    print()
    print("  %3s %10s %10s %10s %10s %10s %10s %8s" %
          ("j", "the sag", "r_core", "r_bore", "the layout's",
           "the bore +", "the layout's", "the gap"))
    print("  %3s %10s %10s %10s %10s %10s %10s %8s" %
          ("", "", "", "(with sag)", "bore", "END_WALL", "min prof", ""))
    print()

    for j in range(lay.unit_count):
        u = lay.unit(j)
        if j >= lay.unit_count - 1:
            R, a1, sag = 0.0, 0.0, 0.0
        else:
            R, a1, sag = vd.the_unit_geometry(lengths[j], gaps[j], bonds[j])
        rc = radii[j]
        r_bore = rc + sag + vd.CLEAR
        # the layout's own minimum profile over the drum
        profs = [u.outer_radius(xl) for xl in u.stations()]
        p_min = min(profs)
        p_end = min(profs[0], profs[-1])
        # the layout's OWN bore (what its profile was sized for)
        try:
            lb = lay.bore_radius_at(u.mid)
        except Exception:
            lb = float("nan")
        gap = p_end - (r_bore + v29_arm.END_WALL)
        if j >= lay.unit_count - 6 or gap < 0:
            print("  %3d %10.4f %10.4f %10.4f %10.4f %10.4f %10.4f %8.4f%s"
                  % (j, sag, rc, r_bore, lb, r_bore + v29_arm.END_WALL,
                     p_end, gap,
                     "  *** THE PROFILE IS INSIDE THE BORE" if gap < 0
                     else ""))
    print()

    # -- the layout's own bore law, and how far the sag pushes it out
    print("THE LAYOUT's OWN BORE vs THE V30's BORE")
    print()
    print("  %3s %14s %14s %14s %12s" %
          ("j", "the layout's", "the V30's", "the excess", "the sag"))
    print()
    for j in range(lay.unit_count):
        u = lay.unit(j)
        if j >= lay.unit_count - 1:
            sag = 0.0
        else:
            R, a1, sag = vd.the_unit_geometry(lengths[j], gaps[j], bonds[j])
        rc = radii[j]
        try:
            lb = lay.bore_radius_at(u.mid)
        except Exception:
            lb = float("nan")
        v30b = rc + sag + vd.CLEAR
        if j % 6 == 0 or j >= lay.unit_count - 4:
            print("  %3d %14.4f %14.4f %14.4f %12.4f"
                  % (j, lb, v30b, v30b - lb, sag))
    print()

    # -- WHERE the sliver came from: the drum 50's sliver's bbox
    print("THE SLIVER's GEOMETRY (the drum 50)")
    print()
    import cadquery as cq
    import v30_cad as vcad
    u = lay.unit(50)
    lengths_ok = True
    R, a1, sag = vd.the_unit_geometry(lengths[50], gaps[50], bonds[50])
    rc = radii[50]
    r_bore = rc + sag + vd.CLEAR
    r_face = r_bore + vd.the_wall(u.r_out_max)
    s = vcad.build_the_drum(lay, 50, r_face, r_bore, use_cache=False)
    for sol in s.Solids():
        bb = sol.BoundingBox()
        print("   a piece: the volume %12.4f mm^3, x %9.4f .. %9.4f, "
              "y %9.4f .. %9.4f"
              % (sol.Volume(), bb.xmin, bb.xmax, bb.ymin, bb.ymax))
    print("   the drum's length %9.4f mm, the tip-ward face at x = 0"
          % u.length)
    print()


if __name__ == "__main__":
    the_run()
