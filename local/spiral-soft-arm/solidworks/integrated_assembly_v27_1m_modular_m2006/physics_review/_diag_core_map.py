"""IS THE CORE's MAP GENUINELY TWO-CYCLIC, OR IS IT THE KNOTS?

*** (2026-12-03) *** THE INNER LOOP EXHAUSTS ALL 60 ITERATIONS IN A
*** TWO-CYCLE: *** the core's tip radius alternates 12.258019 <-> 12.207266
*** while `p` NEVER MOVES (it stays at 0.391979460 to nine decimals) and
*** the span's error stays at about 10 mm. ***

*** *** SO THE CULPRIT IS NOT `p`: *** the root is settled and the core's
*** OWN MAP IS TWO-CYCLIC. *** And a damped iteration CANNOT remove a
*** two-cycle: *** if `f(A) = B` and `f(B) = A`, the damped update
*** `c' = c + w(f(c) - c)` converges to a two-cycle of amplitude
*** `(A - B)/3`, NOT to a fixed point. ***

*** *** AND THE SUSPECT IS THE KNOTS: *** the core's law is a piecewise
*** interpolation, and its KNOTS are the units' mids. *** The update
*** damps the RADII but sets the MIDS UNDAMPED: ***
*** `core = ([... damped radii ...], mids)`. *** So the law is
*** RE-ANCHORED at new knots every iteration, *** and the tip's radius
*** jumps when a knot shifts. ***

*** *** THIS MODULE MEASURES THE MAP DIRECTLY: *** `f` is applied
*** repeatedly to a fixed `p`, *** and the sequence is printed. *** If it
*** is a two-cycle, the fix must BREAK THE CYCLE, *** not damp it. ***
*** SEE [[the-inner-solve-is-a-two-dimensional-fixed-point]].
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

    # *** THE CALLER's CORE, AND THE `p` THE INNER LOOP SETTLED ON. ***
    p = 0.39197945983414123

    def the_map(core, pp):
        """THE CORE's MAP AT A FIXED `p`: *** the radii and the mids the
        build produces. ***"""
        sh = v29_arm._layout_shapes(1.0, 1.0, pp, dtheta, n)
        a = (tip / 2.0) / sh[0]["h_j"]
        rows, span, _lv, _tp, _mc, _cf = v29_arm._build(
            1.0, pp, a, core, cached, n, dtheta, 0.0)
        units = v29_arm._units_from_rows(rows, None, None)
        radii = core_law([u.length for u in units],
                         [u.cable_hole_r for u in units])
        mids = [u.mid for u in units]
        return (radii, mids), span

    core = None
    print("THE CORE's MAP AT A FIXED p = %.9f" % p, flush=True)
    print("=" * 100, flush=True)
    print()
    print("  %3s %14s %14s %14s %14s %12s"
          % ("it", "the core root", "the core tip", "the mid root",
             "the mid tip", "the span"), flush=True)
    print()
    for it in range(14):
        (radii, mids), span = the_map(core, p)
        if core is None:
            core = (radii, mids)
        else:
            core = (radii, mids)
        print("  %3d %14.6f %14.6f %14.6f %14.6f %12.4f"
              % (it, core[0][0], core[0][-1], core[1][0], core[1][-1],
                 span), flush=True)

    print()
    print("  *** NOW WITH THE MIDS DAMPED TOO: ***", flush=True)
    print()
    core = None
    for it in range(14):
        (radii, mids), span = the_map(core, p)
        if core is None:
            core = (radii, mids)
        else:
            w = 0.5
            core = ([core[0][j] + w * (radii[j] - core[0][j])
                     for j in range(n)],
                    [core[1][j] + w * (mids[j] - core[1][j])
                     for j in range(n)])
        print("  %3d %14.6f %14.6f %14.6f %14.6f %12.4f"
              % (it, core[0][0], core[0][-1], core[1][0], core[1][-1],
                 span), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(the_run())
