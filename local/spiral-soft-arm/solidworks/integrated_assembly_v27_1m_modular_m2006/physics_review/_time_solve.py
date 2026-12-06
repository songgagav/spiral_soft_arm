"""HOW LONG DOES ONE LAYOUT SOLVE TAKE?

*** (2026-12-02) *** The layout's fixed point calls `v29_arm.solve`
*** repeatedly, and each call re-runs the BRACKET SCAN (up to 720
*** builds), so the solve is far slower than the "about 110 s" its own
*** comment claims -- a sweep of a few hundred rows is impossible
*** without knowing the cost. *** So it is measured, per (n, length).
"""
import sys
import time

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc


def the_run():
    print("THE LAYOUT SOLVE's COST", flush=True)
    for (n, L) in ((24, 1000.0), (38, 1000.0), (52, 1000.0)):
        t0 = time.time()
        try:
            vl.the_layout(n_units=n, dtheta_deg=vc.TOTAL_CURL / (n - 1),
                          tip_dia_mm=8.8, length_mm=L, use_cache=False)
            print("  n=%2d L=%.0f: %7.1f s" % (n, L, time.time() - t0),
                  flush=True)
        except Exception as e:
            print("  n=%2d L=%.0f: %7.1f s -> %s"
                  % (n, L, time.time() - t0, str(e)[:70]), flush=True)


if __name__ == "__main__":
    the_run()
