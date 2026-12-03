"""WHERE THE LAYOUT's TIME GOES, AT A BAND POINT.

*** (2026-12-02) *** THE BAND SWEEP NEEDS HUNDREDS OF POINTS, *** and one
*** point takes about 500 s -- so the sweep is not affordable until the
*** point is fast. *** THIS PROFILES THE THREE COSTS SEPARATELY: *** the
*** bare solve, the solve with the CORE's law, and the solve with the
*** core's law AND the bore's law (the real path). *** *** AND IT COUNTS
*** THE BUILDS, *** because the build count is the thing the bisection
*** and the memoized bore were supposed to have cut.
"""
import sys
import time
import cProfile
import pstats
import io

sys.path.insert(0, '.')

import v29_arm
import v30_layout as vl
import v30_const as vc

N = 24
TIP = 4.5
BASE = 55.0
LENGTH = 500.0
DTHETA = vc.TOTAL_CURL / (N - 1)


def the_start(lay):
    """the warm start: the core's radii and the units' mids."""
    return ([u.core_r for u in lay.units], [u.mid for u in lay.units])


def the_time_it(label, fn):
    t0 = time.time()
    r = fn()
    print("  %-34s %8.1f s" % (label, time.time() - t0), flush=True)
    return r


def the_run():
    print("WHERE THE LAYOUT's TIME GOES", flush=True)
    print("=" * 84, flush=True)
    print("  n = %d, the tip %.1f, the base %.0f, the length %.0f"
          % (N, TIP, BASE, LENGTH), flush=True)
    print()

    lay0 = the_time_it("the bare solve",
                        lambda: v29_arm.solve(verbose=False, n_units=N,
                                              dtheta_deg=DTHETA,
                                              tip_dia_mm=TIP,
                                              length_mm=LENGTH,
                                              base_dia_mm=BASE))
    holder = vl.the_bore_law_holder(lay0)
    law = vl.the_accumulated_law(lay0)

    lay1 = the_time_it("the solve with the core's law",
                        lambda: v29_arm.solve(verbose=False, core_law=law,
                                              n_units=N, dtheta_deg=DTHETA,
                                              tip_dia_mm=TIP,
                                              length_mm=LENGTH,
                                              base_dia_mm=BASE,
                                              core_start=the_start(lay0)))
    the_time_it("the solve with the core AND the bore",
                lambda: v29_arm.solve(verbose=False, core_law=law,
                                      bore_law=holder, n_units=N,
                                      dtheta_deg=DTHETA, tip_dia_mm=TIP,
                                      length_mm=LENGTH, base_dia_mm=BASE,
                                      core_start=the_start(lay0)))

    print()
    print("  *** THE PROFILE OF ONE INNER SOLVE ***", flush=True)
    pr = cProfile.Profile()
    pr.enable()
    v29_arm.solve(verbose=False, core_law=law, bore_law=holder, n_units=N,
                  dtheta_deg=DTHETA, tip_dia_mm=TIP, length_mm=LENGTH,
                  base_dia_mm=BASE,
                  core_start=the_start(lay0))
    pr.disable()
    s = io.StringIO()
    pstats.Stats(pr, stream=s).sort_stats("cumulative").print_stats(18)
    for ln in s.getvalue().splitlines()[4:30]:
        print("   " + ln, flush=True)


if __name__ == "__main__":
    the_run()
