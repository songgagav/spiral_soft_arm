"""SOLVE THE 1 m ARM'S PARAMETERS, WITH THE BORE.

THE STRUCTURE, ESTABLISHED
===========================
The unit is the reference's band between the ORIGINAL spiral
    r(theta) = a * e^(b*theta)
and the CENTRAL spiral
    r_c(theta) = c_factor * a * e^(b*theta),
revolved in the spiral's own polar frame, so

    the unit's BORE     = r(theta)      (the elastic axis passes here)
    the unit's ENVELOPE = r_c(theta)

and c_factor = (1-p) + p*e^(2*pi*b) with p = 0.5, the paper's true
central spiral.

THE THREE CONSTRAINTS
======================
    the tip's envelope  = 2.5 mm   (the paper's 5 mm tip diameter)
    the root's envelope = 60 mm   (the paper's 120 mm base diameter)
    the length          = 1000 mm
    with 42 units and one free step, dTheta.

THE ENVELOPE'S RATIO IS INDEPENDENT OF a AND OF c_factor:
    60 / 2.5 = e^(b * n * dTheta)
    -> b = ln(24) / (n * dTheta)
so b is a function of dTheta alone. Then
    a = 2.5 / c_factor(b)
and the LENGTH is determined by the reference's layout. So there is
exactly ONE free parameter, dTheta, and ONE constraint, the length.

This script solves it, and then reports the quantities that decide
whether the result is physically buildable:
    * the WALL THICKNESS of each unit (the envelope minus the bore),
      which must be printable and must not be zero;
    * the bore vs the elastic axis's radius, which must clear;
    * the gap between the units, which the elastic axis bridges.

If the wall is too thin at the tip, the tip's envelope has to be
enlarged - and that is a real design trade, reported rather than
hidden.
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

OUT = HERE / "_v29_params.json"

N = 42
P = 0.5
TIP_R = 2.5
ROOT_R = 60.0
LENGTH = 1000.0


def c_factor(b):
    return (1.0 - P) + P * math.exp(2.0 * math.pi * b)


def layout_for(dtheta_deg):
    """The layout for a given dTheta, with b and a from the envelope."""
    dth = math.radians(dtheta_deg)
    b = math.log(ROOT_R / TIP_R) / (N * dth)
    cf = c_factor(b)
    a = TIP_R / cf
    turns = 1.0 + N * dtheta_deg / 360.0
    tv, rv, rcv, up, um, uc = _build_polar_units(a, b, dtheta_deg, turns, P)
    if uc != N:
        return None
    prim, _mir = _build_unfold_polygons(a, b, dtheta_deg, P, turns, uc)
    if not prim:
        return None
    length = max(x for x, _y in prim[-1])
    return {"dtheta_deg": dtheta_deg, "b": b, "c_factor": cf, "a": a,
            "length": length, "prim": prim, "unit_count": uc,
            "gamma": math.exp(b * dth)}


def find_dtheta(target_length=LENGTH):
    """Bisect on dTheta: the length grows with dTheta."""
    lo, hi = 5.0, 60.0
    flo = layout_for(lo)
    fhi = layout_for(hi)
    if flo is None or fhi is None:
        # the layout may reject some dTheta; scan for a valid bracket
        vals = []
        for i in range(1, 1101):
            d = 4.0 + 0.05 * i
            r = layout_for(d)
            if r is not None:
                vals.append((d, r["length"]))
        if not vals:
            return None
        prev = None
        for d, L in vals:
            if prev and (prev[1] - target_length) * (L - target_length) <= 0:
                lo, hi = prev[0], d
                break
            prev = (d, L)
        else:
            return None
    else:
        if flo["length"] > target_length or fhi["length"] < target_length:
            return None
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        r = layout_for(mid)
        if r is None:
            hi = mid
            continue
        if r["length"] < target_length:
            lo = mid
        else:
            hi = mid
    return layout_for(0.5 * (lo + hi))


def main():
    print("=" * 74)
    print("SOLVING THE 1 m ARM WITH A REAL BORE")
    print("=" * 74)
    print()
    print("  n = %d units, the tip's envelope %.1f mm, the root's %.1f mm,"
          % (N, TIP_R, ROOT_R))
    print("  the length %.0f mm" % LENGTH)
    print()
    print("  the length as a function of dTheta:")
    print("     dTheta   b         gamma      a        the length")
    for d in (20.0, 25.0, 28.0, 30.0, 32.0, 34.0, 36.0, 40.0):
        r = layout_for(d)
        if r is None:
            print("     %6.2f   (the layout rejected it)" % d)
            continue
        print("     %6.2f   %.6f  %.6f  %.6f  %10.3f"
              % (d, r["b"], r["gamma"], r["a"], r["length"]))

    best = find_dtheta()
    if best is None:
        print()
        print("  NO dTheta GIVES A 1000 mm ARM WITH THIS CONSTRUCTION.")
        print("  -> the paper's three numbers (5 mm tip, 120 mm base,")
        print("     1000 mm long) are NOT all compatible with the")
        print("     reference's construction and 42 units.")
        print()
        print("  the closest lengths available:")
        for d in (28.0, 30.0, 32.0, 34.0):
            r = layout_for(d)
            if r:
                print("     dTheta %.2f -> %.3f mm" % (d, r["length"]))
        return 1

    print()
    print("  the solution:")
    print("     dTheta = %.6f deg" % best["dtheta_deg"])
    print("     b      = %.8f" % best["b"])
    print("     gamma  = %.8f" % best["gamma"])
    print("     a      = %.6f mm" % best["a"])
    print("     c_factor = %.6f" % best["c_factor"])
    print("     the length = %.4f mm" % best["length"])

    dth = math.radians(best["dtheta_deg"])
    b = best["b"]
    cf = best["c_factor"]
    a = best["a"]
    prim = best["prim"]

    print()
    print("  the units:")
    print("    j   x_start    x_end      L   the bore   the envelope"
          "   the wall")
    walls = []
    for j in (0, 1, 5, 20, 40, 41):
        poly = prim[j]
        xs = [x for x, _y in poly]
        th0, th1 = j * dth, (j + 1) * dth
        b0, b1 = a * math.exp(b * th0), a * math.exp(b * th1)
        o0, o1 = cf * b0, cf * b1
        w = 0.5 * ((o0 - b0) + (o1 - b1))
        walls.append((j, w))
        print("   %3d %9.4f %9.4f %8.4f  %7.4f   %7.4f    %7.4f"
              % (j, min(xs), max(xs), max(xs) - min(xs),
                 0.5 * (b0 + b1), 0.5 * (o0 + o1), w))
    # the wall over the whole arm
    allw = []
    for j in range(N):
        th0, th1 = j * dth, (j + 1) * dth
        b0, b1 = a * math.exp(b * th0), a * math.exp(b * th1)
        allw.append(0.5 * ((cf - 1) * b0 + (cf - 1) * b1))
    print("     the wall over the whole arm: %.4f (tip) .. %.4f (root)"
          % (allw[0], allw[-1]))

    # the elastic axis
    taper = 2.0 * math.atan(
        (b * (math.exp(2 * math.pi * b) - 1.0))
        / (math.sqrt(b * b + 1.0) * (math.exp(2 * math.pi * b) + 1.0)))
    l_vtip = (cf * a * math.sqrt(b * b + 1.0)) / b
    print()
    print("  the taper angle: %.4f deg" % math.degrees(taper))
    print("  the elastic axis (the reference's law, elastic_percent):")
    for pct in (5.0, 10.0, 15.0):
        m = math.tan(math.radians(pct / 100.0 * math.degrees(taper) / 2.0))
        r_tip = m * l_vtip
        r_root = m * (LENGTH + l_vtip)
        # the clearance against the bore at each end
        bore_tip = a
        bore_root = a * math.exp(b * N * dth)
        print("     %4.1f%%: the radius %7.4f (tip) .. %7.4f (root)"
              "   the bore %7.4f .. %7.4f   the clearance"
              " %7.4f .. %7.4f"
              % (pct, r_tip, r_root, bore_tip, bore_root,
                 bore_tip - r_tip, bore_root - r_root))

    data = {
        "unit_count": N, "p": P,
        "dtheta_deg": best["dtheta_deg"], "b": best["b"], "a": best["a"],
        "c_factor": best["c_factor"], "gamma": best["gamma"],
        "length_mm": best["length"],
        "tip_envelope_r_mm": TIP_R, "root_envelope_r_mm": ROOT_R,
        "bore_tip_mm": a, "bore_root_mm": a * math.exp(b * N * dth),
        "wall_tip_mm": allw[0], "wall_root_mm": allw[-1],
        "taper_deg": math.degrees(taper),
        "l_vtip_mm": l_vtip,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
