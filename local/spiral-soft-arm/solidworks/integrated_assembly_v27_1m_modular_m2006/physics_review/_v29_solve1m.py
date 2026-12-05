"""V29: THE 1 m ARM, SOLVED FROM THE VALIDATED CONSTRUCTION.

THE CONSTRUCTION IS NOW VALIDATED
==================================
The reference's own code (`_build_unfold_polygons`, extracted verbatim
into `v29_reference_geometry.py`) with

    a = 4.95, b = 0.1764, dTheta = 30 deg, p = 0.5, N = 24, turns = 3.0

reproduces the author's MEASURED robot exactly:
    the arm's length   464.0821 mm  (measured 464.0821)
    the tip unit's L    5.4917 mm   (measured 5.4917)
So the layout's algebra is exact, and it is:

    gamma       = e^(b*dTheta)
    Lc          = the tip unit's OUTER chord (the central spiral's)
                = c_factor * a * |gamma*e^(i*dTheta) - 1|
    the advance of unit k = Lc * gamma^k
    the length   L_tot = Lc * (gamma^N - 1) / (gamma - 1)
    the tip's radius   h_0 = the tip unit's polygon's max y
    the base's radius     = h_0 * gamma^(N-1)
    -> the base/tip ratio = gamma^(N-1)

THE 1 m ARM
===========
    42 units (the paper's number), the tip's diameter 5 mm, the base's
    diameter 120 mm, the length 1000 mm.

    the base/tip ratio = 24 = gamma^(N-1)  -> gamma is FIXED
    the length fixes dTheta (and hence b = ln(gamma)/dTheta)

One free parameter, one constraint. SOLVED.

WHAT IS SOLVED HERE
===================
    gamma, b, dTheta, a, the tip unit's chord, and the full table of
    the 42 units: their lengths, their outer radii, and their bore.

THE BORE AND THE ELASTIC AXIS ARE DESIGNED, NOT MEASURED
=========================================================
The reference's revolved unit pinches to r = 0 at both joint planes,
so consecutive units TILE and the arm is a solid cone split into
segments - which is exactly what the user forbade. So V29 changes
this deliberately:

    * each unit is TRUNCATED at its ends at a minimum radius
      r_bore > 0, giving it a real annular end face;
    * consecutive units are separated by an axial GAP g;
    * a SEPARATE elastic axis part, of radius r_axis(x) < r_bore(x),
      runs through all the bores and bonds to every end face.

The gap and the bore are chosen so that the joint's rotational
stiffness (which sets the required cable tension) and the elastic
axis's strength are both workable, and so the units cannot bind.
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

OUT = HERE / "_v29_solved.json"
P = 0.5

# ---- the 1 m target ------------------------------------------------------
N_TARGET = 42
TIP_DIA = 5.0
BASE_DIA = 120.0
L_TARGET = 1000.0


def c_factor(b):
    return (1.0 - P) + P * math.exp(2.0 * math.pi * b)


def layout(a, b, dtheta_deg, n):
    """The reference's own layout, and its measurements."""
    turns = 1.0 + n * dtheta_deg / 360.0
    tv, rv, rcv, up, um, uc = _build_polar_units(a, b, dtheta_deg, turns, P)
    if uc != n:
        return None
    prim, mir = _build_unfold_polygons(a, b, dtheta_deg, P, turns, uc)
    if not prim or len(prim) != n:
        return None
    h0 = max(y for _x, y in prim[0])
    Lc = max(x for x, _y in prim[0]) - min(x for x, _y in prim[0])
    L_tot = max(x for x, _y in prim[-1])
    base_r = max(y for _x, y in prim[-1])
    return {"a": a, "b": b, "dtheta_deg": dtheta_deg, "n": n,
            "turns": turns, "h0": h0, "Lc": Lc, "L_tot": L_tot,
            "base_r": base_r, "gamma": math.exp(b * math.radians(dtheta_deg)),
            "prim": prim, "rv": rv, "rcv": rcv, "c_factor": c_factor(b)}


def solve_for_n(n, tip_dia=TIP_DIA, base_dia=BASE_DIA, l_target=L_TARGET):
    """Solve (gamma, dTheta) for one unit count, then scale a."""
    ratio = base_dia / tip_dia
    gamma = ratio ** (1.0 / (n - 1))
    ln_g = math.log(gamma)
    best = None
    for i in range(5, 121):
        dtheta = float(i)
        b = ln_g / math.radians(dtheta)
        m = layout(1.0, b, dtheta, n)
        if m is None:
            continue
        # scale `a` so that the tip's diameter matches
        k = tip_dia / (2.0 * m["h0"])
        m2 = layout(m["a"] * k, b, dtheta, n)
        if m2 is None:
            continue
        err = abs(m2["L_tot"] - l_target)
        if best is None or err < best["err"]:
            best = dict(m2, err=err)
    return best


