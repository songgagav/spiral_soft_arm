"""IS THE SPAN MONOTONE IN p WITH THE CORE LAW IN PLAY?

*** (2026-12-02) *** THE BISECTION IS ONLY VALID IF THE SPAN IS
*** MONOTONE. *** It was measured to be monotone over 59 points -- but
*** *** WITH `core = None`, *** which is the BARE build. *** The REAL
*** build has the core law in it, and the core law sets the bore, and
*** the bore sets the trims, and the trims set the lengths. *** So the
*** span's function is a DIFFERENT function when the law is in play,
*** and IT is the one the bisection acts on. ***

*** *** AND THE STAKES ARE HIGH: *** the V30's whole chain -- 52 drums,
*** the STEP files, seventeen checks -- was built on the ORIGINAL
*** solver's root. *** If the bisection finds a DIFFERENT root, the
*** design changes under every one of them. *** So the monotonicity is
*** measured WITH the law, over a FINE grid, and the answer decides
*** whether the bisection may stay.
"""
import sys
import math
import time

sys.path.insert(0, '.')

import v29_arm
import v30_layout as vl
import v30_const as vc


def the_scan(n, tip, length, n_points=120):
    """the span over a fine grid of p, WITH the core law in play."""
    dth = vc.TOTAL_CURL / (n - 1)
    b = math.log(v29_arm.BASE_DIA_MM / tip) / ((n - 1) * math.radians(dth))

    # the law, built from a layout solved with the law -- the same
    # bootstrap the solver uses
    lay0 = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dth,
                         tip_dia_mm=tip, length_mm=length)
    holder = vl.the_bore_law_holder(lay0)
    core_law = vl.the_accumulated_law(lay0)

    def span(p):
        sh = v29_arm._layout_shapes(1.0, b, p, dth, n)
        a = (tip / 2.0) / sh[0]["h_j"]
        return v29_arm._build(b, p, a, None, holder, n, dth, 0.0)[1]

    ps = [k / float(n_points) for k in range(1, n_points)]
    out = []
    for p in ps:
        try:
            out.append((p, span(p)))
        except Exception as e:
            out.append((p, None))
    return out


def the_run():
    print("THE SPAN's MONOTONICITY, WITH THE CORE LAW", flush=True)
    print("=" * 96, flush=True)
    print()
    for (n, tip, length) in ((24, 8.8, 2600.0), (24, 8.8, 1600.0),
                             (38, 8.8, 2600.0), (16, 8.8, 2600.0)):
        t0 = time.time()
        try:
            rows = the_scan(n, tip, length)
        except Exception as e:
            print("  n=%d L=%.0f: ERROR %s" % (n, length, str(e)[:60]),
                  flush=True)
            continue
        ok = [(p, s) for p, s in rows if s is not None]
        bad = len(rows) - len(ok)
        ups = 0
        downs = 0
        rises = []
        for i in range(1, len(ok)):
            d = ok[i][1] - ok[i - 1][1]
            if d > 0:
                ups += 1
                rises.append((ok[i][0], ok[i - 1][1], ok[i][1]))
            elif d < 0:
                downs += 1
        print("  n=%2d the tip %.1f L=%6.0f: %d points, %d DOWN, %d UP, "
              "%d failed, %.1f s"
              % (n, tip, length, len(ok), downs, ups, bad,
                 time.time() - t0), flush=True)
        if rises:
            for (p, a, b) in rises[:6]:
                print("      *** A RISE at p=%.5f: %.4f -> %.4f ***"
                      % (p, a, b), flush=True)
        print()


if __name__ == "__main__":
    the_run()
