"""WHERE THE LAYOUT SOLVE's TIME GOES.

*** (2026-12-02) *** The solve is far slower than its own comment
*** claims ("about 110 s"), and a solve takes >10 minutes -- which makes
*** a 500-1600 mm sweep impossible. *** So the cost is PROFILED before
*** anything is optimised, because guessing at the hot spot is how the
*** repo got its false passes. ***
"""
import sys
import time
import cProfile
import pstats

sys.path.insert(0, '.')

import v29_arm
import v30_layout as vl
import v30_const as vc


def the_run():
    # *** A SMALL CASE, so the profile finishes: *** the shape's cost
    # scales with the unit count, so the RATIO between the parts is
    # what is being measured.
    n = 8
    dth = vc.TOTAL_CURL / (n - 1)
    t0 = time.time()
    pr = cProfile.Profile()
    pr.enable()
    try:
        vl.the_layout(n_units=n, dtheta_deg=dth, tip_dia_mm=8.8,
                      length_mm=1000.0, use_cache=False)
    except Exception as e:
        print("  (the solve failed: %s)" % str(e)[:80], flush=True)
    pr.disable()
    print("  n=%d: %.1f s" % (n, time.time() - t0), flush=True)
    st = pstats.Stats(pr)
    st.sort_stats("cumulative").print_stats(22)


if __name__ == "__main__":
    the_run()
