"""THE PLACEMENT's ITERATION -- THE SECOND FIXED POINT INSIDE `_build`.

*** (2026-12-03) *** THE BORE's LAW IS NOW CONTINUOUS *** (measured: the
*** law's worst step at a boundary is 0.000000000 mm, and the value at
*** every unit's own mid is EXACT), *** AND THE SPAN STILL JUMPS BY
*** 20.377647 mm. *** So THE DISCONTINUITY WAS NEVER ONLY THE LAW. ***

*** *** AND THE CANDIDATE IS THE PLACEMENT: *** `v29_arm._build` HAS A
*** *** SECOND FIXED POINT, *** INSIDE the one the solver drives. *** The
*** *** TRIMS are cut against `bore_r(X[j] + mid)`, *** and `X` IS THE
*** *** PLACEMENT, *** which depends on `sep`; *** and `sep` is computed
*** *** FROM the trims. *** So the trims and the separations ALTERNATE.
*** *** *** AND THE LOOP IS CAPPED AT 60 ITERATIONS: *** if it does not
*** *** converge, `sep` is whatever it was at the 60th. *** *** AND A
*** *** FIXED POINT THAT IS EXHAUSTED RATHER THAN CONVERGED IS A
*** *** DISCONTINUITY IN disguise: *** as `p` moves, the iteration may
*** *** take 20 steps on one side and 60 on the other, *** so the answer
*** *** JUMPS. ***

*** *** THIS MODULE MEASURES THE PLACEMENT's ITERATION COUNT AND
*** *** RESIDUAL, AS A FUNCTION OF `p`. *** *** AND THE MEASUREMENT IS
*** *** THE FINE GRID THE BISECTION SEES. ***

*** SEE [[the-span-function-has-a-jump-discontinuity]] AND
*** [[the-inner-solve-is-a-two-dimensional-fixed-point]].
"""
import sys
import os
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v29_arm

N_UNITS = 36
DTHETA = 1230.0 / 35
TIP = 8.8
BASE = 120.0

#: *** THE PLACEMENT's TRACE. *** *** None BY DEFAULT, so the solver's
#: *** speed is unchanged. *** When it is a LIST, `_build` appends one
#: *** row per build: *** the iteration count and the final residual.
PLACEMENT_TRACE = None


def the_run():
    n = N_UNITS
    dth = DTHETA
    b = math.log(BASE / TIP) / ((n - 1) * math.radians(dth))

    lay = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dth,
                        tip_dia_mm=TIP, length_mm=1600.0, base_dia_mm=BASE)
    holder = vl.the_bore_law_holder(lay)
    cached = vl.the_bore_law_cached(holder)

    print("THE PLACEMENT's ITERATION, AS A FUNCTION OF p", flush=True)
    print("=" * 100, flush=True)
    print()
    print("  %14s %12s %14s %14s"
          % ("the p", "the span", "the iterations", "the residual"),
          flush=True)
    print()

    prev = None
    worst = 0.0
    worst_at = None
    for k in range(201):
        pp = 0.3900 + 0.0040 * k / 200.0
        global PLACEMENT_TRACE
        v29_arm.PLACEMENT_TRACE = []
        sh = v29_arm._layout_shapes(1.0, b, pp, dth, n)
        aa = (TIP / 2.0) / sh[0]["h_j"]
        rows, span, _lv, _tp, _mc, _cf = v29_arm._build(
            b, pp, aa, None, cached, n, dth, 0.0)
        tr = v29_arm.PLACEMENT_TRACE[-1] if v29_arm.PLACEMENT_TRACE else None
        if prev is not None:
            d = abs(span - prev[1])
            if d > worst:
                worst = d
                worst_at = (prev[0], pp)
        prev = (pp, span)
        if k % 20 == 0 or (tr and tr["the_residual"] > 1e-9):
            print("  %14.8f %12.4f %14s %14s"
                  % (pp, span,
                     tr["the_iterations"] if tr else "?",
                     ("%.3e" % tr["the_residual"]) if tr else "?"),
                  flush=True)
    print()
    print("  the span's biggest jump: %.6f mm at %s" % (worst, worst_at),
          flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(the_run())
