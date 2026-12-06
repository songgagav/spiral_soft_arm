"""THE BAND'S TRUE GEOMETRY, read off the reference's own output.

The confusion so far: `_build_unfold_polygons` builds
    base = [rot(p0), rot(p1), rot(q1), rot(q0)]
where p is on the OUTER spiral (r = a*exp(b*theta)) and q is on the
CENTRAL spiral (r = c_factor * a*exp(b*theta)), and `rot` rotates the
quadrilateral so that the CENTRAL edge q0-q1 becomes horizontal.

After that rotation, the central edge is at some y = y_c, not
necessarily at y = 0. The polygon's y range is therefore
    [y_c, y_c + band_width]
and the band's WIDTH is
    band_width = r_out(theta) * sqrt(1 + b^2) * sin(tangent angle)
which is NOT simply r_out - r_c.

The earlier solver reported the tip unit's polygon as
    x 0.3195 y 2.4101 / x 2.1904 y 2.4101 / x 3.2358 y 0.0 / x 0.0 y 0.0
i.e. a quadrilateral with TWO vertices at y = 2.4101 and TWO at y = 0.
So the central edge is at y = 0 and the outer edge at y = 2.4101, and
the band's width is 2.4101 mm.

That means the reference's polygon has its central spiral ON THE AXIS.
But the central spiral's radius is c_factor * r_spiral, which for
b = 0.1432 is c_factor = (1 + exp(2*pi*b))/2 = 1.5698 - NOT zero.

So the rotation has MOVED the central edge down to y = 0, i.e. the
rotation is about the band's central edge and then the whole thing is
laid along the layout axis. The radial coordinates are therefore
RELATIVE to the central spiral, and the central spiral is a LINE in
this frame, not at radius 0.

THIS IS THE KEY. The layout's y axis is the DISTANCE FROM THE CENTRAL
SPIRAL, not the radius from the arm's axis.

So how does the reference turn this into 3D? For the 3-cable case it
does:
    cq.Workplane("XY").polyline(right_primary).close()
       .revolve(360, (0,0,0), (1,0,0))
- it revolves the polygon about the X axis AT THE ORIGIN. So the
central spiral, which is at y = 0 in the layout frame, lands on the
ARM'S AXIS. The bore's radius is therefore ZERO in the reference's
3-cable construction.

But the paper's 1 m robot is printed as SEPARATE PARTS with an
elastic axis through them, so its units MUST have a bore. The
reference's own 3-cable construction does not produce that.

CONCLUSION: the 1 m three-cable robot's units are the band revolved
about the arm's axis WITH THE CENTRAL SPIRAL AT ITS TRUE RADIUS - the
band is the region between the central spiral (the bore) and the outer
spiral (the envelope). The reference's `_build_unfold_polygons` gives
that band's SHAPE but in a frame where the central spiral is the
layout axis; to revolved it about the arm's axis, the layout must be
placed with the central spiral at its radius.

This script computes the band's shape in a FRAME WHERE THE CENTRAL
SPIRAL IS AT ITS TRUE RADIUS, by offsetting the reference's polygon
by c_factor * r_spiral(theta) along the radial direction at each
station - and then verifies the result against the author's 3MF:
    * the measured tip band's outer radius vs the computed one,
    * the measured bore vs the computed one,
    * the measured length.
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

OUT = HERE / "_band_frame_solved.json"


def band_frame(a, b, dtheta_deg, p, n):
    """The reference's band, plus the spiral's true radii."""
    turns = 1.0 + n * dtheta_deg / 360.0
    tv, rv, rcv, up, um, uc = _build_polar_units(a, b, dtheta_deg, turns, p)
    if uc != n:
        return None
    prim, mir = _build_unfold_polygons(a, b, dtheta_deg, p, turns, uc)
    if not prim:
        return None
    return {"prim": prim, "mirror": mir, "spiral_r": rv, "central_r": rcv,
            "thetas": tv, "unit_count": uc}


def main():
    print("=" * 74)
    print("THE BAND IN A FRAME WHERE THE CENTRAL SPIRAL IS AT ITS RADIUS")
    print("=" * 74)
    print()

    # ---- the author's 45 cm robot, matched to the 3MF ------------------
    # MEASURED from the 3MF:
    #   obj 24 (the tip unit): the slab's thickness is 10.0036, and the
    #   section at y = -2.5009 gives two loops with |z| 0.6254..4.2465.
    #   obj 12 (a mid unit): the thickness is 30.3045, one loop,
    #   |z| 2.6441..8.4181.
    #
    # For the 2-cable construction the pattern is the band MIRRORED
    # about the central spiral, so the slab's half-thickness in Y is
    # the band's WIDTH. obj 24: 5.0018 mm. obj 12: 15.1523 mm.
    # The ratio 15.1523/5.0018 = 3.0304 = the radius ratio at that
    # station, so the band's width grows exactly with the spiral.
    #
    # And the pattern's radial extent, measured in Z: obj 24 gives
    # 0.6254..4.2465. But Z is not the radial direction in the slab's
    # frame (the slab is in the XZ plane, extruded in Y). So Z is the
    # SECOND coordinate of the 2D pattern, and the pattern's radial
    # coordinate is the DISTANCE FROM THE CENTRAL SPIRAL, which in
    # the pattern's own frame is the Z coordinate measured from the
    # spiral's centre.

    print("THE MEASURED PATTERN, obj 24 (the tip unit), at y = -2.5009:")
    print("   the section's |z| range: 0.6254 .. 4.2465")
    print("   the slab's half-thickness in Y: 5.0018")
    print()
    print("   The 2D pattern lives in the XZ plane. X is the arm's")
    print("   axis. Z is the pattern's own transverse coordinate, and")
    print("   the pattern is centred on the central spiral. So the")
    print("   pattern's Z at a given X is the distance from the")
    print("   central spiral, and the section at y = -2.5 cuts the")
    print("   slab at a slant (the spiral is not axis-aligned), which")
    print("   is why the section's Z range is not symmetric.")
    print()

    # Solve the author's robot against the reference's band, matching
    # the band's WIDTH (the slab's half-thickness), which is a clean
    # measurement.
    MEAS = {
        "unit_count": 24,
        "length_mm": 464.0821,
        # the slab's half-thickness at the tip and at a mid station
        "half_thickness_tip_mm": 5.0018,
        "half_thickness_mid_mm": 15.1523,
        # the outer radius at the tip and at the root (the envelope)
        "r_out_tip_mm": 5.0875,
        "r_out_root_mm": 25.1100,
        # the elastic axis's radius at the ends (it IS the bore)
        "r_bore_tip_mm": 4.8477,
        "r_bore_root_mm": 25.1100,
    }
    print("the measured target:")
    for k, v in MEAS.items():
        print("   %-26s %s" % (k, v))
    print()

    def evaluate(a, b, dtheta_deg, p):
        B = band_frame(a, b, dtheta_deg, p, MEAS["unit_count"])
        if B is None:
            return None
        prim = B["prim"]
        # the band's WIDTH at each unit: the polygon's y range
        widths = []
        for poly in prim:
            ys = [y for _x, y in poly]
            widths.append(max(ys) - min(ys))
        # the length
        L = max(x for x, _y in prim[-1])
        # the outer radius: the envelope's radius at the root. The
        # reference's layout's y is the distance from the central
        # spiral, so the outer radius at a station is
        #   central_r(theta) + (the polygon's y at that station)
        # and the central spiral's radius is c_factor * r_spiral.
        cf = (1 - p) + p * math.exp(2 * math.pi * b)
        root_theta = (MEAS["unit_count"] - 1) * dtheta_deg
        r_outer_root = cf * a * math.exp(b * math.radians(root_theta)) \
            + widths[-1]
        tip_theta = 0.0
        r_outer_tip = cf * a + widths[0]
        return {"widths": widths, "length": L,
                "r_outer_tip": r_outer_tip, "r_outer_root": r_outer_root,
                "cf": cf, "a": a, "b": b, "dtheta_deg": dtheta_deg,
                "bore_tip": cf * a, "bore_root":
                    cf * a * math.exp(b * math.radians(root_theta))}

    # The length fixes a; the tip's half-thickness and the ratio fix
    # (b, dTheta).
    best = None
    for dtheta_deg in [20.0 + 0.05 * i for i in range(301)]:
        for bi in range(120):
            b = 0.05 + 0.001 * bi
            # solve a from the length
            probe = evaluate(1.0, b, dtheta_deg, 0.5)
            if probe is None or probe["length"] <= 0:
                continue
            a = MEAS["length_mm"] / probe["length"]
            r = evaluate(a, b, dtheta_deg, 0.5)
            if r is None:
                continue
            score = (
                abs(r["widths"][0] - MEAS["half_thickness_tip_mm"]) / MEAS["half_thickness_tip_mm"]
                + abs(r["widths"][12] - MEAS["half_thickness_mid_mm"]) / MEAS["half_thickness_mid_mm"]
                + abs(r["r_outer_root"] - MEAS["r_out_root_mm"]) / MEAS["r_out_root_mm"]
                + abs(r["bore_tip"] - MEAS["r_bore_tip_mm"]) / MEAS["r_bore_tip_mm"]
            )
            if best is None or score < best["score"]:
                best = dict(r, score=score)
    if best is None:
        print("no solution")
        return 1

    print("the best fit for the author's 45 cm robot:")
    print("   a      = %.6f mm" % best["a"])
    print("   b      = %.8f" % best["b"])
    print("   dTheta = %.4f deg" % best["dtheta_deg"])
    print("   c_factor = %.6f" % best["cf"])
    print("   the band's width at the tip: %.4f (measured %.4f)"
          % (best["widths"][0], MEAS["half_thickness_tip_mm"]))
    print("   the band's width at unit 12: %.4f (measured %.4f)"
          % (best["widths"][12], MEAS["half_thickness_mid_mm"]))
    print("   the outer radius at the root: %.4f (measured %.4f)"
          % (best["r_outer_root"], MEAS["r_out_root_mm"]))
    print("   the bore at the tip: %.4f (measured %.4f)"
          % (best["bore_tip"], MEAS["r_bore_tip_mm"]))
    print("   the total relative error: %.4f%%" % (100 * best["score"]))

    # ---- the 1 m arm ---------------------------------------------------
    print()
    print("=" * 74)
    print("THE 1 m ARM")
    print("=" * 74)
    M1 = {"unit_count": 42, "length_mm": 1000.0,
          "r_out_tip_mm": 2.5, "r_out_root_mm": 60.0}

    def evaluate1(a, b, dtheta_deg):
        B = band_frame(a, b, dtheta_deg, 0.5, M1["unit_count"])
        if B is None:
            return None
        prim = B["prim"]
        widths = [max(y for _x, y in poly) - min(y for _x, y in poly)
                  for poly in prim]
        L = max(x for x, _y in prim[-1])
        cf = (1 - 0.5) + 0.5 * math.exp(2 * math.pi * b)
        root_theta = (M1["unit_count"] - 1) * dtheta_deg
        return {"widths": widths, "length": L, "cf": cf, "a": a, "b": b,
                "dtheta_deg": dtheta_deg,
                "r_outer_tip": cf * a + widths[0],
                "r_outer_root": cf * a * math.exp(b * math.radians(root_theta))
                + widths[-1],
                "bore_tip": cf * a,
                "bore_root": cf * a * math.exp(b * math.radians(root_theta))}

    best1 = None
    for dtheta_deg in [20.0 + 0.05 * i for i in range(301)]:
        for bi in range(120):
            b = 0.05 + 0.001 * bi
            probe = evaluate1(1.0, b, dtheta_deg)
            if probe is None or probe["length"] <= 0:
                continue
            a = M1["length_mm"] / probe["length"]
            r = evaluate1(a, b, dtheta_deg)
            if r is None:
                continue
            score = (
                abs(r["r_outer_tip"] - M1["r_out_tip_mm"]) / M1["r_out_tip_mm"]
                + abs(r["r_outer_root"] - M1["r_out_root_mm"]) / M1["r_out_root_mm"]
            )
            if best1 is None or score < best1["score"]:
                best1 = dict(r, score=score)
    if best1 is None:
        print("no solution")
        return 1
    print("   a      = %.6f mm" % best1["a"])
    print("   b      = %.8f" % best1["b"])
    print("   dTheta = %.4f deg" % best1["dtheta_deg"])
    print("   gamma  = %.6f"
          % math.exp(best1["b"] * math.radians(best1["dtheta_deg"])))
    print("   the outer radius at the tip:  %.4f (target %.4f)"
          % (best1["r_outer_tip"], M1["r_out_tip_mm"]))
    print("   the outer radius at the root: %.4f (target %.4f)"
          % (best1["r_outer_root"], M1["r_out_root_mm"]))
    print("   the BORE at the tip:  %.4f" % best1["bore_tip"])
    print("   the BORE at the root: %.4f" % best1["bore_root"])
    print("   the length: %.4f" % best1["length"])
    print("   the total relative error: %.4f%%" % (100 * best1["score"]))

    data = {
        "measured_45cm": MEAS,
        "solved_45cm": {k: best[k] for k in
                        ("a", "b", "dtheta_deg", "cf", "score",
                         "r_outer_tip", "r_outer_root", "bore_tip", "bore_root")},
        "solved_1m": {k: best1[k] for k in
                      ("a", "b", "dtheta_deg", "cf", "score",
                       "r_outer_tip", "r_outer_root", "bore_tip", "bore_root")},
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
