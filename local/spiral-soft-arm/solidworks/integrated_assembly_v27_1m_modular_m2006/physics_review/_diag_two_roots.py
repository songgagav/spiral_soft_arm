"""WHICH FIXED POINT IS THE RIGHT ONE?

*** (2026-12-02) *** THE BISECTION CHANGED THE ANSWER, AND THAT IS NOT
*** A SPEED PROBLEM, IT IS A CORRECTNESS QUESTION. ***

*** *** THE MEASURED FACTS: *** the cached layout -- made by the
*** ORIGINAL solver, on 2026-12-01 -- has `p = 0.198382` and the span
*** `2600.0000000034606`. *** The bisection converges to `p ~ 0.2503`.
*** *** BOTH SATISFY "the span = 2600", *** so the coupled
*** core/bore/span system has MORE THAN ONE ROOT, and the solver's
*** ANSWER IS A CHOICE BETWEEN THEM. ***

*** *** AND THAT MATTERS ENORMOUSLY, *** because the whole V30 chain --
*** the 52 drums, the STEP files, the seventeen checks -- was built on
*** the OLD root. *** So the OLD root must be characterised before it is
*** replaced: *** is it a GENUINE fixed point, and is it the BETTER
*** one? ***

*** THIS MEASURES, FOR EACH ROOT: *** the span's error, the core's
*** fixed-point residual (does the law, applied to the layout it
*** produced, give the same radii back?), and the DESIGN's numbers --
*** the core's stress, the wall, the d/D. *** *** A root with a large
*** residual is NOT a root at all, *** and a root with a good residual
*** and a better design is the one to keep.
"""
import sys
import math
import time

sys.path.insert(0, '.')

import v29_arm
import v30_layout as vl
import v30_const as vc
import v30_drum as vd
import v30_rope as rope
from v30_spine import Spine


def the_design(lay):
    """the five constraints, at one layout."""
    n = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(n)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(n)]
    walls = [lay.unit(j).r_out_max
             - (lay.bore_radius_at(lay.unit(j).mid)
                + vd.the_wall(lay.unit(j).r_out_max)) for j in range(n)]
    wj = min(range(n), key=lambda j: walls[j])
    th = math.radians(lay.dtheta_deg)
    s = math.sin(th / 2.0)
    dod = min(max(G[j] / (2.0 * s), G[j] / math.sin(th))
              for j in range(n - 1)) / rope.CABLE_DIA
    sp = Spine(lay)
    pts = sp.the_points(n_per_span=4)
    return {"the_span": lay.units[-1].x_end - lay.units[0].x_start,
            "the_p": lay.p,
            "the_core_mpa": max(sig), "the_core": vc.STRENGTH / max(sig),
            "the_wall": walls[wj], "the_wall_j": wj,
            "the_dod": dod,
            "the_reach": max(math.hypot(p[0], p[1]) for p in pts),
            "the_root_r": lay.unit(n - 1).r_out_max,
            "the_tip_r": lay.unit(0).r_out_max,
            "the_sag": vl.the_sags(lay),
            "the_radii": R}


def the_residual(lay):
    """THE FIXED POINT's RESIDUAL: does the law, applied to THIS layout,
    give back the same core radii?  A root with a large residual is not
    a root."""
    core_law = vl.the_accumulated_law(lay)
    radii = core_law([u.length for u in lay.units],
                     [u.cable_hole_r for u in lay.units])
    n = lay.unit_count
    # the layout's OWN radii, read from the bore's law
    own = [lay.unit(j).core_r for j in range(n)]
    dr = max(abs(radii[j] - own[j]) for j in range(n))
    # and the sag's residual: the law's sag against the layout's
    sag_law = vl.the_sags(lay)
    return dr, sag_law


