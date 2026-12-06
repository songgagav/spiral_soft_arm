"""THE DECISIVE FIT: can the reference's construction reproduce the
author's MEASURED arm?

THE QUESTION
============
Everything in the V29 rebuild depends on whether the reference's
`_build_unfold_polygons` (the STRAIGHTENED spiral layout that the
3-cable branch revolves about the layout axis) is the construction the
author's printed parts actually use.

Earlier attempts compared the reference's layout to the measured arm
with `a` and `b` tied together by a fitted law, which was circular and
failed. This script does it PROPERLY: it solves the layout's OWN
algebra for the tip unit's outer chord length, and then searches the
(b, dTheta) plane for the layout that matches all four measured
numbers at once:

    gamma   = 1.0967629   the length's ratio
    h0      = 4.8477      the tip's outer radius (the layout's max y)
    L0      = 5.4917      the tip unit's length
    L_tot   = 464.0821    the arm's length

FOUR numbers, TWO free parameters (b, dTheta) - and `a` is a pure
scale, fixed by h0. So there are TWO independent constraints to
satisfy. If the construction is right, they close on a single point
and the residual is tiny. If it is wrong, they do not close.

THE LAYOUT'S ALGEBRA (derived from the reference's own code)
============================================================
    gamma = e^(b*dTheta)
    the advance per unit k = gamma^k * Lc, where
        Lc = |q1 - q0| = the OUTER chord of the tip unit
           = c_factor * a * |gamma*e^(i*dTheta) - 1|
    so  L_tot = Lc * (gamma^N - 1) / (gamma - 1)
    and the tip unit's length L0 is the x-extent of its polygon.

The tip unit's outer radius h0 (the revolved radius) and L0 are then
MEASURED off the polygon, not assumed.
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

OUT = HERE / "_v29_ref_fit.json"
P = 0.5

# the author's MEASURED arm
GAMMA_M = 1.0967629
H0_M = 4.84773684
L0_M = 5.49167872
N_M = 24
LTOT_M = 464.0821


def c_factor(b):
    return (1.0 - P) + P * math.exp(2.0 * math.pi * b)


def layout_metrics(a, b, dtheta_deg, n):
    """The layout's own numbers. Returns None if the layout is invalid."""
    turns = 1.0 + n * dtheta_deg / 360.0
    tv, rv, rcv, up, um, uc = _build_polar_units(a, b, dtheta_deg, turns, P)
    if uc != n:
        return None
    prim, mir = _build_unfold_polygons(a, b, dtheta_deg, P, turns, uc)
    if not prim or len(prim) != n:
        return None
    p0 = prim[0]
    xs = [x for x, _y in p0]
    ys = [y for _x, y in p0]
    h0 = max(ys)
    if h0 <= 1e-12:
        return None
    L0 = max(xs) - min(xs)
    L_tot = max(x for x, _y in prim[-1])
    gamma = math.exp(b * math.radians(dtheta_deg))
    return {"a": a, "b": b, "dtheta_deg": dtheta_deg, "n": n,
            "h0": h0, "L0": L0, "L_tot": L_tot, "gamma": gamma,
            "x0": min(xs), "verts": p0}


def score(a, b, dtheta_deg, n):
    m = layout_metrics(a, b, dtheta_deg, n)
    if m is None:
        return None, None
    # a pure scale: fix the tip's outer radius, then compare the rest
    k = H0_M / m["h0"]
    m2 = dict(m, a=m["a"] * k, h0=m["h0"] * k, L0=m["L0"] * k,
              L_tot=m["L_tot"] * k)
    # two constraints: the length's ratio and the arm's length
    e1 = abs(math.log(m2["gamma"]) - math.log(GAMMA_M))
    e2 = abs(math.log(m2["L_tot"]) - math.log(LTOT_M))
    # and a diagnostic: the tip unit's length
    e3 = abs(math.log(m2["L0"]) - math.log(L0_M))
    return e1 + e2, (m2, e1, e2, e3)


def main():
    print("=" * 78)
    print("CAN THE REFERENCE'S CONSTRUCTION REPRODUCE THE AUTHOR'S ARM?")
    print("=" * 78)
    print()
    print("  the measured arm:  gamma %.7f   h0 %.4f   L0 %.4f   L_tot %.4f"
          % (GAMMA_M, H0_M, L0_M, LTOT_M))
    print()

    best = None
    rows = []
    for i in range(1, 800):
        dtheta = 5.0 + 0.05 * i
        for j in range(1, 300):
            b = 0.01 + 0.002 * j
            gamma = math.exp(b * math.radians(dtheta))
            if abs(math.log(gamma / GAMMA_M)) > 0.03:
                continue
            s, info = score(1.0, b, dtheta, N_M)
            if info is None:
                continue
            m2, e1, e2, e3 = info
            rows.append((s, m2, e1, e2, e3))
            if best is None or s < best[0]:
                best = (s, m2, e1, e2, e3)

    rows.sort(key=lambda r: r[0])
    print("  the best layouts (the tip's outer radius is matched by the scale):")
    print("     dTheta      b        a        L0       L_tot     gamma"
          "      e1        e2        e3")
    for s, m, e1, e2, e3 in rows[:12]:
        print("   %7.2f %8.5f %8.4f %9.4f %10.4f %10.6f  %8.5f %8.5f %8.5f"
              % (m["dtheta_deg"], m["b"], m["a"], m["L0"], m["L_tot"],
                 m["gamma"], e1, e2, e3))
    print()
    if best:
        s, m, e1, e2, e3 = best
        print("  the best:")
        print("     dTheta = %.4f deg" % m["dtheta_deg"])
        print("     b      = %.8f" % m["b"])
        print("     a      = %.6f mm" % m["a"])
        print("     gamma  = %.8f  (the measured %.8f, the error %.2e)"
              % (m["gamma"], GAMMA_M, m["gamma"] - GAMMA_M))
        print("     L0     = %.4f  (the measured %.4f, the error %.4f, %.3f %%)"
              % (m["L0"], L0_M, m["L0"] - L0_M, 100 * (m["L0"] / L0_M - 1)))
        print("     L_tot  = %.4f  (the measured %.4f, the error %.4f, %.3f %%)"
              % (m["L_tot"], LTOT_M, m["L_tot"] - LTOT_M,
                 100 * (m["L_tot"] / LTOT_M - 1)))
        print()
        print("     the tip unit's polygon (the layout's x, y):")
        for x, y in m["verts"]:
            print("        %12.6f %12.6f" % (x, y))
        print()
        # the conclusion
        print("  THE VERDICT:")
        if e1 < 1e-3 and e2 < 1e-3:
            print("     the construction CLOSES on the measurements.")
            print("     -> the reference's layout IS the author's construction,")
            print("        and the 1 m arm can be solved by the same route.")
        else:
            print("     the construction does NOT close (e1 %.4g, e2 %.4g)."
                  % (e1, e2))
            print("     -> the reference's layout is NOT the author's")
            print("        construction; the arm must be built from the")
            print("        MEASURED laws instead.")

    data = {"best": None if not best else {
        "dtheta_deg": best[1]["dtheta_deg"], "b": best[1]["b"],
        "a": best[1]["a"], "gamma": best[1]["gamma"],
        "L0": best[1]["L0"], "L_tot": best[1]["L_tot"],
        "e_gamma": best[2], "e_length": best[3], "e_L0": best[4]}}
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
