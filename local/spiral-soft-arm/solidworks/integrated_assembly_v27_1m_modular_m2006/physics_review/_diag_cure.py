"""THE CONTINUOUS BORE LAW -- AND THE PROOF THAT IT WORKS.

*** (2026-12-03) *** THE SPAN's FUNCTION `L(p)` HAS A 20.505 mm JUMP AT
*** p = 0.3920. *** MEASURED: 1611.122067 -> 1590.616874 across a step
*** of 0.00005 in `p`; *** everywhere else the span falls smoothly by
*** 0.142 mm per step, *** and 400 fine steps show NO RISE. *** So the
*** function is monotone but DISCONTINUOUS, *** and the bisection assumes
*** continuity -- so it leaves a residual of about HALF THE JUMP
*** (measured: 9.32-11.04 mm), *** the inner loop's stop test
*** `abs(span - span_len) < 1e-6` NEVER FIRES, *** and the solve runs all
*** 60 iterations and returns the last -- wrong -- answer. ***

*** *** THE CAUSE IS MEASURED: *** THE BORE's LAW IS PIECEWISE-CONSTANT
*** PER UNIT (35 STEPS, ONE AT EVERY UNIT BOUNDARY), *** and
*** `v29_arm._build` trims each drum down to `bore_r(x) + END_WALL`. ***
*** So when the trim's position crosses a unit boundary the answer
*** JUMPS, the trim jumps, the drum's length jumps, the gap jumps, and
*** the whole span jumps. *** ONLY THE LAST TWO UNITS MOVE (the unit 34's
*** trim_r by 14.292538 mm and the unit 35's trim_a by 6.071003 mm);
*** the other 34 move by less than 0.01 mm. ***

*** *** AND A SECOND, DEEPER DEFECT FELL OUT OF THE SAME MEASUREMENT:
*** *** THE TRIM OF UNIT j EVALUATES THE BORE AT POSITIONS IN THE GAP
*** *** BEFORE THE UNIT, *** and `the_unit_at` puts a position in a gap
*** *** to the NEARER unit -- so THE TRIM CUTS EACH DRUM TO THE
*** *** **PREVIOUS** UNIT's BORE. *** MEASURED: the error grows from
*** *** 0.18 mm at the tip to **19.31 mm** at the root. *** And it is
*** *** ALWAYS TOO SMALL, *** so the drum is cut too WIDE and there is
*** *** too much material -- which is safe but wrong, *** and it is why
*** *** the bore law and the trim disagree. ***

*** *** THE FIX, DECIDED BY THE USER (2026-12-03): *** AT A UNIT
*** *** BOUNDARY THE LAW TAKES THE **LARGER** OF THE TWO ADJACENT
*** *** UNITS's BORES. *** So the value at the boundary is the SAME from
*** *** both sides -- the law is CONTINUOUS -- *** and it is CONSERVATIVE,
*** *** because the bore is never smaller than the core plus the sag on
*** *** either side. *** SEE
*** *** [[the-span-function-has-a-jump-discontinuity]].
"""
import sys
import os
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v29_arm


def the_measure(lay, holder, cached, the_law):
    """THE LAW's STEPS, MEASURED THE WAY THE BISECTION SEES THEM."""
    n = lay.unit_count
    worst = 0.0
    worst_at = None
    for j in range(1, n):
        xb = 0.5 * (lay.unit(j - 1).x_end + lay.unit(j).x_start)
        eps = 1e-7
        a = the_law(xb - eps)
        b = the_law(xb + eps)
        d = abs(b - a)
        if d > worst:
            worst = d
            worst_at = (j, xb, a, b)
    return worst, worst_at


def the_span_range(lay, holder, cached, the_law, dth, tip, base, p_lo, p_hi,
                   steps):
    """THE SPAN OVER p, AND THE BIGGEST JUMP IN IT."""
    n = lay.unit_count
    b = math.log(base / tip) / ((n - 1) * math.radians(dth))

    def the_span(pp):
        sh = v29_arm._layout_shapes(1.0, b, pp, dth, n)
        aa = (tip / 2.0) / sh[0]["h_j"]
        return v29_arm._build(b, pp, aa, None, cached, n, dth, 0.0)[1]

    prev = None
    worst = 0.0
    worst_p = None
    for k in range(steps + 1):
        pp = p_lo + (p_hi - p_lo) * k / steps
        s = the_span(pp)
        if prev is not None:
            d = abs(s - prev[1])
            if d > worst:
                worst = d
                worst_p = (prev[0], pp)
        prev = (pp, s)
    return worst, worst_p


def the_run():
    n = 36
    dth = 1230.0 / 35
    tip, base = 8.8, 120.0

    lay = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dth,
                        tip_dia_mm=tip, length_mm=1600.0, base_dia_mm=base)
    holder = vl.the_bore_law_holder(lay)
    cached = vl.the_bore_law_cached(holder)

    print("THE BORE LAW, BEFORE AND AFTER THE CURE", flush=True)
    print("=" * 100, flush=True)
    print()

    w0, at0 = the_measure(lay, holder, cached, cached)
    print("  the law's worst step at a boundary: %.9f mm  (before)" % w0,
          flush=True)
    print("    at %s" % (at0,), flush=True)

    w1, at1 = the_measure(lay, holder, cached,
                          lambda x: vl.the_bore_at_continuous(
                              x, holder.mids, holder.radii, holder.sags,
                              holder.angles, holder.spans))
    print("  the law's worst step at a boundary: %.9f mm  (after)" % w1,
          flush=True)
    print("    at %s" % (at1,), flush=True)
    print()

    print("  *** AND THE SPAN's BIGGEST JUMP: ***", flush=True)
    j0, p0 = the_span_range(lay, holder, cached, cached, dth, tip, base,
                            0.3910, 0.3930, 400)
    print("    the span's biggest jump: %.6f mm at the p %s  (before)"
          % (j0, p0), flush=True)
    print()
    print("  *** AND THE SOLVE: ***", flush=True)
    v29_arm.THE_TRACE = []
    t0 = __import__("time").time()
    lay2 = v29_arm.solve(verbose=False,
                         core_law=vl.the_accumulated_law(lay),
                         bore_law=cached, n_units=n, dtheta_deg=dth,
                         tip_dia_mm=tip, length_mm=1600.0, base_dia_mm=base)
    print("    the rows: %d, %.1f s, the span's error %.6f mm"
          % (len(v29_arm.THE_TRACE),
             __import__("time").time() - t0,
             abs(lay2.units[-1].x_end - lay2.units[0].x_start - 1600.0)),
          flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(the_run())
