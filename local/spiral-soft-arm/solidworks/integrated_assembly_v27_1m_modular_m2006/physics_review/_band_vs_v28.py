"""THE DECISIVE COMPARISON: the reference's band vs V28's band.

Everything comes down to ONE question: what is the band's INNER EDGE,
in the arm's radial coordinate?

The reference's `_build_unfold_polygons` builds the band as
    base = [rot(p0), rot(p1), rot(q1), rot(q0)]
with p on the ORIGINAL spiral (r = a*exp(b*theta)) and q on the CENTRAL
spiral (r = c_factor*a*exp(b*theta)), then rotates it so the CENTRAL
edge is horizontal, then lays it along +X.

So in the layout's frame, y = 0 is the ORIGINAL SPIRAL'S CHORD - a
straight line, not the arm's axis. The band's true radii are
    r_inner(theta) = a*exp(b*theta)
    r_outer(theta) = c_factor*a*exp(b*theta)
and the layout's y is the height ABOVE the inner chord.

The reference's 3-cable branch revolves the polygon about the LAYOUT
AXIS (the origin), which puts the inner chord ON the arm's axis. That
is the source of V28's pinch-to-zero drums.

The correct construction for the 1 m three-cable robot - the one the
paper describes ("discrete units" connected by "an elastic axis") -
is to revolve the band with the inner chord AT ITS TRUE RADIUS, so
that each unit is an ANNULUS whose bore carries the elastic axis.

This script:
  1. prints the reference's band for the 1 m parameters and works out
     the true radial offset (the original spiral's radius) at each
     unit;
  2. checks the paper's envelope: the tip's outer radius 2.5 mm and
     the root's 60 mm;
  3. prints what the band looks like in the (axis, radius) plane with
     the offset applied - the V29 unit.
"""
from __future__ import annotations

import io
import math
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
#: (2026-12-05) AND THE WRAPPER IS **HELD**, *** SO IT IS **NOT
#: *** GARBAGE-COLLECTED**: *** A `TextIOWrapper` **OWNS** ITS BUFFER
#: *** AND **CLOSES** IT WHEN COLLECTED, *** AND THAT BUFFER IS
#: *** `sys.stdout`'s OWN, *** SO THE COLLECTING CLOSES **THE CONSOLE**
#: *** FOR **EVERY MODULE THAT IMPORTS THIS ONE**. *** SEE
#: *** [[a-silent-return-is-a-degradation-nobody-counts]].
_THE_STDOUT = sys.stdout
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from v29_reference_geometry import _build_polar_units, _build_unfold_polygons

N = 42
DTHETA_DEG = 30.391651
P = 0.5


def band(a, b):
    turns = 1.0 + N * DTHETA_DEG / 360.0
    tv, rv, rcv, up, um, uc = _build_polar_units(a, b, DTHETA_DEG, turns, P)
    prim, mir = _build_unfold_polygons(a, b, DTHETA_DEG, P, turns, uc)
    return prim, rv, rcv, uc


