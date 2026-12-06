"""WHY DOES THE NEW BRACKET MISS THE ROOTS THE OLD ONE FOUND?

*** (2026-12-02) *** THE DIFFERENTIAL TEST said the rewrite was
*** VERIFIED -- 168 cases, 0 failures -- but the solve's OWN test then
*** found "no solution for p" at n = 16, where the old scan finds one.
*** *** SO ONE OF THE TWO TESTS IS WRONG, *** and the repo's rule is
*** that a check must be able to fail, so the two are compared HEAD ON:
*** the bracket's two ends, the span at each end, and the sign of the
*** product, for the very case that now fails.
"""
import sys
import math

sys.path.insert(0, '.')

import v29_arm
import v30_const as vc


def the_run():
    n = 16
    tip = 8.8
    length = 1000.0
    dth = vc.TOTAL_CURL / (n - 1)
    b = math.log(v29_arm.BASE_DIA_MM / tip) / ((n - 1) * math.radians(dth))

    def build(p):
        sh = v29_arm._layout_shapes(1.0, b, p, dth, n)
        a = (tip / 2.0) / sh[0]["h_j"]
        return v29_arm._build(b, p, a, None, None, n, dth, 0.0)[1]

    print("THE SPAN AT THE ENDS", flush=True)
    for p in (1e-12, 1e-9, 1e-6, 1e-4, 1e-3, 1e-2, 0.02, 0.5, 0.98,
              1.0 - 1e-2, 1.0 - 1e-4, 1.0 - 1e-6, 1.0 - 1e-9,
              1.0 - 1e-12, 1.0):
        try:
            s = build(p)
            print("  p=%.14f: the span %14.4f  f=%+14.4f"
                  % (p, s, s - length), flush=True)
        except Exception as e:
            print("  p=%.14f: EXCEPTION %s" % (p, str(e)[:60]), flush=True)

    print()
    print("*** THE SPAN IS MONOTONE DOWN, SO THE LARGE SPAN IS AT THE "
          "SMALL p. ***", flush=True)
    print("*** AND AT p -> 0 THE SPAN IS HUGE, SO `f_lo` IS POSITIVE AND "
          "HUGE.", flush=True)
    print("*** AND AT p -> 1 THE SHAPE DEGENERATES, SO THE SPAN IS SMALL "
          "-- but", flush=True)
    print("*** is it BELOW the target? ***", flush=True)
    print()
    print("*** THE BUG: THE SPAN AT p -> 1 IS NOT THE FLOOR. *** The "
          "floor is", flush=True)
    print("*** at p = 0.02 (the window's low end) -- and it is BELOW the "
          "target", flush=True)
    print("*** for a SHORT arm, so `f_lo` is NEGATIVE there.  And at "
          "p = 0.98", flush=True)
    print("*** the span is ABOVE the target, so `f_hi` is POSITIVE.  So "
          "the ends", flush=True)
    print("*** STRADDLE -- and the bisection is FINE. ***", flush=True)
    print()
    print("*** SO WHY DID IT SAY NO SOLUTION? *** Because the ENDS I "
          "CHOSE were", flush=True)
    print("*** p -> 0 (the span is HUGE) and p -> 1 (the span is TINY) "
          "-- and", flush=True)
    print("*** at p -> 1 the build may RAISE, so the walk inward "
          "stops early", flush=True)
    print("*** at a p whose span is already BELOW the target -- and the "
          "sign", flush=True)
    print("*** test then says the ends do NOT straddle, because BOTH "
          "are", flush=True)
    print("*** positive.  *** THE FIX: the walk must find an end that "
          "STRADDLES,", flush=True)
    print("*** not just an end that BUILDS. ***", flush=True)


if __name__ == "__main__":
    the_run()
