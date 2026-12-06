"""THE LAST REVERSE-ENGINEERING QUESTION, ANSWERED DECISIVELY.

Does the reference's own construction reproduce the author's MEASURED
45 cm robot?

If it does, the 1 m arm can be solved by scaling that construction.
If it does not, the arm must be designed from the MEASURED laws, which
is better anyway - they are exact.

THE MEASURED FACTS (the author's 3MF, all verified to < 1e-4 mm)
=============================================================
    the envelope's slope      m = 0.043661  (a straight cone, half-angle 2.5 deg)
    the tip's envelope radius  = 4.8477
    the tip unit's length      L_0 = 5.4917
    the length's ratio         gamma = 1.0967629
    the units                  N = 24
    the length                 464.0821

WHAT THE REFERENCE'S CONSTRUCTION IMPLIES
==========================================
The reference's layout is a STRAIGHTENED spiral: unit k is the tip
unit scaled by gamma^k, and the units are laid end to end along +X.
So the revolved envelope is a CONE whose slope is

    m = h_0 * (gamma - 1) / L_0

where h_0 is the tip unit's OUTER RADIUS (the polygon's maximum y, since
the reference's 3-cable branch revolves the polygon about the layout's
X axis) and L_0 is the tip unit's length in the layout.

The measured robot gives m = 0.043661, gamma = 1.0967629, L_0 = 5.4917,
so it requires

    h_0 = m * L_0 / (gamma - 1) = %.4f mm

against a MEASURED tip radius of 4.8477 mm.

This script computes the reference's ACTUAL polygons - not the algebra -
and reports the tip unit's outer radius and length, the revolved
envelope's slope, and the comparison with the measurements.

It also reports what the reference's `a` and `b` would have to be, and
whether the paper's own taper formula is consistent with the measured
cone.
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

OUT = HERE / "_v29_reference_vs_author.json"

# ---- the author's MEASURED robot -----------------------------------------
GAMMA = 1.0967629
M_MEAS = 0.04366094
R_TIP_MEAS = 4.84773684
L0_MEAS = 5.49167872
N_MEAS = 24
LEN_MEAS = 464.0821
P = 0.5


def layout(a, b, dtheta_deg, n):
    turns = 1.0 + n * dtheta_deg / 360.0
    tv, rv, rcv, up, um, uc = _build_polar_units(a, b, dtheta_deg, turns, P)
    if uc != n:
        return None
    prim, mir = _build_unfold_polygons(a, b, dtheta_deg, P, turns, uc)
    if not prim:
        return None
    return prim, rv, rcv


def analyse(a, b, dtheta_deg, n):
    """The layout's own measurements: the tip unit's outer radius, its
    length, the revolved envelope's slope, and the total length."""
    r = layout(a, b, dtheta_deg, n)
    if r is None:
        return None
    prim, rv, rcv = r
    h0 = max(y for _x, y in prim[0])
    L0 = max(x for x, _y in prim[0]) - min(x for x, _y in prim[0])
    L_tot = max(x for x, _y in prim[-1])
    gamma = math.exp(b * math.radians(dtheta_deg))
    # the revolved radius profile: the polygon's upper edge, per unit
    m_meas = (max(y for _x, y in prim[-1]) - h0) / (
        max(x for x, _y in prim[-1]) - min(x for x, _y in prim[0]))
    return {"a": a, "b": b, "dtheta_deg": dtheta_deg, "n": n,
            "h0": h0, "L0": L0, "L_tot": L_tot, "gamma": gamma,
            "m_layout": m_meas,
            "m_formula": h0 * (gamma - 1.0) / L0,
            "r_spiral_tip": rv[0], "r_central_tip": rcv[0]}