def the_run():
    n = 24
    L = 2600.0
    tip = 8.8
    dth = vc.TOTAL_CURL / (n - 1)

    print("WHICH FIXED POINT IS THE RIGHT ONE?", flush=True)
    print("=" * 92, flush=True)
    print()

    # ---- ROOT ONE: the CACHED layout (the ORIGINAL solver's) ----
    import pickle
    import os
    cache = "_v30_layout.json"
    print("ROOT ONE: THE CACHED LAYOUT (the original solver)", flush=True)
    print("-" * 92, flush=True)
    try:
        lay1 = vl.the_layout_from_cache(cache) \
            if hasattr(vl, "the_layout_from_cache") else None
    except Exception:
        lay1 = None
    if lay1 is None:
        # the reader the cache uses
        lay1 = vl.the_layout(n_units=n, dtheta_deg=dth, tip_dia_mm=tip,
                             length_mm=L, use_cache=True)
        # and the ORIGINAL solver's answer, which is what is cached
        print("  (the cache was used)", flush=True)
    d1 = the_design(lay1)
    r1 = the_residual(lay1)
    print("  p = %.12f" % d1["the_p"], flush=True)
    print("  the span        %14.6f  (the error %.3e)"
          % (d1["the_span"], abs(d1["the_span"] - L)), flush=True)
    print("  the core's residual  %.3e mm" % r1[0], flush=True)
    print("  the core        %14.4f  (the worst %.4f MPa)"
          % (d1["the_core"], d1["the_core_mpa"]), flush=True)
    print("  the wall        %14.4f  (the unit %d)"
          % (d1["the_wall"], d1["the_wall_j"]), flush=True)
    print("  the d/D         %14.4f" % d1["the_dod"], flush=True)
    print("  the reach       %14.4f" % d1["the_reach"], flush=True)
    print()

    # ---- ROOT TWO: the bisection's answer ----
    print("ROOT TWO: THE BISECTION's ANSWER", flush=True)
    print("-" * 92, flush=True)
    t0 = time.time()
    lay2 = vl.the_layout(n_units=n, dtheta_deg=dth, tip_dia_mm=tip,
                          length_mm=L, use_cache=False)
    print("  (%.1f s)" % (time.time() - t0), flush=True)
    d2 = the_design(lay2)
    r2 = the_residual(lay2)
    print("  p = %.12f" % d2["the_p"], flush=True)
    print("  the span        %14.6f  (the error %.3e)"
          % (d2["the_span"], abs(d2["the_span"] - L)), flush=True)
    print("  the core's residual  %.3e mm" % r2[0], flush=True)
    print("  the core        %14.4f  (the worst %.4f MPa)"
          % (d2["the_core"], d2["the_core_mpa"]), flush=True)
    print("  the wall        %14.4f  (the unit %d)"
          % (d2["the_wall"], d2["the_wall_j"]), flush=True)
    print("  the d/D         %14.4f" % d2["the_dod"], flush=True)
    print("  the reach       %14.4f" % d2["the_reach"], flush=True)
    print()

    print("THE TWO ROOTS COMPARED", flush=True)
    print("-" * 92, flush=True)
    print("  %-18s %16s %16s" % ("", "ROOT ONE (the old)", "ROOT TWO (the new)"))
    print("  %-18s %16.12f %16.12f" % ("p", d1["the_p"], d2["the_p"]))
    print("  %-18s %16.3e %16.3e" % ("the span's error",
                                   abs(d1["the_span"] - L),
                                   abs(d2["the_span"] - L)))
    print("  %-18s %16.3e %16.3e" % ("the core's residual",
                                   r1[0], r2[0]))
    print("  %-18s %16.4f %16.4f" % ("the core's margin",
                                    d1["the_core"], d2["the_core"]))
    print("  %-18s %16.4f %16.4f" % ("the wall",
                                    d1["the_wall"], d2["the_wall"]))
    print("  %-18s %16.4f %16.4f" % ("the d/D",
                                    d1["the_dod"], d2["the_dod"]))
    print("  %-18s %16.1f %16.1f" % ("the reach",
                                    d1["the_reach"], d2["the_reach"]))
    print()
    print("  *** THE ROOT WITH THE SMALLER RESIDUAL IS THE ONE THE "
          "SOLVER CONVERGED TO, ***", flush=True)
    print("  *** and the one with the SMALLER RESIDUAL is the RIGHT "
          "ONE: *** the", flush=True)
    print("  *** solver's job is to find a FIXED POINT, and a fixed "
          "point's residual", flush=True)
    print("  *** is how you tell it apart from a merely feasible "
          "point. ***", flush=True)


if __name__ == "__main__":
    the_run()
