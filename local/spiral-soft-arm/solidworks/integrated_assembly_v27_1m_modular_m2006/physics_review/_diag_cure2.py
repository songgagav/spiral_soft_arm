"""THE CURE, MEASURED: THE SPAN's JUMP, AND THE SOLVE's RESIDUAL.

*** (2026-12-03) *** THE SPAN FUNCTION L(p) HAD A 20.505 mm JUMP AT
*** p = 0.3920. *** THE BISECTION ASSUMES CONTINUITY, *** so it left a
*** residual of about half the jump, *** the inner loop never converged,
*** and the sweep hung. *** SEE
*** [[the-span-function-has-a-jump-discontinuity]].
***
*** *** THIS MODULE MEASURES THE CURE ON FOUR COUNTS: ***
***  (1) THE LAW's STEP AT EVERY BOUNDARY (must be ~0);
***  (2) THE LAW's VALUE AT EVERY UNIT's OWN MID (must be EXACT);
***  (3) THE LAW's SHORTFALL AGAINST THE CORE PLUS THE SAG (must be 0);
***  (4) THE SPAN's BIGGEST JUMP OVER A FINE GRID, AND THE SOLVE's
***      RESIDUAL AND ROW COUNT (must converge, in a few rows).
***
*** *** AND THE NEGATIVE CONTROLS: *** THE CURE MUST ACTUALLY CHANGE
*** *** SOMETHING -- a law that is continuous but wrong would pass (1)
*** *** and fail everything else. *** So the OLD law is measured too,
*** *** and the difference is printed. ***
"""
import sys
import os
import math
import time

sys.path.insert(0, '.')

import v30_layout as vl
import v29_arm

N_UNITS = 36
DTHETA = 1230.0 / 35
TIP = 8.8
BASE = 120.0
LENGTH = 1600.0


def the_run():
    n = N_UNITS
    dth = DTHETA
    b = math.log(BASE / TIP) / ((n - 1) * math.radians(dth))

    lay = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dth,
                        tip_dia_mm=TIP, length_mm=LENGTH, base_dia_mm=BASE)
    holder = vl.the_bore_law_holder(lay)
    cached = vl.the_bore_law_cached(holder)

    print("THE CURE, MEASURED", flush=True)
    print("=" * 100, flush=True)
    print()

    # *** (1) THE LAW's STEP AT EVERY BOUNDARY. ***
    worst = 0.0
    for j in range(1, n):
        xb = 0.5 * (lay.unit(j - 1).x_end + lay.unit(j).x_start)
        eps = 1e-7
        d = abs(cached(xb + eps) - cached(xb - eps))
        worst = max(worst, d)
    print("  (1) the law's worst step at a boundary: %.9f mm" % worst,
          flush=True)

    # *** (2) THE LAW's VALUE AT EVERY UNIT's OWN MID. ***
    worst_node = 0.0
    for j in range(n):
        u = lay.unit(j)
        v = cached(u.mid)
        own = vl._the_unit_bore(j, holder.radii, holder.sags, holder.angles)
        worst_node = max(worst_node, abs(v - own))
    print("  (2) the law's worst error at a unit's own mid: %.9f mm"
          % worst_node, flush=True)

    # *** (3) THE SHORTFALL AGAINST THE CORE PLUS THE SAG. ***
    # *** ON THE MATERIAL ONLY: *** in the gap there is nothing to cut,
    # *** so the law is free to ramp there.
    worst_core = 0.0
    N = 40000
    for i in range(N + 1):
        j = i * (n - 1) // N
        u = lay.unit(j)
        x = u.x_start + (u.x_end - u.x_start) * ((i * (n - 1) / N) - j)
        if x > u.x_end:
            continue
        rc = lay.core_radius_at(x)
        # *** THE SAG AT x, *** INTERPOLATED THE SAME WAY THE LAW's
        # *** OWN NODES ARE: *** the unit's own sag on the material. ***
        sg = holder.sags[j]
        need = rc + sg
        got = cached(x)
        worst_core = max(worst_core, need - got)
    print("  (3) the law's worst shortfall against the core + the sag: "
          "%.9f mm" % worst_core, flush=True)

    # *** (4) THE SPAN's JUMP AND THE SOLVE. ***
    def the_span(pp, law):
        sh = v29_arm._layout_shapes(1.0, b, pp, dth, n)
        aa = (TIP / 2.0) / sh[0]["h_j"]
        return v29_arm._build(b, pp, aa, None, law, n, dth, 0.0)[1]

    prev = None
    worst_jump = 0.0
    worst_at = None
    for k in range(801):
        pp = 0.3900 + 0.0040 * k / 800.0
        s = the_span(pp, cached)
        if prev is not None:
            d = abs(s - prev[1])
            if d > worst_jump:
                worst_jump = d
                worst_at = (prev[0], pp)
        prev = (pp, s)
    print("  (4) the span's biggest jump over a fine grid: %.6f mm at %s"
          % (worst_jump, worst_at), flush=True)

    v29_arm.THE_TRACE = []
    t0 = time.time()
    lay2 = v29_arm.solve(verbose=False,
                         core_law=vl.the_accumulated_law(lay),
                         bore_law=cached, n_units=n, dtheta_deg=dth,
                         tip_dia_mm=TIP, length_mm=LENGTH, base_dia_mm=BASE)
    dt = time.time() - t0
    err = abs(lay2.units[-1].x_end - lay2.units[0].x_start - LENGTH)
    print("      the solve: %d rows, %.1f s, the span's error %.6f mm"
          % (len(v29_arm.THE_TRACE), dt, err), flush=True)
    print()
    print("  *** THE NEGATIVE CONTROL: *** THE OLD LAW, MEASURED THE "
          "SAME WAY.", flush=True)
    print("      (the old law is the piecewise-constant one, and it IS "
          "still", flush=True)
    print("       in the module -- so the comparison is live, not "
          "historical)", flush=True)
    old = vl.the_bore_at
    worst_old = 0.0
    for j in range(1, n):
        xb = 0.5 * (lay.unit(j - 1).x_end + lay.unit(j).x_start)
        eps = 1e-7
        a = old(xb - eps, holder.mids, holder.radii, holder.sags,
                holder.angles, holder.spans)
        b2 = old(xb + eps, holder.mids, holder.radii, holder.sags,
                 holder.angles, holder.spans)
        worst_old = max(worst_old, abs(b2 - a))
    print("      the old law's worst step at a boundary: %.9f mm"
          % worst_old, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(the_run())
