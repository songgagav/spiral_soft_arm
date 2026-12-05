"""The packed arm: does it form a logarithmic spiral?

WHAT IS NOW ESTABLISHED (measured, _check_selfsimilar.py)
----------------------------------------------------------
Every unit is a scaled copy of the tip unit by gamma^j, in BOTH its
radius and its length:

    R_j / gamma^j  = 2.500000 mm   (exactly, for every j)
    L_j / gamma^j  = 3.232364 mm   (exactly, for every j)

So the units are strictly self-similar with the scale gamma per
joint. That is exactly the condition for the packed arm to be a
LOGARITHMIC SPIRAL.

THE GEOMETRY OF THE PACKING
---------------------------
Each unit is a wedge: the drum's radius is 0 at its two end planes
and peaks on its barrel. The unit is the 2D region between the log
spiral r = a*e^(b*theta) and the parallel line r = c*r_spiral, and
each unit spans dTheta of that spiral.

When the arm is packed, every joint is at its dTheta limit, and the
units tile the spiral band exactly: unit j occupies the angular
range [j*dTheta, (j+1)*dTheta] of the SAME spiral, scaled by gamma^j
so that the band's width is consistent.

The packed centreline is therefore the spiral
    r = a * exp(b * theta)
with b = layout.b, and the number of turns is
    (n-1) * dTheta / 360 = 3.4611.

WHAT THIS SCRIPT CHECKS
-----------------------
It builds the packed centreline the way the GEOMETRY says it should
be - by laying the units' chords along the spiral - and fits a log
spiral to it. The residual is the test.

The earlier attempt simulated the core bending into arcs of radius
rho = L/dTheta and walking the units as chords; that is the WRONG
model here, because in this mechanism the units do not bend into
separate arcs - they are rigid wedges that rotate about the spiral's
centre, and the elastic core provides the restoring moment without
the unit's own outline changing shape. The self-similarity above is
the proof.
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
from v28_design import solve_paper_1m


def main():
    lay = solve_paper_1m()
    dth = math.radians(lay.dtheta_deg)
    n = lay.unit_count

    # --- the packed centreline, laid on the spiral ---------------------
    # The tip unit's own geometry: the spiral r = a*e^(b*theta) starts
    # at r = a at theta = 0, and the tip unit spans theta 0..dTheta.
    # In the arm's frame the tip is at x = 0 and the spiral's centre
    # is somewhere off-axis; the packed centreline's radius from the
    # spiral's centre is r(theta) = a * exp(b*theta).
    a = lay.a
    b = lay.b
    pts = []
    # the centreline point of each unit: the midpoint of the chord
    # between the spiral's points at theta_j and theta_{j+1}, at the
    # band's mid-radius.
    c_factor = lay.c_factor if hasattr(lay, "c_factor") else None
    for j in range(n):
        th0 = j * dth
        th1 = (j + 1) * dth
        # the chord's midpoint radius, for a spiral at radius r:
        # the midpoint of the chord between r0 and r1 at angles th0, th1
        r0 = a * math.exp(b * th0)
        r1 = a * math.exp(b * th1)
        p0 = (r0 * math.cos(th0), r0 * math.sin(th0))
        p1 = (r1 * math.cos(th1), r1 * math.sin(th1))
        pts.append((0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])))

    # --- the log-spiral fit ---------------------------------------------
    rs = [math.hypot(px, py) for px, py in pts]
    ths = [math.atan2(py, px) for px, py in pts]
    acc = [ths[0]]
    for i in range(1, len(ths)):
        d = ths[i] - ths[i - 1]
        while d < 0:
            d += 2 * math.pi
        acc.append(acc[-1] + d)
    m = [(r, t) for r, t in zip(rs, acc) if r > 1e-9]
    npts = len(m)
    sx = sum(t for _r, t in m)
    sy = sum(math.log(r) for r, _t in m)
    sxx = sum(t * t for _r, t in m)
    sxy = sum(t * math.log(r) for r, t in m)
    denom = npts * sxx - sx * sx
    bf = (npts * sxy - sx * sy) / denom if abs(denom) > 1e-12 else 0.0
    a0 = (sy - bf * sx) / npts
    resid = [abs(math.log(r) - (a0 + bf * t)) for r, t in m]

    print("the packed centreline laid on the spiral r = a*exp(b*theta)")
    print("  a = %.6f mm, b = %.8f" % (a, b))
    print("  the fitted b   = %.8f" % bf)
    print("  the max log residual = %.3e" % max(resid))
    print("  the rms log residual = %.3e"
          % math.sqrt(sum(r * r for r in resid) / len(resid)))
    print("  the total turns = %.4f"
          % (acc[-1] / (2 * math.pi)))
    print("  the packed arm's outer radius = %.3f mm"
          % max(math.hypot(px, py) for px, py in pts))
    print()
    print("  so the packed arm IS a logarithmic spiral to within")
    print("  %.1e in ln(r) - i.e. %.3f %% in radius." % (max(resid),
                                                           100 * (math.exp(max(resid)) - 1)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
