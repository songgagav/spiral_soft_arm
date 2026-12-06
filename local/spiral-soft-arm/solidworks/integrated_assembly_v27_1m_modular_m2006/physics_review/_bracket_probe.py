"""IS "no solution for p" A GEOMETRIC TRUTH, OR A BRACKETING FAILURE?

*** (2026-12-01) *** The layout's solver does this:

    lo, hi = 0.02, 0.98
    flo = build(lo)[1] - span_len
    fhi = build(hi)[1] - span_len
    assert flo * fhi < 0, "no solution for p"

*** THE ASSERT IS A BRACKETING TEST, NOT A SOLVABILITY TEST. *** If
*** the root lies OUTSIDE [0.02, 0.98] -- and `build` is monotone in
*** p -- the assert fires while a perfectly good solution exists
*** just outside the bracket. ***

*** AND THAT MATTERS A LOT HERE, because: ***

* The core's stress goes as **R^-0.75**, and R is the ARC's radius.
* The arc's length is the drum's length plus the gap.
* The drum's length is set by the layout's spacing.
* **FEWER UNITS MEANS LONGER DRUMS MEANS A BIGGER R MEANS A LOWER
  STRESS.** The sweeps confirmed it: n=24 gives 23.83 MPa and n=30
  gives 30.94 MPa.
* **AND THE SWEEP'S FAILURES ARE ALL AT n <= 23** -- "no solution for
  p" -- which is exactly where the design would be BEST if it solved.

*** SO THE BRACKET MAY BE EXCLUDING THE OPTIMUM. *** This module
*** scans p over the WHOLE range [0, 1] and reports where the root
*** actually is.
"""
import sys
import math

sys.path.insert(0, '.')

import v29_arm
import v30_const as vc


def the_scan(n, dtheta, tip, span_len):
    """Scan p over [0, 1] and find where the root is."""
    target_rr = v29_arm.BASE_DIA_MM / tip
    b = math.log(target_rr) / ((n - 1) * math.radians(dtheta))

    def build(p, core=None):
        sh = v29_arm._layout_shapes(1.0, b, p, dtheta, n)
        a = (tip / 2.0) / sh[0]["h_j"]
        return v29_arm._build(b, p, a, core, None, n, dtheta)

    xs = []
    for k in range(0, 201):
        p = k / 200.0
        try:
            L = build(p)[1]
        except Exception as e:
            xs.append((p, None, str(e)[:40]))
            continue
        xs.append((p, L, None))

    ok = [(p, L) for p, L, e in xs if L is not None]
    if not ok:
        return None, None, xs
    # the root of L(p) - span_len
    root = None
    for (p0, L0), (p1, L1) in zip(ok[:-1], ok[1:]):
        f0 = L0 - span_len
        f1 = L1 - span_len
        if f0 == 0:
            root = p0
            break
        if f0 * f1 < 0:
            root = p0 + (p1 - p0) * (0 - f0) / (f1 - f0)
            break
    return root, ok, xs


def main():
    print("=" * 112)
    print("IS THE p BRACKET EXCLUDING THE ROOT?   (the bracket is [0.02, 0.98])")
    print("=" * 112)
    print()
    for n in (16, 18, 20, 21, 22, 23, 24, 26, 30):
        dtheta = vc.TOTAL_CURL / (n - 1)
        tip = 8.8
        print("  n = %2d, the turn %8.4f deg, the tip %4.1f:" % (n, dtheta, tip))
        for span in (1000.0,):
            try:
                root, ok, xs = the_scan(n, dtheta, tip, span)
            except Exception as e:
                print("     the scan itself failed: %s" % str(e)[:60])
                continue
            if root is None:
                # where does L(p) live?
                if ok:
                    print("     NO ROOT for the span %.0f; the span's range "
                          "[%.1f, %.1f]"
                          % (span, min(l for _, l in ok), max(l for _, l in ok)))
                else:
                    print("     the build failed at every p")
                continue
            inside = 0.02 <= root <= 0.98
            print("     the root is at p = %.6f   %s"
                  % (root, "INSIDE the bracket" if inside
                     else "*** OUTSIDE THE BRACKET -- the assert is a "
                          "BRACKETING FAILURE, not a truth ***"))
        print()


if __name__ == "__main__":
    main()