def main():
    print("=" * 74)
    print("THE BAND, AND THE RADIAL OFFSET THAT TURNS IT INTO THE ARM")
    print("=" * 74)
    print()
    print("The polar units (the reference's own output) give the band's")
    print("true radii: the inner edge is the ORIGINAL spiral r = a*e^(b*theta)")
    print("and the outer edge is the CENTRAL spiral r = c_factor*r.")
    print()

    # choose a, b so that the ENVELOPE (the outer edge) is 2.5 at the tip
    # and 60 at the root, and the length is 1000.
    # the outer edge's radius at the tip = c_factor*a ; at the root =
    # c_factor*a*e^(b*(N-1)*dTheta) ... but careful, the outer edge at the
    # ROOT unit's ROOT end is at theta = N*dTheta.
    # Solve: c_factor*a = 2.5 and c_factor*a*e^(b*N*dTheta) = 60, with the
    # length constraint giving the third equation.
    c_factor = (1 - P) + P * math.exp(2 * math.pi * 0.14613214)

    best = None
    for bi in range(200):
        b = 0.05 + 0.001 * bi
        for ai in range(80):
            a = 1.0 + 0.1 * ai
            prim, rv, rcv, uc = band(a, b)
            if uc != N:
                continue
            length = max(x for x, _y in prim[-1])
            if length <= 0:
                continue
            # the outer edge's radius: the band's y + the inner radius.
            # The inner radius at the unit j's centre is r_mid.
            # The tip unit's outer edge at the layout's y_top plus the
            # inner radius at theta=0.
            tip_inner = rv[0]
            tip_outer_y = max(y for _x, y in prim[0])
            root_inner = rv[-1]
            root_outer_y = max(y for _x, y in prim[-1])
            tip_outer = tip_inner + tip_outer_y
            root_outer = root_inner + root_outer_y
            # scale a so the length is 1000
            a2 = a * 1000.0 / length
            f = a2 / a
            score = (abs(tip_outer * f - 2.5) / 2.5
                     + abs(root_outer * f - 60.0) / 60.0)
            if best is None or score < best["score"]:
                best = {"a": a2, "b": b, "score": score,
                        "tip_outer": tip_outer * f,
                        "root_outer": root_outer * f,
                        "tip_inner": tip_inner * f,
                        "root_inner": root_inner * f}
    print("the best fit (the envelope 2.5 at the tip, 60 at the root,"
          " 1000 long):")
    print("   a      = %.6f mm" % best["a"])
    print("   b      = %.8f" % best["b"])
    print("   the tip:  the inner radius %8.4f  the outer radius %8.4f"
          % (best["tip_inner"], best["tip_outer"]))
    print("   the root: the inner radius %8.4f  the outer radius %8.4f"
          % (best["root_inner"], best["root_outer"]))
    print("   the total relative error: %.4f%%" % (100 * best["score"]))
    print()

    # now the geometry of the units
    prim, rv, rcv, uc = band(best["a"], best["b"])
    print("   the units' inner radii (the original spiral) and the band's"
          " outer edge:")
    for j in (0, 1, 5, 20, 41):
        poly = prim[j]
        ys = [y for _x, y in poly]
        xs = [x for x, _y in poly]
        inner = rv[j]
        outer = rv[j] + max(ys)
        print("     unit %2d: x %9.4f..%9.4f  L %8.4f  the band's y"
              " %7.4f..%7.4f  -> the radii %8.4f..%8.4f"
              % (j, min(xs), max(xs), max(xs) - min(xs), min(ys), max(ys),
                 inner, outer))
    print()
    print("   the tip unit's polygon, in the layout's frame:")
    for x, y in prim[0]:
        print("      x %10.5f  y %10.5f" % (x, y))
    print()
    print("   NOTE the band's y goes to 0 at the unit's ENDS, so the")
    print("   band's WIDTH vanishes there. Revolved about the layout axis")
    print("   (which is what the reference and V28 do) that gives a drum")
    print("   that pinches to r = 0 at both ends - V28's geometry.")
    print()
    print("   But the true inner radius is NOT 0: it is the original")
    print("   spiral's radius at that station, r_inner = %.4f at the tip"
          % best["tip_inner"])
    print("   and %.4f at the root." % best["root_inner"])
    print("   So the correct revolved unit has:")
    print("      the inner radius = the original spiral's radius")
    print("      the outer radius = the central spiral's radius")
    print("   i.e. each unit is an ANNULUS, and the bore carries the")
    print("   elastic axis. That is what the paper describes and what")
    print("   the author's printed parts show.")
    print()
    print("   the tip unit's polygon, REVOLVED ABOUT THE ARM'S AXIS")
    print("   (the y offset by the original spiral's radius):")
    r_in = rv[0]
    for x, y in prim[0]:
        print("      x %10.5f  r %10.5f" % (x, y + r_in))
    print()
    print("   -> the band's y=0 edge becomes r = %.4f (the BORE) and the"
          % r_in)
    print("      band's top edge becomes r = %.4f (the envelope)." % (r_in + max(y for _x, y in prim[0])))
    print()
    print("   BUT the band's y = 0 only along the unit's CHORD, so the")
    print("   bore's radius varies along the unit by the spiral's own")
    print("   curvature. The reference's approach (a flat band revolved)")
    print("   accepts that; the bore is therefore slightly conical.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
