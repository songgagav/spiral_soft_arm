"""IS THE SPAN MONOTONE IN p, AND CAN THE BRACKET BE CHEAPENED?

*** (2026-12-02) *** THE PROFILE SAYS THE SOLVE IS 99.99% THE BRACKET:
*** 1027 `_build` calls, 8.7 s, and the whole of it is the OUTWARD SCAN
*** (120 steps x 6 step sizes) plus the 59 builds of the "no solution"
*** report. *** So the bracket is the sweep's bottleneck, and a
*** 500-1600 mm sweep over (n, tip, length) cannot run without fixing
*** it. ***

*** *** TWO WAYS OUT, AND BOTH NEED THE SAME FACT: *** IS THE SPAN
*** MONOTONE IN `p`? *** If it is, the bracket does not need to SCAN at
*** all: a BISECTION over the whole range finds the root, and the
*** "no solution" case is decided by the two ENDS' signs alone. ***

*** *** AND `bore_r` IS 12 MILLION CALLS: *** the trim solver asks for
*** the bore at 120 positions per unit per iteration, and the bore's
*** law is a LINEAR INTERPOLATION over the units -- so the SAME
*** positions are asked for again and again, 60 times over. *** So the
*** bore's law is CACHEABLE, and the cache is keyed on the positions. ***
"""
import sys
import math
import time

sys.path.insert(0, '.')

import v29_arm
import v30_const as vc


def the_monotonic(n, tip, length):
    """the span at 60 values of p, and whether it is monotone."""
    dth = vc.TOTAL_CURL / (n - 1)
    b = math.log(v29_arm.BASE_DIA_MM / tip) / ((n - 1) * math.radians(dth))

    def build(p):
        sh = v29_arm._layout_shapes(1.0, b, p, dth, n)
        a = (tip / 2.0) / sh[0]["h_j"]
        return v29_arm._build(b, p, a, None, None, n, dth, 0.0)[1]

    ps = [k / 60.0 for k in range(1, 60)]
    spans = []
    for p in ps:
        try:
            spans.append(build(p))
        except Exception:
            spans.append(None)
    return ps, spans


def the_run():
    print("THE SPAN's MONOTONICITY IN p", flush=True)
    print("=" * 88, flush=True)
    print()
    for (n, tip, length) in ((8, 8.8, 1000.0), (16, 8.8, 1000.0),
                             (24, 8.8, 1000.0), (30, 8.8, 1600.0),
                             (38, 8.8, 1000.0)):
        t0 = time.time()
        ps, spans = the_monotonic(n, tip, length)
        ok = [(p, s) for p, s in zip(ps, spans) if s is not None]
        bad = [p for p, s in zip(ps, spans) if s is None]
        # the monotonicity: the sign of the successive differences
        ups = 0
        downs = 0
        for i in range(1, len(ok)):
            d = ok[i][1] - ok[i - 1][1]
            if d > 0:
                ups += 1
            elif d < 0:
                downs += 1
        print("  n=%2d the tip %.1f L=%.0f: %d points, %d up, %d down, "
              "%d degenerate, the range [%.1f, %.1f], %.1f s"
              % (n, tip, length, len(ok), ups, downs, len(bad),
                 min(s for _, s in ok), max(s for _, s in ok),
                 time.time() - t0), flush=True)
        if ups and downs:
            # where does it turn?
            for i in range(1, len(ok)):
                if ok[i][1] < ok[i - 1][1]:
                    print("      *** IT TURNS DOWN at p=%.4f (%.3f -> %.3f) "
                          "***" % (ok[i][0], ok[i - 1][1], ok[i][1]))
                    break
        print()


if __name__ == "__main__":
    the_run()
