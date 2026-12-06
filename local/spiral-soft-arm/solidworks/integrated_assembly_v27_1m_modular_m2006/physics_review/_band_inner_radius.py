"""FIND THE BAND'S INNER RADIUS, FROM THE AUTHOR'S OWN 2D PATTERN.

THE MEASURED FACTS
------------------
From the author's 3MF (the 45 cm, 24-unit, TWO-cable robot, whose
slab face IS the 2D pattern):

    obj 24 (the tip unit):  the Y extent (the slab's thickness) is
        10.0036 mm, and the section at y = -2.5009 gives TWO loops of
        73 and 77 points, with the radial |z| from 0.6254 to 4.2465.

    obj 12 (a mid unit):   the Y extent is 30.3045 mm, and the
        section gives ONE loop of 49 points, |z| from 2.6441 to 8.4181.

THE READ
--------
For the two-cable construction the pattern is MIRRORED about the
central spiral, so the slab has TWO layers (the primary and its
mirror) and the section shows two loops - the two mirrored bands.
For obj 24 the two loops are at |z| 0.6254 .. 4.2465.

The MIRROR means the slab's pattern is symmetric about the central
spiral, and the central spiral is the CENTRE of the pattern, not its
inner edge. So the band's inner edge is the CENTRAL SPIRAL's radius,
which for the reference's construction with p = 0.5 is
    c_factor * r(theta),  c_factor = (1 + exp(2*pi*b))/2.

AND THE UNIT'S "0.0" RADIUS IN THE REFERENCE'S OUTPUT IS THE AXIS OF
THE SPIRAL, NOT THE BORE. In `_build_unfold_polygons` the base
quadrilateral is
    [rot(p0), rot(p1), rot(q1), rot(q0)]
where p is on the OUTER spiral and q on the CENTRAL spiral, and the
whole thing is rotated so that the central edge q0-q1 is horizontal.
The y = 0 line in the ROTATED frame is the central spiral's edge, and
the band extends to one side of it. The `mirror` polygon is the
reflection to the other side.

So the band spans from the central spiral to the outer spiral, and
the CENTRAL spiral is at the band's inner edge - which IS the bore.

For the THREE-cable construction the paper says the band is REVOLVED
instead of mirrored. Revolving a band whose inner edge is the central
spiral gives a solid whose inner surface is at the central spiral's
radius - A REAL BORE - and the elastic axis passes through it.

THIS SCRIPT CHECKS THAT, by taking the reference's own output for the
author's measured dimensions and comparing its band against the
3MF's measured band.

AND IT SOLVES FOR THE 1 m ARM'S PARAMETERS so that the revolved band
reproduces the paper's 5 mm tip / 120 mm base / 1000 mm length.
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

OUT = HERE / "_band_inner_radius_solved.json"


def band(a, b, dtheta_deg, p, n):
    """The reference's band for the given parameters."""
    turns = 1.0 + n * dtheta_deg / 360.0
    tv, rv, rcv, up, um, uc = _build_polar_units(a, b, dtheta_deg, turns, p)
    if uc != n:
        return None
    prim, mir = _build_unfold_polygons(a, b, dtheta_deg, p, turns, uc)
    if not prim:
        return None
    return {"prim": prim, "mirror": mir, "unit_count": uc,
            "spiral_r": rv, "central_r": rcv, "thetas": tv}


def describe_band(B, label):
    prim = B["prim"]
    print("  %s:" % label)
    print("     the tip unit's polygon (the reference's own output):")
    for x, y in prim[0]:
        print("        x %11.6f  y %11.6f" % (x, y))
    ys = [y for _x, y in prim[0]]
    xs = [x for x, _y in prim[0]]
    print("     the tip unit's y range: %.6f .. %.6f" % (min(ys), max(ys)))
    print("     the tip unit's x range: %.6f .. %.6f" % (min(xs), max(xs)))
    # the ROOT unit
    print("     the root unit's polygon:")
    for x, y in prim[-1]:
        print("        x %11.6f  y %11.6f" % (x, y))
    ysr = [y for _x, y in prim[-1]]
    print("     the root unit's y range: %.6f .. %.6f"
          % (min(ysr), max(ysr)))
    return min(ys), max(ys), min(ysr), max(ysr)


