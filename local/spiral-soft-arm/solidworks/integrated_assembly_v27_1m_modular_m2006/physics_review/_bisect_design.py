"""THE DESIGN POINT, BY BISECTION -- NOT BY A GRID.

*** (2026-12-01) *** THE GRID WAS FAR TOO SLOW. *** The coupled layout
*** takes ~30 s per row under contention, and the four-lever grid was
*** 2765 rows. *** BUT BOTH CONSTRAINTS ARE MONOTONE IN THE UNIT COUNT
*** at a fixed length and tip: *** more units means a smaller turn,
*** which means a smaller sag (so the WALL improves) and a shorter free
*** span (so the CORE's margin degrades). *** So the two curves CROSS,
*** and the crossing is the design point -- and it can be found by
*** BISECTION instead of by a grid. *** See
*** [[v30-the-bore-must-fit-inside-the-drum]].
"""
import sys
import math
import json

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_drum as vd
import v30_seat as seat
from v30_drum import the_unit_geometry


def the_row(n, tip, length, k):
    """The two numbers that matter: the wall and the core's margin."""
    lay = vl.the_layout(n_units=n, dtheta_deg=vc.TOTAL_CURL / (n - 1),
                        tip_dia_mm=tip, length_mm=length,
                        gap_drum_k=k, use_cache=False)
    nn = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(nn)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    sig = max(4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn))
    walls = [lay.unit(j).r_out_max
             - (lay.bore_radius_at(lay.unit(j).mid)
                + vd.the_wall(lay.unit(j).r_out_max)) for j in range(nn)]
    th = math.radians(lay.dtheta_deg)
    s = math.sin(th / 2.0)
    dod = min(max(G[j] / (2.0 * s), G[j] / math.sin(th))
              for j in range(nn - 1)) / 0.5
    return {"the_n": n, "the_wall": min(walls), "the_core": vc.STRENGTH / sig,
            "the_dod": dod, "the_span": lay.length_mm,
            "the_tip_len": lay.unit(0).length,
            "the_root_len": lay.unit(nn - 1).length}


def the_crossing(tip, length, k, n_lo=20, n_hi=80, tol=0.004):
    """Bisect on the unit count for the wall/core crossing.

    *** THE WALL IMPROVES WITH `n` AND THE CORE DEGRADES, *** so
    *** `wall - (core - SAFETY)` is MONOTONE DECREASING in `n`: it is
    *** positive where the wall binds and negative where the core
    *** binds, and it crosses zero at the design point. ***

    *** AND THE BRACKET MUST BE BUILT, NOT ASSUMED. *** At a small `n`
    *** the layout cannot reach the wanted span at all -- the base's
    *** 120 mm diameter sets a floor on the arm's length -- so the
    *** bracket has to be found by scanning UPWARD for the first `n`
    *** that solves. *** See
    *** [[the-bracket-was-a-bracketing-failure]].
    """
    def f(n):
        try:
            r = the_row(n, tip, length, k)
        except Exception:
            return None, None
        return r["the_wall"], r["the_core"]

    # ---- THE BRACKET, BY SCANNING UPWARD ----
    lo_ok = None
    for n in range(n_lo, n_hi + 1, 2):
        w, c = f(n)
        if w is None:
            continue
        if lo_ok is None:
            lo_ok = n
            print("  the first solvable n: %d (the wall %8.4f the core "
                  "%6.4fx)" % (n, w, c), flush=True)
        if w <= 0.0:
            break
    if lo_ok is None:
        print("  *** NO SOLVABLE n in [%d, %d] ***" % (n_lo, n_hi), flush=True)
        return None
    n_lo = lo_ok

    w_lo, c_lo = f(n_lo)
    w_hi, c_hi = f(n_hi)
    if w_lo is None or w_hi is None:
        print("  *** THE BRACKET's END DOES NOT SOLVE ***", flush=True)
        return None
    print("  the bracket: n=%d the wall %8.4f the core %6.4fx | n=%d the "
          "wall %8.4f the core %6.4fx"
          % (n_lo, w_lo, c_lo, n_hi, w_hi, c_hi), flush=True)

    best = None
    while n_hi - n_lo > 1:
        n_mid = (n_lo + n_hi) // 2
        w, c = f(n_mid)
        if w is None:
            n_hi = n_mid
            continue
        margin = w - (c - seat.SAFETY)
        print("    n=%2d: the wall %8.4f the core %6.4fx  the margin %8.4f"
              % (n_mid, w, c, margin), flush=True)
        if best is None or abs(margin) < abs(best[1]):
            best = (n_mid, margin, w, c)
        if margin > 0.0:
            n_lo = n_mid
        else:
            n_hi = n_mid
    return best


if __name__ == "__main__":
    import sys as _s
    SHARD = int(_s.argv[1]) if len(_s.argv) > 1 else 0
    NSHARD = int(_s.argv[2]) if len(_s.argv) > 2 else 1

    print("THE DESIGN POINT, BY BISECTION ON THE UNIT COUNT")
    print("=" * 78)
    print()
    results = []
    CASES = [(8.8, 1800, 0.0), (8.8, 2400, 0.0),
             (8.8, 1800, 0.2), (8.8, 1800, 0.4),
             (8.8, 1400, 0.0), (8.8, 1200, 0.2),
             (7.0, 1800, 0.2), (8.0, 2000, 0.0)]
    for idx, (tip, length, k) in enumerate(CASES):
        if idx % NSHARD != SHARD:
            continue
        print("*** the tip %4.1f, the len %5.0f, the k %.2f ***"
              % (tip, length, k), flush=True)
        b = the_crossing(tip, length, k)
        if b:
            n, margin, w, c = b
            print("  --> the unit count %d: the wall %8.4f the core %6.4fx "
                  "(the margin %8.4f)" % (n, w, c, margin), flush=True)
            results.append({"the_tip": tip, "the_len": length, "the_k": k,
                            "the_n": n, "the_wall": w, "the_core": c})
        print(flush=True)
    with open("_v30_bisect%d.json" % SHARD, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=1)
    print("  written: _v30_bisect%d.json" % SHARD)
