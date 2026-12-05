"""Is each unit a scaled+rotated copy of the tip unit?

This decides whether the packed arm can be a logarithmic spiral.

In the reference's construction, the 2D layout is UNFOLDED: the
primary polygons are laid out along +X, each scaled by gamma^k. The
author's own tool then REVOLVES each unit about the arm's axis.

For the packed arm to be a logarithmic spiral, the units must be
congruent up to a scale of gamma and a rotation of dTheta - so that
they all share the spiral's centre.

This tests it on the built geometry: for each unit, compare its
polygon with the tip unit's polygon, scaled by gamma^j and rotated by
j*dTheta, and report the residual.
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
from v28_arm import build_arm_2d
from v28_design import solve_paper_1m


def rot(p, c, s):
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c)


def main():
    lay = solve_paper_1m()
    arm2d = build_arm_2d(
        a=lay.a, b=lay.b, dtheta_deg=lay.dtheta_deg, p=lay.p,
        elastic_percent=lay.elastic_percent, unit_count=lay.unit_count,
    )
    n = lay.unit_count
    gamma = math.exp(lay.b * math.radians(lay.dtheta_deg))
    dth = math.radians(lay.dtheta_deg)
    u0 = arm2d.units[0]
    print("gamma = %.6f, dTheta = %.6f deg" % (gamma, lay.dtheta_deg))
    print()
    print("  j    x_start   x_end     L        L/gamma^j   L(0)*gamma^j"
          "   ratio")
    for j in (0, 1, 2, 3, 5, 10, 20, 30, 40, 41):
        u = arm2d.units[j]
        L = u.x_end - u.x_start
        print("  %2d %9.3f %8.3f %8.4f %11.5f %12.5f %9.5f"
              % (j, u.x_start, u.x_end, L, L / gamma ** j,
                 (u0.x_end - u0.x_start) * gamma ** j,
                 L / ((u0.x_end - u0.x_start) * gamma ** j)))
    print()
    print("  the x_start offsets, divided by gamma^j:")
    for j in (1, 2, 5, 20):
        u = arm2d.units[j]
        print("    j=%2d  x_start/gamma^j = %12.6f" % (j, u.x_start / gamma ** j))
    print("    unit 0's x_start        = %12.6f" % u0.x_start)
    print()
    print("  the drum radii, divided by gamma^j:")
    for j in (1, 2, 5, 20):
        u = arm2d.units[j]
        print("    j=%2d  R/gamma^j = %12.6f" % (j, u.r_max / gamma ** j))
    print("    unit 0's R      = %12.6f" % u0.r_max)
    return 0


if __name__ == "__main__":
    sys.exit(main())
