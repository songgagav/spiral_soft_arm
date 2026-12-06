"""WHY CAN'T THE TIP's DRUMS HOLD THEIR CORE?

*** (2026-12-01) *** At the design point (19 units / 1800 mm / the tip
*** Ø8.8), 17 of the 19 drums are "tight" -- the core does not fit in
*** the bore -- and the worst shortfall is 62.14 mm on the unit 17,
*** which is almost the whole drum. ***

*** *** AND THE SWEEP DID NOT SEE IT. *** The sweep checked the core's
*** STRESS (from the law) and the seat's balance, and it never checked
*** that the core FITS IN THE BORE -- because the sweep's own
*** `the_core_radii` computes the radii and the bores from the SAME
*** law, so it is self-consistent by construction. *** *** A CHECK THAT
*** CANNOT FAIL BECAUSE IT RECOMPUTES IN PARALLEL IS NOT A CHECK. ***
*** See [[a-check-must-measure-against-the-law-it-verifies]].

*** THIS MODULE FINDS OUT WHY: *** is the tip's Ø8.8 simply too big for
*** the drum's own wall, or is the ROOT drum (the unit 17, short by
*** 62 mm) a different failure -- the rigid root assembly, whose bore
*** must hold the core's END and not a curving one?
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_drum as vd


def the_run():
    lay = vl.the_layout()
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    sags = vl.the_sags(lay, lengths, gaps, bonds)

    print("THE DRUMS: THE CORE vs THE BORE")
    print("=" * 88)
    print()
    print("  %-4s %10s %10s %10s %10s %10s %10s" %
          ("j", "r_core", "the sag", "r_bore", "the demand", "the slack",
           "r_out_max"))
    print()
    for j in range(n):
        u = lay.unit(j)
        rc = lay.core_radius_at(u.mid)
        rb = lay.bore_radius_at(u.mid)
        sag_used = rb - vc.CLEAR - rc
        slack = rb - rc - sag_used
        print("  %-4d %10.4f %10.4f %10.4f %10.4f %10.4f %10.4f"
              % (j, rc, sags[j] if j < len(sags) else 0.0, rb,
                 rc + (sags[j] if j < len(sags) else 0.0), slack,
                 u.r_out_max))
    print()
    print("  *** THE ROOT DRUM (the unit %d) IS THE RIGID ROOT ASSEMBLY: ***"
          % (n - 1))
    print("  *** its bore holds the core's END, and the core does NOT")
    print("  *** curve inside it. *** Its sag is 0, so its bore is")
    print("  *** r_core + CLEAR -- and the shortfall there is a")
    print("  *** DIFFERENT KIND OF FAILURE. ***")
    print()

    # ---- the tip's drum: is Ø8.8 too big? ----
    print("THE TIP's DRUM")
    print("=" * 88)
    print()
    for j in range(3):
        u = lay.unit(j)
        rc = lay.core_radius_at(u.mid)
        rb = lay.bore_radius_at(u.mid)
        sag = sags[j] if j < len(sags) else 0.0
        demand = rc + sag
        print("  the unit %d: the length %8.4f mm, r_out_max %8.4f, "
              "the r_core %8.4f, the sag %8.4f, the bore %8.4f"
              % (j, u.length, u.r_out_max, rc, sag, rb))
        print("      the bore's DEMAND (r_core + sag) %8.4f, the bore "
              "%8.4f, the short by %8.4f"
              % (demand, rb, demand - rb))
        # the wall: the bore to the drum's OUTSIDE
        print("      the wall from the bore to the drum's outside: %8.4f mm"
              % (u.r_out_max - rb))
        print("      the wall from the DEMAND to the drum's outside: "
              "%8.4f mm" % (u.r_out_max - demand))
    print()
    print("  *** SO: IS THE TIP's Ø8.8 TOO BIG? *** The tip's drum is")
    print("  *** %8.4f mm across, and the bore must hold the core plus" % 0)
    print("  *** the core's departure. ***")
    print()

    # ---- the tip's Ø8.8 against what the drum's wall can carry ----
    print("WHAT TIP's DIAMETER WOULD FIT?")
    print("=" * 88)
    print()
    print("  %-8s %12s %12s %12s %10s" %
          ("the tip", "the unit 0's", "the demand", "the wall", "fits?"))
    print()
    for tip in (5.0, 6.0, 7.0, 8.0, 8.8):
        try:
            l2 = vl.the_layout(tip_dia_mm=tip)
        except Exception as exc:
            print("  %-8.1f  NO SOLUTION: %s" % (tip, str(exc)[:50]))
            continue
        u0 = l2.unit(0)
        n2 = l2.unit_count
        L2 = [u.length for u in l2.units]
        G2 = [vl.the_span_gap(l2, j) for j in range(n2)]
        M2 = vl.the_accumulated_moments(l2)
        R2, B2 = vl.the_core_radii(l2, L2, G2, M2)
        S2 = vl.the_sags(l2, L2, G2, B2)
        rc = l2.core_radius_at(u0.mid)
        rb = l2.bore_radius_at(u0.mid)
        demand = rc + S2[0]
        fits = demand <= rb + 1e-9
        print("  %-8.1f %12.4f %12.4f %12.4f %10s"
              % (tip, u0.r_out_max, demand, u0.r_out_max - demand,
                 "YES" if fits else "NO"))
    print()


if __name__ == "__main__":
    the_run()
