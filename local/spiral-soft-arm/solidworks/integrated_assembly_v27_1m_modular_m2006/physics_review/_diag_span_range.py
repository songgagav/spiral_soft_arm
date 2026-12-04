"""DOES THE SPAN's FUNCTION REACH THE TARGET AT ALL, WITH A SETTLED CORE?

*** (2026-12-03) *** THE INNER LOOP EXHAUSTS ALL 60 ITERATIONS AND THE
*** SPAN's ERROR STAYS AT ABOUT 10 mm. *** `p` NEVER MOVES (it is
*** 0.391979460 to nine decimals, every iteration), *** so the BISECTION
*** IS NOT MOVING EITHER. *** AND THE LAYOUT's SPAN IS NOT THE REQUESTED
*** 1600 mm.

*** *** SO THE QUESTION IS: *** IS THERE A `p` AT WHICH THE SPAN IS
*** 1600 mm, GIVEN THE CORE's LAW? *** If the span's range over `p` does
*** NOT include 1600 mm, *** then there is no root to find, *** and the
*** bisection is being asked for something that does not exist -- *** and
*** the 10 mm residual is the SIZE OF THE MISS. ***

*** *** AND THE REASON WOULD BE PHYSICAL: *** the core's law makes the
*** core FAT (at the root, 12.3 mm of radius in a 60 mm drum), *** and
*** the bore has to clear the core PLUS the sag, *** so the trim eats
*** the drum, *** and the drum can no longer be long enough to fill
*** 1600 mm. *** THE DESIGN IS OVER-CONSTRAINED, NOT MIS-SOLVED. ***

*** SEE [[the-inner-solve-is-a-two-dimensional-fixed-point]] AND
*** [[v30-the-bore-must-follow-the-core]].
"""
import sys
import os
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v29_arm


def the_run():
    n = 36
    dtheta = 1230.0 / (n - 1)
    tip, base, length = 8.8, 120.0, 1600.0

    lay = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dtheta,
                        tip_dia_mm=tip, length_mm=length, base_dia_mm=base)
    holder = vl.the_bore_law_holder(lay)
    cached = vl.the_bore_law_cached(holder)
    core_law = vl.the_accumulated_law(lay)

    def the_span_at(pp, cc):
        sh = v29_arm._layout_shapes(1.0, base, pp, dtheta, n)
        aa = (tip / 2.0) / sh[0]["h_j"]
        return v29_arm._build(base, pp, aa, cc, cached, n, dtheta, 0.0)[1]

    # *** THE CORE THE INNER LOOP SETTLED ON. *** Take it from the
    # *** trace: the root drum's radius and the tip drum's radius, at
    # *** the units' mids. *** But THE RIGHT WAY IS TO ASK THE SOLVER:
    # *** run it and read the trace's last row's core. ***
    v29_arm.THE_TRACE = []
    v29_arm.solve(verbose=False, core_law=core_law, bore_law=cached,
                  n_units=n, dtheta_deg=dtheta, tip_dia_mm=tip,
                  length_mm=length, base_dia_mm=base)
    print("THE INNER LOOP: %d rows" % len(v29_arm.THE_TRACE), flush=True)
    print("  the last row's span err %.6f" %
          v29_arm.THE_TRACE[-1]["the_span_err"], flush=True)
    print()

    # *** NOW: THE SPAN's RANGE OVER `p`, WITH THE BARE CORE (no law)
    # *** AND WITH THE CORE'S LAW. *** THE DIFFERENCE IS THE ANSWER. ***
    print("THE SPAN's RANGE OVER p", flush=True)
    print("=" * 100, flush=True)
    print()
    print("  %10s %14s %14s" % ("the p", "the bare span",
                                "the span, the law's core"), flush=True)
    print()
    for i in range(0, 21):
        pp = 0.02 + 0.96 * i / 20.0
        try:
            s_bare = the_span_at(pp, None)
        except Exception as e:
            s_bare = float('nan')
        try:
            s_law = the_span_at(pp, _the_core(lay, core_law, n))
        except Exception as e:
            s_law = float('nan')
        print("  %10.5f %14.4f %14.4f" % (pp, s_bare, s_law), flush=True)
    return 0


def _the_core(lay, core_law, n):
    """THE CORE's RADII AT THE UNITS' MIDS, FROM THE LAYOUT."""
    units = lay.units
    radii = core_law([u.length for u in units],
                     [u.cable_hole_r for u in units])
    mids = [u.mid for u in units]
    return (radii, mids)


if __name__ == "__main__":
    sys.exit(the_run())
