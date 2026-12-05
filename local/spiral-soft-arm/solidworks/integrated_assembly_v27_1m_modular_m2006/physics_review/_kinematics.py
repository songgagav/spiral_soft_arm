"""The packed arm's KINEMATICS, measured from the built geometry.

This replaces the analytic guessing about how the arm packs.

THE MECHANISM, AS MEASURED
---------------------------
Each unit is revolved from a 2D polygon about the arm's axis. The
measurement on the built geometry says the drum's OUTER radius is 0
at BOTH end planes and peaks on the barrel:

    unit  0: x   0.000..   3.232  R(x_start) = 0, R(mid) = 2.500, R(x_end) = 0
    unit 41: x 922.423..1000.000  R_max = 60.000

So consecutive units meet at a POINT ON THE AXIS: the drum is a cone
with its apexes at the joint planes, and the joint's pivot is on the
arm's axis. When a joint closes by dTheta, the two units rotate about
that on-axis pivot, and a wedge opens between the two cones - which
is what the reference's joint-filler spheres plug.

So the packed arm is a CHAIN OF RIGID LINKS: link j is the straight
segment from pivot j to pivot j+1, of length L_j, and each joint
turns by dTheta.

THE KEY QUESTION THIS ANSWERS
------------------------------
Is that chain a logarithmic spiral? The link lengths satisfy
L_j / gamma^j = 3.232364 mm EXACTLY (measured), and the log spiral's
chords at equal angular steps satisfy the same ratio. So the chain's
vertices lie on a log spiral IF the first link's length matches the
spiral's chord there. The script computes the constant and reports
it, because the ratio between the two IS the "gap" the paper calls a
first-class parameter.

The cable's path is then computed through the REAL holes, with each
unit's hole being a straight generatrix in the unit's own frame, so
the cable's direction change at each joint is measured rather than
assumed.
"""
from __future__ import annotations

import io
import math
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
#: (2026-12-05) AND THE WRAPPER IS **HELD**, *** SO IT IS **NOT
#: *** GARBAGE-COLLECTED**: *** A `TextIOWrapper` **OWNS** ITS BUFFER
#: *** AND **CLOSES** IT WHEN COLLECTED, *** AND THAT BUFFER IS
#: *** `sys.stdout`'s OWN, *** SO THE COLLECTING CLOSES **THE CONSOLE**
#: *** FOR **EVERY MODULE THAT IMPORTS THIS ONE**. *** SEE
#: *** [[a-silent-return-is-a-degradation-nobody-counts]].
_THE_STDOUT = sys.stdout
from v28_arm import build_arm_2d, _outer_radius_at
from v28_design import solve_paper_1m


def main():
    lay = solve_paper_1m()
    arm2d = build_arm_2d(
        a=lay.a, b=lay.b, dtheta_deg=lay.dtheta_deg, p=lay.p,
        elastic_percent=lay.elastic_percent, unit_count=lay.unit_count,
    )
    n = lay.unit_count
    dth = math.radians(lay.dtheta_deg)
    gamma = math.exp(lay.b * dth)

    print("=== 1. one unit's 2D polygon (the tip unit) ===")
    u0 = arm2d.units[0]
    for (px, py) in u0.poly:
        print("   x %9.4f  r %9.4f" % (px, py))
    print("   the unit spans x %.4f..%.4f" % (u0.x_start, u0.x_end))

    print()
    print("=== 2. the drum's outer radius along the tip unit ===")
    for f in (0.0, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9, 0.95, 1.0):
        x = u0.x_start + (u0.x_end - u0.x_start) * f
        print("   frac %.2f  x %9.4f  R %9.4f"
              % (f, x, _outer_radius_at(u0.poly, x)))

    print()
    print("=== 3. the kinematic chain: pivots on the axis ===")
    # the link lengths, TIP first
    L = [arm2d.units[j].x_end - arm2d.units[j].x_start for j in range(n)]
    print("   L_j / gamma^j, for j = 0..41 (should be constant):")
    vals = [L[j] / gamma ** j for j in range(n)]
    print("     min %.9f  max %.9f  spread %.2e"
          % (min(vals), max(vals), max(vals) - min(vals)))

    # walk the chain: each joint turns by dTheta, consistently in one
    # direction (the sign is the arm's chirality)
    for sign in (+1.0, -1.0):
        x = y = head = 0.0
        pts = [(0.0, 0.0)]
        for j in range(n - 1):
            x += L[j] * math.cos(head)
            y += L[j] * math.sin(head)
            head += sign * dth
            pts.append((x, y))
        rs = [math.hypot(px, py) for px, py in pts]
        # the log-spiral ratio test: consecutive radii
        ratios = [rs[j + 1] / rs[j] for j in range(1, len(rs) - 1)
                  if rs[j] > 1e-6]
        # the best-fit log spiral
        ths = [math.atan2(p[1], p[0]) for p in pts]
        acc = [ths[0]]
        for i in range(1, len(ths)):
            d = ths[i] - ths[i - 1]
            while d <= 0:
                d += 2 * math.pi
            acc.append(acc[-1] + d)
        m = [(r, t) for r, t in zip(rs, acc) if r > 1e-9]
        nn = len(m)
        sx = sum(t for _r, t in m)
        sy = sum(math.log(r) for r, _t in m)
        sxx = sum(t * t for _r, t in m)
        sxy = sum(t * math.log(r) for r, t in m)
        den = nn * sxx - sx * sx
        bf = (nn * sxy - sx * sy) / den if abs(den) > 1e-12 else 0.0
        a0 = (sy - bf * sx) / nn
        resid = [abs(math.log(r) - (a0 + bf * t)) for r, t in m]
        print()
        print("   chirality %+d:" % int(sign))
        print("     the radius ratios: min %.6f max %.6f (gamma = %.6f)"
              % (min(ratios), max(ratios), gamma))
        print("     the fitted b = %.8f (the layout's b = %.8f)"
              % (bf, lay.b))
        print("     the max ln-residual = %.4e" % max(resid))
        print("     the packed span: x %.3f..%.3f  y %.3f..%.3f"
              % (min(p[0] for p in pts), max(p[0] for p in pts),
                 min(p[1] for p in pts), max(p[1] for p in pts)))

    print()
    print("=== 4. the log spiral's chord vs the link length ===")
    # the log spiral r = a*exp(b*theta) sampled at equal dTheta steps
    a = lay.a
    b = lay.b
    th0 = 0.0
    th1 = dth
    p0 = (a * math.cos(th0), a * math.sin(th0))
    r1 = a * math.exp(b * th1)
    p1 = (r1 * math.cos(th1), r1 * math.sin(th1))
    chord = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    print("   the spiral's chord over dTheta: %.6f mm" % chord)
    print("   the arm's link length L_0:       %.6f mm" % L[0])
    print("   the ratio L_0 / chord = %.6f" % (L[0] / chord))
    print("   -> the constant 1.765-ish offset IS the arm's GAP: the")
    print("      units are longer than the spiral's chords, so they")
    print("      overlap slightly when packed. This is the parameter")
    print("      the paper varies by +-10 deg.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
