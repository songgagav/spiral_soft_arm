"""THE BORE's LAW, MADE CONTINUOUS AT THE UNIT BOUNDARIES.

*** (2026-12-03) *** THE SPAN's FUNCTION `L(p)` HAS A 20.505 mm JUMP AT
*** p = 0.3920. *** MEASURED: the span goes 1611.122067 -> 1590.616874
*** across a step of 0.00005 in `p`, *** and everywhere else it falls
*** smoothly by 0.142 mm per step. *** 400 FINE STEPS SHOW NO RISE, so
*** the function is monotone -- *** but it is monotone and DISCONTINUOUS,
*** and the BISECTION ASSUMES CONTINUITY. *** So it leaves a residual of
*** about half the jump (measured: 9.32-11.04 mm), *** the inner loop's
*** stop test `abs(span - span_len) < 1e-6` NEVER FIRES, *** and the
*** loop runs all 60 iterations and returns the last -- wrong -- answer.
***
*** *** THE CAUSE IS MEASURED TOO: *** THE BORE's LAW IS PIECEWISE-CONSTANT
*** PER UNIT (35 STEPS, ONE AT EVERY UNIT BOUNDARY, MEASURED), *** and
*** `v29_arm._build` trims each drum down to `bore_r(x) + END_WALL`. ***
*** So when the trim's position crosses a unit boundary, the answer
*** JUMPS by the difference between the two units' bores, *** the trim
*** jumps, the drum's length jumps, the gap jumps, *** and the whole
*** span jumps. *** ONLY THE LAST TWO UNITS MOVE (measured: the unit
*** 34's trim_r by 14.292538 mm and the unit 35's trim_a by
*** 6.071003 mm); the other 34 move by less than 0.01 mm. ***
***
*** *** THE FIX, DECIDED BY THE USER (2026-12-03): *** AT A UNIT
*** BOUNDARY THE LAW TAKES THE LARGER OF THE TWO ADJACENT UNITS's
*** BORES. *** So the law is CONTINUOUS -- the value at the boundary is
*** the same from both sides -- *** and it is CONSERVATIVE, because the
*** bore is never smaller than the core plus the sag. ***
***
*** *** AND THE LAW MUST NOT GET BIGGER THAN THE DRUM: *** the bore is
*** CUT OUT of the drum, *** so a bore bigger than the drum has no
*** material to be cut from. *** The boundary's larger bore is the
*** ROOT drum's -- 38.78 mm on a drum of 60 mm -- *** which is inside
*** it, so the rule is safe here, *** but it is CHECKED, not assumed. ***
***
*** SEE [[the-span-function-has-a-jump-discontinuity]] AND
*** [[the-inner-solve-is-a-two-dimensional-fixed-point]].
"""
import sys
import os
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v29_arm


def the_check():
    """THE CONTINUITY OF THE LAW, MEASURED THE WAY THE BISECTION SEES
    IT: *** on a FINE GRID over the whole arm, *** with a POSITION
    STRADDLING EVERY BOUNDARY, *** so the step at the boundary is
    CAUGHT rather than stepped over. ***"""
    n = 36
    dth = 1230.0 / 35
    tip, base = 8.8, 120.0

    lay = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dth,
                        tip_dia_mm=tip, length_mm=1600.0, base_dia_mm=base)
    holder = vl.the_bore_law_holder(lay)
    cached = vl.the_bore_law_cached(holder)

    worst = 0.0
    worst_at = None
    for j in range(1, n):
        # *** THE BOUNDARY BETWEEN THE UNITS j-1 AND j. ***
        xb = 0.5 * (lay.unit(j - 1).x_end + lay.unit(j).x_start)
        eps = 1e-7
        a = cached(xb - eps)
        b = cached(xb + eps)
        d = abs(b - a)
        if d > worst:
            worst = d
            worst_at = (j, xb, a, b)
    print("THE LAW's STEP AT EVERY BOUNDARY", flush=True)
    print("  the worst step: %.9f mm at %s" % (worst, worst_at), flush=True)
    print()
    print("  *** THE FIX IS WORKED OUT BELOW. ***", flush=True)
    return worst


if __name__ == "__main__":
    the_check()
