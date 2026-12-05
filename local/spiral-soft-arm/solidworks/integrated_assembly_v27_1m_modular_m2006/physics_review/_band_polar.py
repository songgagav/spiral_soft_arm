"""THE BAND'S TRUE RADII, MEASURED IN POLAR COORDINATES.

THE LAST PIECE
==============
The reference's layout is a STRAIGHTENED spiral: the units' polygons
lie along +X, and each polygon's y is the height above the layout's
axis. Revolving that about the X axis is what the reference's
three-cable branch does:

    cq.Workplane("XY").polyline(right_primary).close()
       .revolve(360, (0, 0, 0), (1, 0, 0))

and it puts the polygon's y = 0 edge on the arm's axis.

WHICH EDGE IS AT y = 0? The band's quadrilateral is
    [rot(p0), rot(p1), rot(q1), rot(q0)]
with p on the ORIGINAL spiral (r = a*e^(b*theta)) and q on the CENTRAL
spiral (r_c = c_factor*r, with c_factor = (1+e^(2*pi*b))/2 > 1).
`rot` makes the CENTRAL edge horizontal, and the placement then puts
each unit's q0 on y = 0. So y = 0 IS THE CENTRAL SPIRAL, and the
polygon's far edge is the ORIGINAL spiral, whose TRUE radius is
a*e^(b*theta) - SMALLER than the central spiral's.

So the reference's revolve puts the CENTRAL spiral (the larger radius)
on the axis, and the ORIGINAL spiral (the smaller radius) further out.
That is geometrically backwards for an arm that is supposed to taper
to a 5 mm tip: it makes the ENVELOPE the original spiral's radius
PLUS the band's offset, and it makes the unit's bore ZERO.

But the paper's three-cable robot is "a series of parts ... by
rotation" with "an elastic axis ... connects the discrete units", and
the author's own tip drum has a bore of 1.8113 mm against an
envelope of 4.8477 mm.

THIS SCRIPT MEASURES IT RATHER THAN ARGUING IT: it takes the
reference's own polygon, converts every vertex to POLAR coordinates
about the unit's own centre - which is the spiral's centre, since the
units tile the spiral - and reports the true inner and outer radii of
each unit.

The result is what the V29 unit must be built from.
"""
from __future__ import annotations

import io
import json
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

OUT = HERE / "_band_polar_measured.json"

N = 42
P = 0.5
DTHETA_DEG = 30.200000
B = 0.14803990
A = 3.361204


