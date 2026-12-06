"""HOW MANY BUILDS DOES THE LAYOUT ACTUALLY COST, AND DOES IT CONVERGE?

*** (2026-12-02) *** The optimisation (the bisection, the warm bracket,
*** the memoized bore, the warm-started core) made the BARE solve 1500x
*** faster -- n = 52 went from over ten minutes to 0.4 s. *** But THE
*** FULL LAYOUT (`v30_layout.the_layout`) is still slow, and the profile
*** never came back, so the COST IS COUNTED DIRECTLY: *** every `_build`
*** increments a counter, and both fixed points report how many rounds
*** they took. ***

*** *** AND THE COUNTS ARE THE DIAGNOSIS: *** if the outer loop runs all
*** 120 rounds, it is NOT CONVERGING (the sag oscillates), and no
*** amount of inner-loop speed will help -- the fix would be a damping
*** term. *** If it converges in 5 rounds but each round still costs 60
*** inner rounds, the warm start is not working. ***
"""
import sys
import time

sys.path.insert(0, '.')

import v29_arm
import v30_layout as vl
import v30_const as vc

# *** THE BUILD COUNTER. *** It wraps `_build`, so it counts EVERY build
# *** the solver makes -- in the bare bracket, in the inner fixed point,
# *** and in the outer one alike.
THE_COUNT = [0]
_the_build = v29_arm._build


def the_counting_build(*args, **kw):
    THE_COUNT[0] += 1
    return _the_build(*args, **kw)


v29_arm._build = the_counting_build


def the_run():
    print("THE LAYOUT's COST, COUNTED", flush=True)
    print("=" * 76, flush=True)
    print()
    for (n, L) in ((24, 2600.0),):
        THE_COUNT[0] = 0
        t0 = time.time()
        try:
            lay = vl.the_layout(n_units=n, dtheta_deg=vc.TOTAL_CURL / (n - 1),
                                tip_dia_mm=8.8, length_mm=L,
                                use_cache=False)
            print("  n=%d L=%.0f: %8.1f s, %8d builds, the span %.4f"
                  % (n, L, time.time() - t0, THE_COUNT[0],
                     lay.units[-1].x_end - lay.units[0].x_start), flush=True)
        except Exception as e:
            print("  n=%d L=%.0f: %8.1f s, %8d builds -> %s"
                  % (n, L, time.time() - t0, THE_COUNT[0], str(e)[:60]),
                  flush=True)
    print()
    print("  *** THE COUNT PER SECOND: ***", flush=True)
    print("      %.0f builds/s" % (THE_COUNT[0] / max(1e-9,
                                                     time.time() - t0)),
          flush=True)


if __name__ == "__main__":
    the_run()
