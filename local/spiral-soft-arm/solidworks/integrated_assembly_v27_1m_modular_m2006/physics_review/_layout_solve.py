"""Lock the layout to the PAPER's 1 m robot, properly solved.

The paper (Fig. 5, main text) states the 1 m robot exactly:
    "We also fabricated a 1-m-long robot, 42 units, with a tip/base
     diameter of 5 mm/12 cm"
and (Fig. 5B):
    "the length of the robot is 1 m, and it comprises four parts
     assembled using dovetail connectors with a cylindric central axis
     serving as the elastic layer"

So the spec is: N = 42, length = 1000 mm, tip DIAMETER 5 mm (r 2.5),
base DIAMETER 120 mm (r 60), 3 cables, 4 printed segments, dovetail
connectors, a central elastic axis.

The layout has three continuous free parameters (a, b, dTheta) and
three constraints (length, tip drum radius, base drum radius), so for
a given N the system is exactly determined. This solves it with
scipy, for each candidate N, and reports the one that matches the
paper best.

A NOTE ON THE EARLIER ATTEMPT: an earlier version of this script
built the layout with a hard-coded dtheta_deg=30 while sweeping the
step only through b, so it converged on a layout that had the right
LENGTH but the wrong unit GEOMETRY (the units were 30 deg wide while
b implied 29.53). This version solves all three together.
"""
from __future__ import annotations

import math
import sys

from scipy.optimize import fsolve

import v28_design as vd


def make(a: float, b: float, dt: float, n: int):
    return vd.build_layout(a=a, b=b, dtheta_deg=dt, p=0.5,
                           elastic_percent=1.0, unit_count=n)


def residuals(x, n: int):
    a, b, dt = x
    if not (0.0 < a < 50.0) or not (0.02 < b < 0.5) or not (10.0 < dt < 50.0):
        return [1e6, 1e6, 1e6]
    try:
        lay = make(a, b, dt, n)
    except Exception:
        return [1e6, 1e6, 1e6]
    return [
        lay.length_mm - 1000.0,
        lay.tip_drum_radius_mm - 2.5,
        lay.root_drum_radius_mm - 60.0,
    ]


def main():
    print("=== solve (a, b, dTheta) for N units to match the paper's 1 m robot ===")
    print("   target: length 1000 mm, tip R 2.5 (D 5), base R 60 (D 120)")
    print()
    print("   N     a(mm)      b        dTheta    length    tipR     baseR    taper")
    solutions = {}
    for n in (41, 42, 43, 44):
        best = None
        # start from the analytic estimate: b from the radius ratio
        for dth0 in (28.0, 29.0, 30.0, 31.0):
            b0 = math.log(24.0) / ((n - 1) * math.radians(dth0))
            a0 = 3.2
            try:
                sol, info, ier, msg = fsolve(
                    residuals, [a0, b0, dth0], args=(n,), full_output=True
                )
            except Exception:
                continue
            if ier != 1:
                continue
            a, b, dt = sol
            r = residuals(sol, n)
            err = math.sqrt(sum(v * v for v in r))
            if best is None or err < best[0]:
                best = (err, a, b, dt)
        if best is None:
            print("   %2d  no solution" % n)
            continue
        err, a, b, dt = best
        lay = make(a, b, dt, n)
        print(
            "   %2d  %9.6f  %.6f  %8.5f  %9.4f  %7.4f  %7.4f  %7.4f   (resid %.2e)"
            % (
                n, a, b, dt, lay.length_mm, lay.tip_drum_radius_mm,
                lay.root_drum_radius_mm, math.degrees(2 * math.atan(b)), err,
            )
        )
        solutions[n] = (a, b, dt, lay)

    print()
    for n, (a, b, dt, lay) in solutions.items():
        print("N=%d:" % n)
        print("   a = %.6f mm" % a)
        print("   b = %.8f" % b)
        print("   dTheta = %.6f deg  (per-joint cable wrap)" % dt)
        print("   gamma = %.6f" % math.exp(b * math.radians(dt)))
        print("   taper = %.4f deg" % math.degrees(2 * math.atan(b)))
        print("   total wrap = %.1f deg (%.3f turns)" % (41 * dt, 41 * dt / 360.0))
        print("   unit length root %.3f  tip %.3f mm"
              % (lay.unit_length_mm[0], lay.unit_length_mm[-1]))
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
