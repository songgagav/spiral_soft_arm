"""THE SOLVER's CHANGES, AGAINST THE COMMITTED DESIGN POINT.

*** (2026-12-02) *** THE SOLVER WAS MADE ~1500x FASTER (the bisection,
*** the memoized bore, the warm-started core). *** A FASTER SOLVER THAT
*** ANSWERS A DIFFERENT QUESTION IS WORSE THAN A SLOW ONE, *** so the
*** change is measured against THE COMMITTED DESIGN POINT -- the
*** pickled layout in `_v30_layout.cache`, which is the 52-unit /
*** 2600 mm / Ø8.8 geometry the whole V30 chain was built on. ***

*** *** AND THE COMMITTED CACHE IS THE REFERENCE, NOT THE JSON: *** the
*** JSON reports are written by the run, so they cannot referee the run
*** that wrote them. *** The `.cache` file is an INPUT -- it is the
*** layout the drums, the core and the CAD were built from -- and it is
*** read back and compared unit by unit. ***

*** THE TEST: *** for every unit, the lengths, the positions, the radii
*** and the bores must agree, and the SPAN must agree, and the CORE's
*** STRESS -- the number every check in the chain is built on -- must
*** agree.
"""
import sys
import math
import time

sys.path.insert(0, '.')

import v29_arm
import v30_layout as vl
import v30_const as vc
import v30_drum as vd

THE_CACHE = "_v30_layout.cache"

# *** THE REFERENCE IS THE OLD CACHE, READ DELIBERATELY. *** (2026-12-02)
# *** The cache's version was bumped -- the root's diameter became a
# *** PARAMETER, so the law's shape changed and the old cache must not
# *** be read by the new code by accident. *** But THIS TEST NEEDS THE
# *** OLD CACHE: *** it is the artefact the whole V30 chain was built
# *** from, and the question is whether the new code still answers with
# *** the same numbers. *** So the test lowers the version bar ON PURPOSE
# *** and passes the old stamp, and says so. *** A reference that has
# *** been quietly re-solved by the code under test measures nothing.
THE_OLD_VERSION = "2026-12-01-design-point-52u-2600mm-95A-bore-by-containment"
THE_OLD_STAMP = {"the_n_units": 52,
                  "the_dtheta": 24.11764705882353,
                  "the_e": 190.0,
                  "the_total_curl": 1230.0,
                  "the_tip_dia_mm": 8.8,
                  "the_length_mm": 2600.0,
                  "the_gap_drum_k": 0.0}


def the_read_the_old_cache():
    """the committed cache, read through the reader with the OLD bar."""
    _v = vl.THE_CACHE_VERSION
    vl.THE_CACHE_VERSION = THE_OLD_VERSION
    try:
        return vl.the_layout_from_cache(THE_CACHE, design=THE_OLD_STAMP)
    finally:
        vl.THE_CACHE_VERSION = _v



def the_row(lay):
    n = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(n)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(n)]
    return {"the_span": lay.units[-1].x_end - lay.units[0].x_start,
            "the_lengths": L, "the_gaps": G, "the_radii": R,
            "the_bonds": B, "the_sig": sig,
            "the_worst": max(sig),
            "the_positions": [u.x_start for u in lay.units],
            "the_bores": [lay.bore_radius_at(u.mid) for u in lay.units],
            "the_outer": [u.r_out_max for u in lay.units],
            "the_holes": [u.cable_hole_r for u in lay.units]}


def the_run():
    print("THE SOLVER's CHANGES, AGAINST THE COMMITTED DESIGN POINT",
          flush=True)
    print("=" * 92, flush=True)
    print()

    # ---- THE COMMITTED LAYOUT ----
    print("THE COMMITTED CACHE", flush=True)
    print("-" * 92, flush=True)
    ref = the_read_the_old_cache()
    r = the_row(ref)
    print("  n = %d, the turn %.6f deg, the tip %.4f mm"
          % (ref.unit_count, ref.dtheta_deg, ref.tip_dia_mm), flush=True)
    print("  p = %.12f" % ref.p, flush=True)
    print("  the span        %14.6f" % r["the_span"], flush=True)
    print("  the worst sigma %14.6f MPa (the margin %.4f)"
          % (r["the_worst"], vc.STRENGTH / r["the_worst"]), flush=True)
    print("  the root's radius %12.5f, the tip's %12.5f"
          % (r["the_outer"][-1], r["the_outer"][0]), flush=True)
    print()

    # ---- THE FRESH SOLVE ----
    print("THE FRESH SOLVE (the current code)", flush=True)
    print("-" * 92, flush=True)
    t0 = time.time()
    lay = vl.the_layout(verbose=False, n_units=ref.unit_count,
                        dtheta_deg=ref.dtheta_deg,
                        tip_dia_mm=ref.tip_dia_mm,
                        length_mm=r["the_span"], use_cache=False)
    el = time.time() - t0
    w = the_row(lay)
    print("  %.1f s" % el, flush=True)
    print("  p = %.12f" % lay.p, flush=True)
    print("  the span        %14.6f" % w["the_span"], flush=True)
    print("  the worst sigma %14.6f MPa (the margin %.4f)"
          % (w["the_worst"], vc.STRENGTH / w["the_worst"]), flush=True)
    print()

    print("THE COMPARISON", flush=True)
    print("-" * 92, flush=True)
    n_fail = 0
    for key, tol in (("the_lengths", 1e-6), ("the_gaps", 1e-6),
                     ("the_radii", 1e-6), ("the_bonds", 1e-6),
                     ("the_sig", 1e-6), ("the_positions", 1e-6),
                     ("the_bores", 1e-6), ("the_outer", 1e-6),
                     ("the_holes", 1e-6)):
        d = max(abs(a - b) for a, b in zip(r[key], w[key]))
        bad = d > tol
        if bad:
            n_fail += 1
        print("  %-16s the biggest difference %12.3e  %s"
              % (key, d, "*** DIFFER ***" if bad else "the same"))
    ds = abs(r["the_span"] - w["the_span"])
    if ds > 1e-6:
        n_fail += 1
    print("  %-16s the biggest difference %12.3e  %s"
          % ("the_span", ds, "*** DIFFER ***" if ds > 1e-6 else "the same"))
    dp = abs(r["the_p"] if hasattr(r, "the_p") else 0.0)
    print("  %-16s the committed %.12f, the fresh %.12f"
          % ("p", ref.p, lay.p))
    print()
    print("  THE FAILURES: %d" % n_fail, flush=True)
    print("  *** THE SOLVER's CHANGES ARE VERIFIED ***" if n_fail == 0
          else "  *** THE SOLVER's CHANGES ARE NOT VERIFIED ***", flush=True)


if __name__ == "__main__":
    the_run()