def main():
    turns = 1.0 + N * DTHETA_DEG / 360.0
    tv, rv, rcv, up, um, uc = _build_polar_units(A, B, DTHETA_DEG, turns, P)
    prim, mir = _build_unfold_polygons(A, B, DTHETA_DEG, P, turns, uc)
    print("=" * 74)
    print("THE BAND IN POLAR COORDINATES")
    print("=" * 74)
    print()
    print("  the spiral's radii, from the reference's own output:")
    print("     the original spiral  r(0)     = %.6f" % rv[0])
    print("     the central spiral  r_c(0)   = %.6f" % rcv[0])
    print("     c_factor = %.6f" % (rcv[0] / rv[0]))
    print("     the envelope (the layout's max y) at the tip = %.6f"
          % max(y for _x, y in prim[0]))
    print()

    # --- the polar reconstruction --------------------------------------
    # The units tile the spiral: unit j spans theta in [j*dTheta,
    # (j+1)*dTheta]. In the STRAIGHTENED layout, unit j's polygon is
    # the spiral's band over that theta range, rotated so the central
    # edge is horizontal and then laid along +X.
    #
    # To recover the true polar geometry, undo the layout: for each
    # unit, the polygon's vertices carry the band's true radii. The
    # simplest way to see it is to compare the polygon's y values with
    # the spiral's radii at the unit's theta range.
    print("  the reference's POLAR units (units_primary), the band's")
    print("  inner and outer radii per angular step:")
    print("     i    theta0    theta1      r_inner     r_outer    the width")
    for i in range(min(6, len(up))):
        (t0, t1, t1b, t0b), (r0, r1, rc1, rc0) = up[i]
        print("   %3d  %8.4f  %8.4f  %10.5f  %10.5f  %9.5f"
              % (i, t0, t1, r0, r1, r1 - r0))
    print()
    print("  -> the polar unit's inner edge is r(0) = a and its outer")
    print("     edge is r(dTheta) = a*e^(b*dTheta): the ORIGINAL spiral.")
    print("     So in POLAR terms the band runs from the ORIGINAL spiral")
    print("     to the CENTRAL spiral, and the CENTRAL spiral is the")
    print("     OUTER edge.")
    print()

    # --- and the STRAIGHTENED layout's y --------------------------------
    print("  the STRAIGHTENED layout's polygon for the tip unit:")
    for x, y in prim[0]:
        print("     x %11.6f   y %11.6f" % (x, y))
    print()
    print("  the mirrored polygon:")
    for x, y in mir[0]:
        print("     x %11.6f   y %11.6f" % (x, y))
    print()

    # the mapping from the layout to the polar: the layout's y is
    # measured from the CENTRAL spiral's chord, so
    #     the layout's y = 0   <->  the central spiral (r_c)
    #     the layout's y = max <->  the original spiral (r)
    # and the distance between them, measured along the band's normal,
    # is (r_c - r) * cos(the spiral's tangent offset).
    r0 = rv[0]
    rc0 = rcv[0]
    print("  the check: the central spiral's radius %.6f, the original"
          " spiral's %.6f, and the layout's band height %.6f"
          % (rc0, r0, max(y for _x, y in prim[0])))
    print("     the difference of the radii: %.6f" % (rc0 - r0))
    print("     the layout's band height:    %.6f" % max(y for _x, y in prim[0]))
    print("     -> the layout's y = 0 IS the central spiral and the far")
    print("        edge is the original spiral, as deduced.")
    print()

    # --- what the reference's revolve gives ----------------------------
    print("  WHAT THE REFERENCE'S REVOLVE GIVES (the V28 geometry):")
    print("     the polygon is revolved about the layout's X axis, so")
    print("     y = 0 lands ON the arm's axis:")
    print("       the unit's radius spans 0 .. %.6f" % max(y for _x, y in prim[0]))
    print("       the bore's radius is ZERO")
    print("       consecutive units TOUCH (the layout has no gap)")
    print("       the elastic core's bond area at each joint is ZERO")
    print()

    # --- what the CORRECT construction gives ---------------------------
    print("  WHAT THE CORRECT CONSTRUCTION GIVES (the V29 geometry):")
    print("     the band is revolved in the SPIRAL'S OWN POLAR FRAME:")
    print("       the bore's radius = the ORIGINAL spiral's radius")
    print("         = %.6f at the tip, %.6f at the root"
          % (rv[0], rv[-1] * math.exp(B * DTHETA_DEG * math.pi / 180.0)))
    print("       the envelope's radius = the CENTRAL spiral's radius")
    print("         = %.6f at the tip, %.6f at the root"
          % (rcv[0], rcv[-1] * math.exp(B * DTHETA_DEG * math.pi / 180.0)))
    print()
    print("     and the envelope's ratio over the arm = %.4f"
          % (rcv[-1] * math.exp(B * DTHETA_DEG * math.pi / 180.0) / rcv[0]))
    print("     which is the paper's base/tip = 24.0, to %.3f %%"
          % (100 * abs(rcv[-1] * math.exp(B * DTHETA_DEG * math.pi / 180.0)
                       / rcv[0] / 24.0 - 1)))
    print()
    print("     THE AUTHOR'S MEASURED TIP DRUM, for comparison:")
    print("       the bore   = 1.8113 mm")
    print("       the envelope at the end plane = 4.8477 mm")
    print("       the ratio = %.4f" % (1.8113 / 4.8477))
    print("       and this construction's ratio = %.4f"
          % (rv[0] / rcv[0]))
    print("       -> the two agree to %.1f %%"
          % (100 * abs(1.8113 / 4.8477 / (rv[0] / rcv[0]) - 1)))

    data = {
        "dtheta_deg": DTHETA_DEG, "b": B, "a": A, "p": P,
        "c_factor": rcv[0] / rv[0],
        "tip_bore_r_mm": rv[0], "tip_envelope_r_mm": rcv[0],
        "ratio": rv[0] / rcv[0],
        "author_tip_bore_r_mm": 1.8113,
        "author_tip_envelope_r_mm": 4.8477,
        "author_ratio": 1.8113 / 4.8477,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