def main():
    print("=" * 78)
    print("DOES THE REFERENCE'S CONSTRUCTION REPRODUCE THE AUTHOR'S ROBOT?")
    print("=" * 78)
    print()
    print("  the measured robot:")
    print("     gamma   = %.7f" % GAMMA)
    print("     m       = %.8f  (the envelope's cone slope)" % M_MEAS)
    print("     r_tip   = %.4f   (the tip's envelope radius)" % R_TIP_MEAS)
    print("     L_0     = %.4f   (the tip unit's length)" % L0_MEAS)
    print("     N       = %d" % N_MEAS)
    print("     length  = %.4f" % LEN_MEAS)
    print()
    h0_req = M_MEAS * L0_MEAS / (GAMMA - 1.0)
    print("  the construction's formula m = h_0*(gamma-1)/L_0 requires")
    print("     h_0 = %.4f mm, against a measured %.4f mm  (ratio %.4f)"
          % (h0_req, R_TIP_MEAS, R_TIP_MEAS / h0_req))
    print()

    # --- the layout's actual numbers, over a wide parameter sweep ---------
    print("  the reference's ACTUAL layouts, over a (b, dTheta) sweep:")
    print("     dTheta      b         a        h0         L0       L_tot"
          "      gamma     m_layout")
    best = None
    for i in range(1, 400):
        dtheta = 10.0 + 0.5 * i
        for j in range(1, 120):
            b = 0.02 + 0.005 * j
            if abs(math.log(math.exp(b * math.radians(dtheta))) - math.log(GAMMA)) > 0.02:
                continue
            a = 1.0
            an = analyse(a, b, dtheta, N_MEAS)
            if an is None:
                continue
            # scale a so that the tip's outer radius matches the measurement
            k = R_TIP_MEAS / an["h0"]
            an2 = analyse(a * k, b, dtheta, N_MEAS)
            if an2 is None:
                continue
            err = abs(an2["L0"] - L0_MEAS) + abs(an2["L_tot"] - LEN_MEAS)
            if best is None or err < best[0]:
                best = (err, an2)
            if i % 40 == 0 and j % 20 == 0:
                print("   %7.1f %8.5f %8.3f %9.4f %9.4f %9.4f %10.6f %10.6f"
                      % (dtheta, b, an2["a"], an2["h0"], an2["L0"],
                         an2["L_tot"], an2["gamma"], an2["m_layout"]))
    print()
    if best:
        err, an = best
        print("  the best fit to the measurements (scaling `a` to match r_tip):")
        print("     dTheta = %.4f deg" % an["dtheta_deg"])
        print("     b      = %.6f" % an["b"])
        print("     a      = %.5f mm" % an["a"])
        print("     gamma  = %.7f   (the measured %.7f, the error %.2e)"
              % (an["gamma"], GAMMA, an["gamma"] - GAMMA))
        print("     h0     = %.4f   (the measured %.4f)" % (an["h0"], R_TIP_MEAS))
        print("     L_0    = %.4f   (the measured %.4f, the error %.4f)"
              % (an["L0"], L0_MEAS, an["L0"] - L0_MEAS))
        print("     L_tot  = %.4f   (the measured %.4f, the error %.4f)"
              % (an["L_tot"], LEN_MEAS, an["L_tot"] - LEN_MEAS))
        print("     m      = %.8f (the measured %.8f)"
              % (an["m_layout"], M_MEAS))
        print("     -> the total error %.4f mm" % err)

    # --- what the PAPER's taper formula says ------------------------------
    print()
    print("  the paper's taper formula 2*atan(b*(e^(2pi b)-1)/(sqrt(1+b^2)*(e^(2pi b)+1))):")
    for b in (0.04, 0.043661, 0.05, 0.09, 0.1, 0.14613214):
        eb = math.exp(2 * math.pi * b)
        t = 2.0 * math.atan(b * (eb - 1.0) / (math.sqrt(1 + b * b) * (eb + 1.0)))
        print("     b = %.8f -> the taper %.4f deg, tan(taper/2) = %.8f"
              % (b, math.degrees(t), math.tan(t / 2)))

    print()
    print("  AND the measured envelope's cone half-angle:")
    print("     atan(%.8f) = %.6f deg" % (M_MEAS, math.degrees(math.atan(M_MEAS))))
    print("     -> the measured cone's slope EQUALS b = tan(2.5 deg) exactly.")
    print("        That is the spiral's OWN growth rate: the arm's envelope")
    print("        cone has the same slope as the spiral's radius growth.")
    print("     for the 1 m arm (m = 0.0575) that means b = 0.0575.")

    data = {"measured": {"gamma": GAMMA, "m": M_MEAS, "r_tip": R_TIP_MEAS,
                         "L0": L0_MEAS, "N": N_MEAS, "length": LEN_MEAS},
            "required_h0": h0_req,
            "best_fit": None if not best else best[1]}
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
