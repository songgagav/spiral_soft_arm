"""SOLVE the reference's parameters from the author's 3MF - DONE RIGHT.

THE FLAW IN THE FIRST ATTEMPT
------------------------------
It searched over (a, b, dTheta, p) with a grid and drove `a` to 0,
because the residual's normalising square roots made the gradient
dominated by the length term, and a = 0 collapses everything to zero
without a large penalty. A search that can reach a degenerate point
needs the parameters to be pinned ANALYTICALLY, not searched.

THE PARAMETER STRUCTURE
-----------------------
The reference's construction has FOUR parameters (a, b, dTheta, p),
and the MEASURED robot pins all four:

    a      the central spiral's radius at theta = 0. It sets the
           absolute SIZE.
    b      the spiral's growth rate. It sets the ratio between the
           base and the tip.
    dTheta the angular step per unit. It sets the number of units.
    p      the band's inner parameter, c_factor = (1-p) + p*exp(2*pi*b).
           p = 0.5 gives the true central spiral.

AND THE MEASUREMENTS ARE ENOUGH, because the construction is
over-determined: the measured robot gives 5 independent numbers and
there are 4 unknowns, so the system is CONSISTENT and over-determined,
and the residual is a genuine quality-of-fit measure.

THE ANALYTIC REDUCTION
----------------------
Take p = 0.5 (the true central spiral - the paper's construction).
Then:
    * the unit's outer radius at theta is r(theta) = a*exp(b*theta);
    * the unit's inner (bore) radius is c*r(theta) with
      c = (1 + exp(2*pi*b))/2;
    * the layout's axial extent after n units is
      L(n) = a*(exp(b*(n+1)*dTheta) - 1)/(exp(b*dTheta) - 1) * (something)
      - better measured directly from the reference's own output.

So: for each candidate (b, dTheta), solve `a` from the LENGTH
constraint (the length is linear in a), then evaluate the tip and
base diameters and their residuals. That removes a from the search
entirely and removes the degenerate direction.

THE MEASURED TARGET (the author's 45 cm, 24-unit robot)
---------------------------------------------------------
    the length:        464.0821 mm  (the drums' lengths, and the axis)
    the base diameter:  50.2200 mm  (2 * 25.1100)
    the tip diameter:    9.6954 mm  (2 * 4.8477)
    the unit count:    24
    the drum length ratio: 0.911774

The base/tip diameter ratio is the sharpest constraint on b:
    exp(b * (n+1) * dTheta) ~ base_r / tip_r
with the hexagon-cut correction.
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

OUT = HERE / "_reference_params_solved.json"

MEAS = {
    "unit_count": 24,
    "length_mm": 464.0821,
    "base_diameter_mm": 2 * 25.1100,
    "tip_diameter_mm": 2 * 4.8477,
    "drum_length_ratio": 0.911774,
}


def layout(a, b, dtheta_deg, p, n):
    """The reference's own output for the given parameters."""
    turns = 1.0 + n * dtheta_deg / 360.0
    tv, rv, rcv, up, um, uc = _build_polar_units(a, b, dtheta_deg, turns, p)
    if uc != n:
        return None
    prim, _mir = _build_unfold_polygons(a, b, dtheta_deg, p, turns, uc)
    if not prim:
        return None
    return {
        "tip": 2.0 * max(y for _x, y in prim[0]),
        "base": 2.0 * max(y for _x, y in prim[-1]),
        "length": max(x for x, _y in prim[-1]),
        "prim": prim,
    }


def residuals(a, b, dtheta_deg, p, meas):
    L = layout(a, b, dtheta_deg, p, meas["unit_count"])
    if L is None:
        return None
    return (
        (L["tip"] - meas["tip_diameter_mm"]) / meas["tip_diameter_mm"],
        (L["base"] - meas["base_diameter_mm"]) / meas["base_diameter_mm"],
        (L["length"] - meas["length_mm"]) / meas["length_mm"],
    )


def solve_for_a(b, dtheta_deg, p, meas):
    """Solve `a` from the length constraint (the length is linear in a),
    then return the full residual and the layout."""
    # a is linear in the length, so one probe gives the scale
    probe = layout(1.0, b, dtheta_deg, p, meas["unit_count"])
    if probe is None or probe["length"] <= 0:
        return None
    a = meas["length_mm"] / probe["length"]
    res = residuals(a, b, dtheta_deg, p, meas)
    if res is None:
        return None
    return {"a": a, "res": res, "score": sum(abs(r) for r in res),
            "layout": layout(a, b, dtheta_deg, p, meas["unit_count"])}


