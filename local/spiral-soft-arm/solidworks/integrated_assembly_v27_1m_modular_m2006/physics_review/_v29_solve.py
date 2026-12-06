"""THE FINAL SOLVE: the 1 m arm's parameters from the reference's own
construction, validated against the author's robot.

THE STRUCTURE, NOW FULLY UNDERSTOOD
====================================
The reference's layout is a STRAIGHTENED log spiral. Each unit is the
band between the ORIGINAL spiral r = a*e^(b*theta) and the CENTRAL
spiral r_c = c_factor*r, and the layout scales unit k by gamma^k with
gamma = e^(b*dTheta).

Two consequences, both CONFIRMED against the author's printed parts:

1. THE ENVELOPE IS AN EXACT CONE. Because every unit is a scaled copy
   and the units are laid end to end, all the units' outer edges lie on
   one straight line in the layout, so the arm's outer surface is a
   cone. Measured on the author's 45 cm robot: the envelope is
       r(x) = 4.8477 + 0.043661 * x       (residual 1e-4 mm)
   and the same slope 0.043661 is the elastic axis's cone slope.

2. THE UNIT LENGTHS ARE AN EXACT GEOMETRIC PROGRESSION. Measured:
       L_j = L_0 * gamma_L^(-j),  gamma_L = 1.0967629,  residual < 1e-4
   with gamma_L = gamma = e^(b*dTheta).

THE THREE SCALE-FREE CONSTRAINTS
=================================
Writing h_0 for the tip unit's band height (= the tip's envelope
radius) and L_0 for the tip unit's length, the layout gives

    the envelope's slope   m      = h_0 * (gamma - 1) / L_0
    the total length       L_tot  = L_0 * (gamma^n - 1) / (gamma - 1)
    the tip's envelope     h_0    = the tip's outer radius

and h_0 scales everything, so the SCALE-FREE form is

    m / h_0        = (gamma - 1) / (L_0 / a)
    L_tot / h_0    = (L_0 / a) * (gamma^n - 1) / (gamma - 1)

Two unknowns (b, dTheta) and two constraints. SOLVABLE, and the
solution is checkable against the author's robot, where all the
numbers are MEASURED from the 3MF rather than fitted.

THE VALIDATION
==============
The author's 45 cm, 24-unit robot:
    the tip's envelope  = 4.8477 mm
    the envelope's slope = 0.043661
    the length          = 464.0821 mm
    -> m/h_0 = 0.0090068, L_tot/h_0 = 95.7348
Solving for (b, dTheta) and checking that the predicted gamma matches
the MEASURED gamma_L = 1.0967629 is an independent test with no
freedom in it.

THE 1 m ARM
===========
    the tip's envelope  = 2.5 mm (the paper's 5 mm tip diameter)
    the envelope's slope = (60 - 2.5)/1000 = 0.0575
    the length          = 1000 mm
    the units           = 42 (the paper's number)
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


def c_factor(b):
    return (1.0 - P) + P * math.exp(2.0 * math.pi * b)


def shape(b, dtheta_deg, n):
    """The scale-free shape of the layout: the quantities divided by a.

    Returns (m_over_a, L0_over_a, L_tot_over_a, gamma) or None.
    """
    turns = 1.0 + n * dtheta_deg / 360.0
    tv, rv, rcv, up, um, uc = _build_polar_units(1.0, b, dtheta_deg, turns, P)
    if uc != n:
        return None
    prim, _mir = _build_unfold_polygons(1.0, b, dtheta_deg, P, turns, uc)
    if not prim:
        return None
    h0 = max(y for _x, y in prim[0])          # the tip unit's band height
    L0 = max(x for x, _y in prim[0])           # the tip unit's length
    L_tot = max(x for x, _y in prim[-1])
    if L0 <= 0 or h0 <= 0:
        return None
    gamma = math.exp(b * math.radians(dtheta_deg))
    # the envelope's slope: m = h_0*(gamma-1)/L_0
    m = h0 * (gamma - 1.0) / L0
    return {"m": m, "h0": h0, "L0": L0, "L_tot": L_tot, "gamma": gamma,
            "m_over_h0": m / h0, "Ltot_over_h0": L_tot / h0,
            "m_over_L0": m / L0}


def solve_two(m_over_h0, Ltot_over_h0, n):
    """Solve (b, dTheta) for the two scale-free constraints."""
    best = None
    # a coarse scan over dTheta, with b found by a 1-D solve on the
    # FIRST constraint (m/h0), then refined on the second
    for i in range(1, 1200):
        dtheta_deg = 5.0 + 0.05 * i
        # for each dTheta, find b such that m/h0 matches
        lo, hi = 0.005, 0.6
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            s = shape(mid, dtheta_deg, n)
            if s is None:
                hi = mid
                continue
            if s["m_over_h0"] > m_over_h0:
                lo = mid
            else:
                hi = mid
        b = 0.5 * (lo + hi)
        s = shape(b, dtheta_deg, n)
        if s is None:
            continue
        err = abs(math.log(s["Ltot_over_h0"]) - math.log(Ltot_over_h0))
        if best is None or err < best["err"]:
            best = dict(s, b=b, dtheta_deg=dtheta_deg, err=err)
    # refine
    for _ in range(200):
        improved = False
        for db in (-0.002, -0.0005, 0.0005, 0.002):
            for dd in (-0.04, -0.01, 0.01, 0.04):
                b = best["b"] + db
                d = best["dtheta_deg"] + dd
                # re-solve b for the first constraint
                lo, hi = max(0.002, b - 0.05), b + 0.05
                for _ in range(50):
                    mid = 0.5 * (lo + hi)
                    s = shape(mid, d, n)
                    if s is None:
                        hi = mid
                        continue
                    if s["m_over_h0"] > m_over_h0:
                        lo = mid
                    else:
                        hi = mid
                b2 = 0.5 * (lo + hi)
                s = shape(b2, d, n)
                if s is None:
                    continue
                err = abs(math.log(s["Ltot_over_h0"]) - math.log(Ltot_over_h0))
                if err < best["err"]:
                    best = dict(s, b=b2, dtheta_deg=d, err=err)
                    improved = True
        if not improved:
            break
    return best


def report(s, h0_target, m_target, L_target, n, title, gamma_measured=None):
    print()
    print("=" * 76)
    print(title)
    print("=" * 76)
    if s is None:
        print("  no solution")
        return None
    a = h0_target / s["h0"]
    L0 = s["L0"] * a
    L_tot = s["L_tot"] * a
    m = s["m"] * a
    print("   dTheta = %.6f deg" % s["dtheta_deg"])
    print("   b      = %.8f" % s["b"])
    print("   a      = %.6f mm" % a)
    print("   gamma  = %.8f   (e^(b*dTheta))" % s["gamma"])
    print("   the tip unit's length = %.4f mm" % L0)
    print("   the tip's envelope    = %.4f mm (the target %.4f)"
          % (s["h0"] * a, h0_target))
    print("   the envelope's slope  = %.6f (the target %.6f)"
          % (m, m_target))
    print("   the length            = %.4f mm (the target %.4f)"
          % (L_tot, L_target))
    print("   the constraint residual: %.3e (in ln)" % s["err"])
    if gamma_measured is not None:
        print("   the PREDICTED gamma    = %.8f" % s["gamma"])
        print("   the MEASURED gamma    = %.8f" % gamma_measured)
        print("   the difference: %.3e (%.6f %%)"
              % (s["gamma"] - gamma_measured,
                 100 * (s["gamma"] / gamma_measured - 1)))
    return {"dtheta_deg": s["dtheta_deg"], "b": s["b"], "a": a,
            "gamma": s["gamma"], "h0": s["h0"] * a, "L0": L0,
            "L_tot": L_tot, "m": m, "err": s["err"]}


def main():
    # ---------------- the validation ------------------------------------
    print("VALIDATION: the author's 45 cm, 24-unit robot, all MEASURED")
    print("  the tip's envelope   = 4.8477 mm")
    print("  the envelope's slope = 0.043661")
    print("  the length           = 464.0821 mm")
    print("  the measured gamma   = 1.0967629")
    print("  the units            = 24")
    A = report(
        solve_two(0.043661 / 4.8477, 464.0821 / 4.8477, 24),
        4.8477, 0.043661, 464.0821, 24,
        "THE SOLVE FOR THE AUTHOR'S ROBOT",
        gamma_measured=1.0967629)

    # ---------------- the 1 m arm ---------------------------------------
    print()
    print("=" * 76)
    print("THE 1 m ARM")
    print("=" * 76)
    print("  the tip's envelope   = 2.5 mm  (the paper's 5 mm tip diameter)")
    print("  the envelope's slope = (60 - 2.5)/1000 = 0.0575")
    print("  the length           = 1000 mm")
    print("  the units            = 42 (the paper's number)")
    B = report(
        solve_two(0.0575 / 2.5, 1000.0 / 2.5, 42),
        2.5, 0.0575, 1000.0, 42,
        "THE SOLVE FOR THE 1 m ARM")

    if B:
        print()
        print("  the units, from the reference's own layout:")
        turns = 1.0 + 42 * B["dtheta_deg"] / 360.0
        tv, rv, rcv, up, um, uc = _build_polar_units(
            B["a"], B["b"], B["dtheta_deg"], turns, P)
        prim, _mir = _build_unfold_polygons(
            B["a"], B["b"], B["dtheta_deg"], P, turns, uc)
        print("    j    x_start     x_end       L    the envelope")
        for j in (0, 1, 5, 20, 40, 41):
            poly = prim[j]
            xs = [x for x, _y in poly]
            h = max(y for _x, y in poly)
            # the envelope's radius at the unit's start
            x0 = min(xs)
            print("   %3d %10.4f %10.4f %8.4f  %9.4f"
                  % (j, min(xs), max(xs), max(xs) - min(xs), h))
        print()
        print("    the envelope's radius as a cone: r(x) = %.4f + %.6f*x"
              % (B["h0"], B["m"]))
        # the taper
        taper = 2.0 * math.atan(B["m"])
        print("    -> the cone's taper angle = %.4f deg" % math.degrees(taper))
        print()
        print("    THE BORE: the unit's inner radius is the ORIGINAL")
        print("    spiral's radius, and the elastic axis passes through it.")
        cf = c_factor(B["b"])
        dth = math.radians(B["dtheta_deg"])
        print("      c_factor = %.6f" % cf)
        print("      the original spiral's radius: %.4f (tip) .. %.4f (root)"
              % (B["a"], B["a"] * math.exp(B["b"] * 42 * dth)))
        print("      the central spiral's radius: %.4f (tip) .. %.4f (root)"
              % (cf * B["a"], cf * B["a"] * math.exp(B["b"] * 42 * dth)))
        print("      the envelope (from the layout): %.4f (tip) .. %.4f (root)"
              % (B["h0"], B["h0"] + B["m"] * 1000.0))
        print("      -> the central spiral's radius does NOT equal the")
        print("         envelope. The envelope is the ORIGINAL spiral")
        print("         plus the band's height, and the band's height is")
        print("         what the reference's band height h gives.")

    data = {"author": A, "solved_1m": B}
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
