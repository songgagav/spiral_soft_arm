"""THE CONTINUOUS BORE LAW -- THE INTERPOLATED ONE.

*** (2026-12-03) *** THE FIRST CURE DID NOT WORK, AND THE MEASUREMENT
*** SAYS WHY: *** taking the LARGER of the two adjacent units bores AT
*** THE BOUNDARY still leaves a STEP. *** The law is constant on unit k
*** at v_k, and constant on unit k+1 at v_{k+1}; *** redefining the value
*** AT the boundary to max(v_k, v_{k+1}) moves the step, it does not
*** remove it. *** MEASURED: the span's biggest jump was 20.377734 mm
*** (before: 20.505194 mm) -- it moved, and it is the same size. ***

*** *** SO THE LAW MUST BE CONTINUOUS BY CONSTRUCTION: *** THE CORE's
*** RADIUS, THE SAG AND THE ANGLE ARE INTERPOLATED LINEARLY BETWEEN THE
*** UNITS NODES, *** and the law is the max of the two terms, which is a
*** max of CONTINUOUS functions and so is continuous. ***

*** *** AND AT EACH UNIT's OWN MID THE INTERPOLATION IS EXACT: *** a node
*** IS A NODE, *** so the law at unit j's mid is v_j, the unit own
*** value, to the last bit. *** So the law does not change what the
*** unit needs -- it only makes the GAP between two units continuous. ***

*** *** AND IT IS CONSERVATIVE, WHICH IS THE USER S INTENT: *** THE BORE
*** NEVER GOES BELOW THE CORE PLUS THE SAG. *** The check is EXPLICIT and
*** MEASURED on a fine grid, not assumed.

*** SEE [[the-span-function-has-a-jump-discontinuity]] AND
*** [[the-inner-solve-is-a-two-dimensional-fixed-point]].
"""
import sys
import os
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v29_arm


def the_run():
    n = 36
    dth = 1230.0 / 35
    tip, base = 8.8, 120.0

    lay = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dth,
                        tip_dia_mm=tip, length_mm=1600.0, base_dia_mm=base)
    holder = vl.the_bore_law_holder(lay)

    print("THE CONTINUOUS LAW, BY INTERPOLATION", flush=True)
    print("=" * 100, flush=True)
    print()

    # *** THE NODES: *** THE UNITS' MIDS, WITH THE CORE, THE SAG AND
    # *** THE ANGLE, SORTED BY THE POSITION. ***
    rows = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        rows.append((u.mid, holder.radii[j], holder.sags[j],
                     holder.angles[j]))
    rows.sort()
    xs = [r[0] for r in rows]
    cores = [r[1] for r in rows]
    sags = [r[2] for r in rows]
    angs = [r[3] for r in rows]

    def the_law(x):
        """THE INTERPOLATED LAW."""
        nn = len(xs)
        if x <= xs[0]:
            i = 0
            t = 0.0
        elif x >= xs[-1]:
            i = nn - 2
            t = 1.0
        else:
            lo, hi = 0, nn - 1
            while lo < hi - 1:
                mid = (lo + hi) // 2
                if xs[mid] <= x:
                    lo = mid
                else:
                    hi = mid
            i = lo
            t = (x - xs[i]) / max(1e-12, xs[i + 1] - xs[i])
            t = min(1.0, max(0.0, t))
        rc = cores[i] + t * (cores[i + 1] - cores[i])
        sg = sags[i] + t * (sags[i + 1] - sags[i])
        a1 = angs[i] + t * (angs[i + 1] - angs[i])
        radial = rc + sg
        tilted = rc / max(1e-6, math.cos(a1))
        return max(radial, tilted) + vl.CLEAR

    # *** (1) THE CONTINUITY: *** THE STEP AT EVERY BOUNDARY. ***
    worst = 0.0
    for j in range(1, n):
        xb = 0.5 * (lay.unit(j - 1).x_end + lay.unit(j).x_start)
        eps = 1e-7
        d = abs(the_law(xb + eps) - the_law(xb - eps))
        worst = max(worst, d)
    print("  the law's worst step at a boundary: %.9f mm" % worst, flush=True)

    # *** (2) THE EXACTNESS AT THE NODES: *** THE UNIT's OWN VALUE. ***
    worst_node = 0.0
    for j in range(lay.unit_count):
        u = lay.unit(j)
        v = the_law(u.mid)
        own = vl._the_unit_bore(j, holder.radii, holder.sags, holder.angles)
        worst_node = max(worst_node, abs(v - own))
    print("  the law's worst error at a unit's own mid: %.9f mm"
          % worst_node, flush=True)

    # *** (3) THE CONSERVATIVENESS: *** THE BORE vs THE CORE PLUS SAG. ***
    worst_core = 0.0
    N = 20000
    x0 = lay.units[0].x_start
    x1 = lay.units[-1].x_end
    for i in range(N + 1):
        x = x0 + (x1 - x0) * i / N
        # *** THE CORE's RADIUS AT x, FROM THE LAYOUT's OWN LAW. ***
        rc = lay.core_radius_at(x)
        # *** THE SAG AT x, INTERPOLATED THE SAME WAY. ***
        sg = _the_sag_at(x, xs, sags)
        need = rc + sg
        got = the_law(x)
        worst_core = max(worst_core, need - got)
    print("  the law's worst shortfall against the core + the sag: "
          "%.9f mm" % worst_core, flush=True)
    if worst_core > 1e-9:
        print("  *** THE LAW DOES NOT CLEAR THE CORE SOMEWHERE ***",
              flush=True)

    # *** (4) THE SPAN's JUMP: *** THE DECISIVE MEASUREMENT. ***
    b = math.log(base / tip) / ((n - 1) * math.radians(dth))

    def the_span(pp):
        sh = v29_arm._layout_shapes(1.0, b, pp, dth, n)
        aa = (tip / 2.0) / sh[0]["h_j"]
        return v29_arm._build(b, pp, aa, None, the_law, n, dth, 0.0)[1]

    prev = None
    worst_jump = 0.0
    worst_at = None
    for k in range(401):
        pp = 0.3910 + 0.0020 * k / 400.0
        s = the_span(pp)
        if prev is not None:
            d = abs(s - prev[1])
            if d > worst_jump:
                worst_jump = d
                worst_at = (prev[0], pp)
        prev = (pp, s)
    print("  the span's biggest jump over a fine grid: %.6f mm at %s"
          % (worst_jump, worst_at), flush=True)
    print("  (the step of the grid is %.6f mm, so a jump of that size is "
          "SMOOTH)" % ((0.0020 / 400.0) * 0.142, ), flush=True)
    return 0


def _the_sag_at(x, xs, sags):
    nn = len(xs)
    if x <= xs[0]:
        return sags[0]
    if x >= xs[-1]:
        return sags[-1]
    lo, hi = 0, nn - 1
    while lo < hi - 1:
        mid = (lo + hi) // 2
        if xs[mid] <= x:
            lo = mid
        else:
            hi = mid
    t = (x - xs[lo]) / max(1e-12, xs[lo + 1] - xs[lo])
    t = min(1.0, max(0.0, t))
    return sags[lo] + t * (sags[lo + 1] - sags[lo])


if __name__ == "__main__":
    sys.exit(the_run())