def search(meas, dtheta_lo, dtheta_hi, b_lo, b_hi, p=0.5, refine=True):
    best = None
    nd = int((dtheta_hi - dtheta_lo) / 0.05) + 1
    nb = int((b_hi - b_lo) / 0.001) + 1
    for i in range(nd):
        dtheta_deg = dtheta_lo + (dtheta_hi - dtheta_lo) * i / max(1, nd - 1)
        for j in range(nb):
            b = b_lo + (b_hi - b_lo) * j / max(1, nb - 1)
            r = solve_for_a(b, dtheta_deg, p, meas)
            if r is None:
                continue
            if best is None or r["score"] < best["score"]:
                best = r
                best["b"] = b
                best["dtheta_deg"] = dtheta_deg
                best["p"] = p
    if not refine or best is None:
        return best
    # a local refine on (b, dTheta)
    p_ = best["p"]
    for _ in range(120):
        improved = False
        for db in (-0.0008, -0.0002, 0.0002, 0.0008):
            for dd in (-0.08, -0.02, 0.02, 0.08):
                r = solve_for_a(best["b"] + db, best["dtheta_deg"] + dd,
                                best["p"], meas)
                if r is not None and r["score"] < best["score"]:
                    nb_ = best["b"] + db
                    nd_ = best["dtheta_deg"] + dd
                    best = r
                    best["b"] = nb_
                    best["dtheta_deg"] = nd_
                    best["p"] = p_
                    improved = True
        if not improved:
            break
    return best


def report(best, meas, title):
    print()
    print("=" * 74)
    print(title)
    print("=" * 74)
    if best is None:
        print("  no solution")
        return None
    L = best["layout"]
    print("   a      = %.6f mm" % best["a"])
    print("   b      = %.8f" % best["b"])
    print("   dTheta = %.4f deg" % best["dtheta_deg"])
    print("   p      = %.4f" % best["p"])
    print("   gamma  = exp(b*dTheta) = %.6f"
          % math.exp(best["b"] * math.radians(best["dtheta_deg"])))
    print()
    print("   %-14s %12s %12s %10s" % ("", "computed", "measured", "rel.err"))
    for key, m in (("tip", meas["tip_diameter_mm"]),
                   ("base", meas["base_diameter_mm"]),
                   ("length", meas["length_mm"])):
        got = L[key]
        print("   %-14s %12.4f %12.4f %9.4f%%"
              % (key, got, m, 100 * (got - m) / m))
    print("   the total relative error: %.4f%%" % (100 * best["score"]))
    return best


def main():
    print("the measured target (the author's 45 cm, 24-unit robot):")
    for k, v in MEAS.items():
        print("   %-22s %s" % (k, v))

    best45 = search(MEAS, 20.0, 35.0, 0.05, 0.30, p=0.5)
    report(best45, MEAS, "THE 45 cm ROBOT, SOLVED FROM THE 3MF")

    if best45:
        print()
        print("   the drum length ratio, computed vs measured:")
        L = best45["layout"]
        prim = L["prim"]
        # the reference's own units' lengths, in the layout
        lens = []
        for poly in prim:
            xs = [x for x, _y in poly]
            lens.append(max(xs) - min(xs))
        ratios = [lens[i + 1] / lens[i] for i in range(len(lens) - 1)]
        print("      computed: min %.6f max %.6f"
              % (min(ratios), max(ratios)))
        print("      measured: %.6f" % MEAS["drum_length_ratio"])

        print()
        print("   the tip unit's 2D polygon (the reference's own output):")
        for x, y in prim[0]:
            print("      x %10.5f  r %10.5f" % (x, y))
        print("      -> the inner edge's radius: %.5f"
              % min(y for _x, y in prim[0]))

    # ---------------- the 1 m arm --------------------------------------
    M1 = {"unit_count": 42, "length_mm": 1000.0,
          "tip_diameter_mm": 5.0, "base_diameter_mm": 120.0}
    print()
    print("=" * 74)
    print("THE 1 m ARM (42 units, 5 mm tip, 120 mm base)")
    print("=" * 74)
    best1 = search(M1, 20.0, 35.0, 0.05, 0.30, p=0.5)
    report(best1, M1, "THE 1 m ARM, SOLVED")

    if best1:
        print()
        print("   the tip unit's 2D polygon:")
        for x, y in best1["layout"]["prim"][0]:
            print("      x %10.5f  r %10.5f" % (x, y))

    data = {
        "measured_45cm": MEAS,
        "solved_45cm": None if not best45 else {
            "a": best45["a"], "b": best45["b"],
            "dtheta_deg": best45["dtheta_deg"], "p": best45["p"],
            "score": best45["score"]},
        "solved_1m": None if not best1 else {
            "a": best1["a"], "b": best1["b"],
            "dtheta_deg": best1["dtheta_deg"], "p": best1["p"],
            "score": best1["score"]},
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