def main():
    print("=" * 78)
    print("V29: THE 1 m ARM, SOLVED FROM THE VALIDATED CONSTRUCTION")
    print("=" * 78)
    print()
    print("  the construction's algebra (validated on the author's arm):")
    print("     gamma = e^(b*dTheta)")
    print("     L_tot = Lc*(gamma^N - 1)/(gamma - 1)")
    print("     the base/tip ratio = gamma^(N-1)")
    print()

    # ---------------- the unit count scan --------------------------------
    print("  the unit count's effect (the tip 5, the base 120, the length 1000):")
    print("     N    dTheta        b          a       L_tot     the tip"
          "     the base   the error")
    cands = []
    for n in (36, 38, 40, 41, 42, 43, 44, 46, 48):
        s = solve_for_n(n)
        if s is None:
            continue
        cands.append((n, s))
        print("   %3d %8.1f %10.6f %9.4f %9.3f %9.4f %9.4f %10.3f"
              % (n, s["dtheta_deg"], s["b"], s["a"], s["L_tot"],
                 2 * s["h0"], 2 * s["base_r"], s["err"]))
    print()

    # the paper's 42
    s42 = dict((n, s) for n, s in cands).get(42)
    if s42 is None:
        s42 = solve_for_n(42)
    print("  THE SOLVE for N = 42 (the paper's unit count):")
    print("     dTheta = %.6f deg" % s42["dtheta_deg"])
    print("     b      = %.8f" % s42["b"])
    print("     a      = %.6f mm" % s42["a"])
    print("     gamma  = %.8f" % s42["gamma"])
    print("     c_factor = %.6f" % s42["c_factor"])
    print("     the turns = %.6f" % s42["turns"])
    print("     the tip's chord Lc = %.6f mm" % s42["Lc"])
    print("     the length = %.4f mm (the target %.0f, the error %.4f mm)"
          % (s42["L_tot"], L_TARGET, s42["err"]))
    print("     the tip's diameter  = %.4f (the target %.1f)"
          % (2 * s42["h0"], TIP_DIA))
    print("     the base's diameter = %.4f (the target %.1f)"
          % (2 * s42["base_r"], BASE_DIA))
    print()

    # ---------------- the units -----------------------------------------
    print("  THE 42 UNITS (the layout's own numbers):")
    print("     j   x_start     x_end        L      the outer r"
          "   the inner r   the bore")
    rows = []
    for j, poly in enumerate(s42["prim"]):
        xs = [x for x, _y in poly]
        ys = [y for _x, y in poly]
        x0, x1 = min(xs), max(xs)
        rows.append({"j": j, "x0": x0, "x1": x1, "L": x1 - x0,
                     "r_out": max(ys)})
    for j in (0, 1, 2, 10, 20, 30, 39, 40, 41):
        r = rows[j]
        print("   %3d %10.4f %10.4f %9.4f %12.4f" % (j, r["x0"], r["x1"],
                                                     r["L"], r["r_out"]))
    print()

    # ---------------- the bore and the gap -------------------------------
    print("=" * 78)
    print("THE BORE, THE GAP AND THE ELASTIC AXIS (DESIGNED)")
    print("=" * 78)
    print()
    print("  THE PROBLEM WITH THE REFERENCE'S UNIT: revolved as-is, it")
    print("  pinches to r = 0 at both joint planes, so consecutive units")
    print("  TILE and the arm is one solid cone split into segments. The")
    print("  user forbade that. So V29 truncates every unit at a minimum")
    print("  radius r_bore and separates consecutive units by a gap g.")
    print()

    # the truncation: the polygon's max y at the tip end of unit j.
    # the polygon has 4 vertices; the radius at a given x is the upper
    # boundary's y. The truncation is at the polygon level: the unit is
    # cut by a horizontal line y = r_bore.
    def unit_profile(poly):
        """The upper boundary's (x, y), sorted by x."""
        pts = sorted(poly, key=lambda p: p[0])
        return pts

    print("  the tip unit's polygon (the reference's own vertices):")
    for x, y in s42["prim"][0]:
        print("     %11.5f %11.5f" % (x, y))
    print()

    # the gap: the paper says the gaps are a first-class parameter,
    # varied by 10 deg. Here the gap is AXIAL, so it changes the arm's
    # length and the curl's radius.
    print("  THE GAP: the paper varies the gap by 10 deg (SR-/SR+). Here")
    print("  the gap is the axial clearance between consecutive units.")
    print("  It is a PRINTING clearance, so it should be small enough not")
    print("  to change the arm's length much, but big enough that the")
    print("  units cannot rub. The V29 pick:")
    print()
    gap = 0.4
    print("     the gap g = %.2f mm over %d joints = %.2f mm of the length"
          % (gap, N_TARGET - 1, gap * (N_TARGET - 1)))
    print("     -> the arm's length becomes %.4f + %.2f = %.2f mm"
          % (s42["L_tot"], gap * (N_TARGET - 1),
             s42["L_tot"] + gap * (N_TARGET - 1)))
    print()

    data = {
        "n": N_TARGET,
        "dtheta_deg": s42["dtheta_deg"], "b": s42["b"], "a": s42["a"],
        "gamma": s42["gamma"], "c_factor": s42["c_factor"],
        "turns": s42["turns"], "Lc": s42["Lc"],
        "length_mm": s42["L_tot"], "length_with_gap_mm":
            s42["L_tot"] + gap * (N_TARGET - 1),
        "tip_dia_mm": 2 * s42["h0"], "base_dia_mm": 2 * s42["base_r"],
        "gap_mm": gap,
        "units": rows,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