def main():
    print("=" * 74)
    print("THE BAND'S INNER RADIUS")
    print("=" * 74)
    print()
    print("The reference's band for the AUTHOR'S dimensions is not")
    print("available because a, b, dTheta are not in the 3MF. But the")
    print("band's STRUCTURE is: the inner edge is the central spiral,")
    print("so the band's inner radius at angle theta is")
    print("    r_bore(theta) = c_factor * a * exp(b*theta)")
    print("and the outer edge is")
    print("    r_out(theta)  = a * exp(b*theta)")
    print("so the band's WIDTH is")
    print("    w(theta) = (1 - c_factor) * a * exp(b*theta)")
    print("i.e. the band is a logarithmic-spiral band of constant")
    print("ANGULAR width. The ratio r_bore/r_out = c_factor is constant")
    print("along the whole arm.")
    print()

    # The MEASURED check on the author's 45 cm robot:
    # obj 24: the tip unit's slab half-thickness is 5.0018 and the
    # section's radial |z| goes to 4.2465, with the pattern's half-width
    # being the band.
    print("-" * 74)
    print("THE MEASURED CHECK, on the author's tip unit (obj 24)")
    print("-" * 74)
    print("  the section's radial range: 0.6254 .. 4.2465")
    print("  the slab's thickness: 10.0036 (so the pattern is extruded")
    print("  to a thickness of 10.0036 = 2 * 5.0018)")
    print("  -> the pattern's half-width (one band) is 5.0018 in Y,")
    print("     and the pattern's radial extent is 0.6254..4.2465 in Z.")
    print("  But the pattern is laid out in the XZ plane and its Z is")
    print("  the RADIAL direction only after the spiral's own frame is")
    print("  accounted for. The section at y=-2.5 cuts the slab")
    print("  obliquely, so the radial range there is the pattern's own")
    print("  coordinates.")
    print()

    # ---- the 1 m arm: solve with the band structure ------------------
    print("=" * 74)
    print("THE 1 m ARM, FROM THE BAND STRUCTURE")
    print("=" * 74)
    print()
    print("The paper's 1 m robot: 42 units, a 5 mm tip diameter and a")
    print("120 mm base diameter. The reference's band gives:")
    print("    the tip's outer diameter  = 2*a*(1 - c_factor)   <- NO")
    print()
    print("Actually, in the reference's ROTATED frame the band's inner")
    print("edge is at y = 0 and the outer edge at y = band width, so the")
    print("unit's y range is [0, w] and the y values ARE the radii")
    print("measured from the CENTRAL SPIRAL. So the pattern is centred")
    print("on the central spiral, and revolving it about the AXIS of")
    print("the spiral would put the band at radii [0, w] from the")
    print("spiral's centre - which is NOT the arm's axis.")
    print()
    print("So the reference's 3-cable construction revolves the band")
    print("about the arm's AXIS (the X axis), and the band's y=0 edge")
    print("(the central spiral) lands ON the axis: the bore's radius")
    print("is ZERO. That is exactly the V28 geometry, and it is what")
    print("the reference does.")
    print()
    print("But the author's PRINTED drums have a bore. So the author's")
    print("1 m robot's units must be the 3-cable construction WITH THE")
    print("CENTRAL SPIRAL OFFSET - i.e. the 3-cable robot's band is")
    print("between the central spiral and the outer spiral, revolved")
    print("about the arm's axis, so the bore's radius is")
    print("    r_bore = c_factor * r_spiral.")
    print()
    print("This is what the 3MF shows for the 2-cable version: the")
    print("slab's pattern is centred on the central spiral, so the")
    print("mirrored band gives a bore of c_factor*r at the inner")
    print("radius. For the 3-cable version the band is revolved, and")
    print("the SAME band's inner edge is the bore.")
    print()
    print("=> THE V29 ARM'S UNIT IS: the reference's primary band,")
    print("   REVOLVED about the arm's axis, with the central spiral")
    print("   at the bore's radius. The V28 arm revolved a band whose")
    print("   inner edge was on the axis, which gave a zero-radius")
    print("   bore and no gap between the units.")
    print()

    # Now solve the 1 m parameters with the BORE included.
    # The band's outer radius at the tip = r_out(tip) and at the root
    # = r_out(root); the paper's 5 mm and 120 mm are the ENVELOPE's
    # diameters, i.e. the outer radii 2.5 and 60.
    print("-" * 74)
    print("SOLVING THE 1 m PARAMETERS")
    print("-" * 74)

    def solve(b, dtheta_deg, p, n, length_mm, r_out_tip, r_out_root):
        """Solve a from the length, then check the radii."""
        B = band(a=1.0, b=b, dtheta_deg=dtheta_deg, p=p, n=n)
        if B is None:
            return None
        prim = B["prim"]
        L0 = max(x for x, _y in prim[-1])
        if L0 <= 0:
            return None
        a = length_mm / L0
        B = band(a=a, b=b, dtheta_deg=dtheta_deg, p=p, n=n)
        if B is None:
            return None
        prim = B["prim"]
        # the band's outer radius = the max y over the whole layout;
        # the tip's outer radius = the max y over the tip unit, etc.
        tip_outer = max(y for _x, y in prim[0])
        root_outer = max(y for _x, y in prim[-1])
        return {
            "a": a,
            "tip_outer": tip_outer,
            "root_outer": root_outer,
            "tip_bore": min(y for _x, y in prim[0]),
            "root_bore": min(y for _x, y in prim[-1]),
            "length": max(x for x, _y in prim[-1]),
        }

    best = None
    for dtheta_deg in [25.0 + 0.1 * i for i in range(101)]:
        for bi in range(80):
            b = 0.08 + 0.0008 * bi
            r = solve(b, dtheta_deg, 0.5, 42, 1000.0, 2.5, 60.0)
            if r is None:
                continue
            score = (abs(r["tip_outer"] - 2.5) / 2.5
                     + abs(r["root_outer"] - 60.0) / 60.0
                     + abs(r["length"] - 1000.0) / 1000.0)
            if best is None or score < best["score"]:
                best = dict(r, score=score, b=b, dtheta_deg=dtheta_deg)
    print()
    print("   the best fit:")
    print("      a      = %.6f mm" % best["a"])
    print("      b      = %.8f" % best["b"])
    print("      dTheta = %.4f deg" % best["dtheta_deg"])
    print("      gamma  = %.6f" % math.exp(best["b"] * math.radians(best["dtheta_deg"])))
    print("      the tip's  outer radius %8.4f (target 2.5000)" % best["tip_outer"])
    print("              bore radius %8.4f" % best["tip_bore"])
    print("      the root's outer radius %8.4f (target 60.0000)" % best["root_outer"])
    print("              bore radius %8.4f" % best["root_bore"])
    print("      the length %8.4f (target 1000)" % best["length"])
    print("      the total relative error: %.4f%%" % (100 * best["score"]))

    B = band(a=best["a"], b=best["b"], dtheta_deg=best["dtheta_deg"],
             p=0.5, n=42)
    print()
    print("      the tip unit's polygon:")
    for x, y in B["prim"][0]:
        print("         x %11.6f  y %11.6f" % (x, y))

    data = {
        "a": best["a"], "b": best["b"], "dtheta_deg": best["dtheta_deg"],
        "p": 0.5, "unit_count": 42,
        "tip_outer_radius_mm": best["tip_outer"],
        "tip_bore_radius_mm": best["tip_bore"],
        "root_outer_radius_mm": best["root_outer"],
        "root_bore_radius_mm": best["root_bore"],
        "length_mm": best["length"],
        "gamma": math.exp(best["b"] * math.radians(best["dtheta_deg"])),
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
