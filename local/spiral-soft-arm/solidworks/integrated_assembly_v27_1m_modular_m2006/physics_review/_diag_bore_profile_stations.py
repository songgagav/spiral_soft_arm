"""THE BORE vs THE PROFILE, PER STATION -- THE MECHANISM.

*** (2026-12-01) *** The drum 50 splits because its bore (38.95 mm) is
*** LARGER than the layout's own profile at its ROOT end (15.59 mm) --
*** the bore is 23.66 mm bigger than the material there. *** So the bore
*** cut shears the whole root end off, and what is left as a second
*** piece is the last 1.19 mm of the drum: a 48 mm^3 disc. ***

*** *** AND THE REASON IS THE SAG's SIGN: *** the sag is the core's
*** departure from the drum's AXIS, and it is MAXIMUM at the drum's
*** ROOT-ward end (where the core has been bending the longest) and
*** ZERO at the tip-ward face (where the core is bonded and straight).
*** *** BUT THE BORE IS A CONSTANT CYLINDER OF RADIUS
*** `r_core + sag + CLEAR` ALONG THE WHOLE DRUM *** -- so the bore is
*** drilled at its LARGEST value at the tip-ward face, where the core
*** is a hair's breadth from the axis. *** That is the defect: the bore
*** must FOLLOW THE CORE's CURVE, not outrun it everywhere.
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

    for J in (49, 50):
        u = lay.unit(J)
        R, a1, sag = vd.the_unit_geometry(lengths[J], gaps[J], bonds[J])
        rc = radii[J]
        r_bore = rc + sag + vd.CLEAR

        print("=" * 92)
        print("THE DRUM %d: the length %9.4f mm, r_core %8.4f, the sag "
              "%8.4f, r_bore %8.4f" % (J, u.length, rc, sag, r_bore))
        print("   the drum's own radius law: r_out_max %8.4f, cone_a %8.4f, "
              "cone_b %8.4f, cone_c %8.4f, trim_a %8.4f, trim_r %8.4f"
              % (u.r_out_max, u.cone_a, u.cone_b, u.cone_c, u.trim_a,
                 u.trim_r))
        print()
        print("  %8s %12s %12s %12s %12s" %
              ("x_local", "the profile", "the bore", "the excess",
               "the layout's bore"))
        print()
        for xl in u.stations():
            prof = u.outer_radius(xl)
            try:
                lb = lay.bore_radius_at(u.x_start + xl)
            except Exception:
                lb = float("nan")
            exc = prof - r_bore
            print("  %8.4f %12.4f %12.4f %12.4f %12.4f%s"
                  % (xl, prof, r_bore, exc, lb,
                     "   *** THE BORE IS OUTSIDE THE MATERIAL"
                     if exc < 0 else ""))
        print()

    # -- the sag's law along the drum: it is the CORE's curve, and the
    # -- core is bonded at the TIP-ward face
    print("THE CORE's CURVE, AND THE BORE THAT SHOULD FOLLOW IT")
    print()
    for J in (49, 50):
        u = lay.unit(J)
        L = lengths[J]
        G = gaps[J]
        B = bonds[J]
        R, a1, sag = vd.the_unit_geometry(L, G, B)
        rc = radii[J]
        print("THE DRUM %d: the length %8.4f, the bond %8.4f, the arc's "
              "radius %9.4f, the arc's angle %8.4f deg"
              % (J, L, B, R, math.degrees(a1)))
        print("   %8s %12s %12s %12s" %
              ("x from the bond", "the core's r", "the sag", "the bore"))
        for f in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
            # the core leaves the drum's axis: at the tip-ward face it is
            # AT the axis, and at the root-ward end it has departed by
            # the sag
            xb = B + f * (L - B)
            dep = sag * (xb - B) / max(1e-9, (L - B))
            r_here = rc + dep
            print("   %8.4f %12.4f %12.4f %12.4f"
                  % (xb, r_here, dep, r_here + vd.CLEAR))
        print("   *** THE CORRECT BORE FOLLOWS THE CORE: it is r_core at")
        print("       the bond and r_core + sag at the root end, so the")
        print("       bore's radius VARIES ALONG THE DRUM. The V30 uses a")
        print("       CONSTANT r_core + sag + CLEAR, which over-drills the")
        print("       tip-ward end by the full sag.")
        print()


if __name__ == "__main__":
    the_run()
