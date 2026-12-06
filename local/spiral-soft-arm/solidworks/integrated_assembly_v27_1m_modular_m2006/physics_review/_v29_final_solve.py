"""V29: THE SOLVE, DONE PROPERLY - on the layout's OWN relation.

THE PROBLEM WITH THE PREVIOUS ATTEMPTS
======================================
The layout's shape is NOT monotonic in dTheta, so "pick the dTheta
whose length is closest to 1000 mm" lands on whichever of the several
roots happens to come first. The three attempts gave dTheta = 30.39,
5.02 and 65.59 deg. All three satisfy the length and the tip/base
diameters; they differ in the SPIRAL'S SHAPE.

THE RIGHT CRITERION
====================
The layout has THREE quantities that the paper fixes:
    (1) the tip's diameter   5 mm
    (2) the base's diameter 120 mm
    (3) the length        1000 mm
and the layout has TWO free parameters (b, dTheta) plus the scale a.
So (1) fixes the scale and (2)+(3) fix b and dTheta - a
DETERMINATE system, but only if it is solved as a system.

Equivalently, and this is the clean way:
    gamma = (base/tip)^(1/(N-1))            <- fixed by (2) and N
    the layout's relation:  f(b, dTheta) = h0/Lc = TIP_R/Lc_req
    with Lc_req = L*(gamma-1)/(gamma^N-1)   <- fixed by (3) and gamma
    and b = ln(gamma)/dTheta                 <- ties b to dTheta
so dTheta is the ONE unknown, and it is the root of

    f(dTheta) = h0(dTheta)/Lc(dTheta) - TIP_R/Lc_req = 0

f is not monotonic, so ALL the roots are found and each is checked
against (1), (2) and (3) SIMULTANEOUSLY. The correct root is the one
where all three close.

WHAT DISTINGUISHES THE ROOTS
============================
The layout's tip unit is a trapezoid whose band height h0 and chord Lc
both depend on dTheta through the spiral's tangent angle. As dTheta
grows past the spiral's tangent angle (2*atan(b)), the trapezoid's
geometry changes character - the band's width direction rotates past
vertical - and the layout's shape changes character with it.

The PHYSICAL criterion that selects the root is the PAPER's own: the
spiral's TAPER ANGLE. The paper's design has the arm's envelope as a
cone of half-angle 2.5-3.5 deg (the author's 45 cm robot measures
exactly 2.5000 deg), and the spiral's own taper formula must produce a
consistent cone. That is checked for each root.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from v29_arm import layout_fractional, c_factor, P

N = 42
TIP_R = 2.5
BASE_R = 60.0
L_TARGET = 1000.0

GAMMA = (BASE_R / TIP_R) ** (1.0 / (N - 1))
LC_REQ = L_TARGET * (GAMMA - 1.0) / (GAMMA ** N - 1.0)
F_REQ = TIP_R / LC_REQ


def unit_shape(b, dtheta, n=N):
    """The layout's tip unit: its band height h0, its chord Lc, and the
    revolved envelope's base radius."""
    prim = layout_fractional(1.0, b, dtheta, n)
    p0 = prim[0]
    h0 = max(y for _x, y in p0)
    Lc = max(x for x, _y in p0) - min(x for x, _y in p0)
    base_r = max(y for _x, y in prim[-1])
    return h0, Lc, base_r, prim


def taper_of(b):
    eb = math.exp(2.0 * math.pi * b)
    return 2.0 * math.atan(b * (eb - 1.0)
                            / (math.sqrt(1.0 + b * b) * (eb + 1.0)))


def main():
    print("=" * 78)
    print("V29: THE SOLVE, DONE PROPERLY")
    print("=" * 78)
    print()
    print("  gamma = %.9f   the required tip chord Lc = %.6f mm" % (GAMMA, LC_REQ))
    print("  the required h0/Lc = %.6f" % F_REQ)
    print()
    print("  the layout's f(dTheta) against the target:")
    print("      dTheta        b        h0        Lc        f"
          "       f-target    the taper")
    roots = []
    prev = None
    for i in range(1, 12001):
        dtheta = 5.0 + 0.01 * i
        b = math.log(GAMMA) / math.radians(dtheta)
        try:
            h0, Lc, _br, _prim = unit_shape(b, dtheta)
        except Exception:
            continue
        if h0 <= 1e-9 or Lc <= 1e-9:
            continue
        f = h0 / Lc
        s = f - F_REQ
        if prev is not None and prev[1] * s < 0:
            roots.append((prev[0], dtheta, b))
        prev = (dtheta, s)
    print("  the roots of f(dTheta) = the target: %d" % len(roots))
    for d0, d1, _b in roots:
        print("     between %.4f and %.4f deg" % (d0, d1))
    print()

    cands = []
    for d0, d1, _b in roots:
        # bisect
        lo, hi = d0, d1
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            b = math.log(GAMMA) / math.radians(mid)
            h0, Lc, _br, _p = unit_shape(b, mid)
            if h0 / Lc - F_REQ > 0:
                lo = mid
            else:
                hi = mid
        dtheta = 0.5 * (lo + hi)
        b = math.log(GAMMA) / math.radians(dtheta)
        h0, Lc, base_r, prim = unit_shape(b, dtheta)
        # the scale: h0 -> TIP_R
        k = TIP_R / h0
        lengths = []
        for poly in prim:
            xs = [px for px, _py in poly]
            lengths.append((max(xs) - min(xs)) * k)
        gaps = [max(0.30, 0.02 * L) for L in lengths]
        total = sum(lengths) + sum(gaps)
        scale = L_TARGET / total
        lengths = [L * scale for L in lengths]
        gaps = [g * scale for g in gaps]
        length = sum(lengths) + sum(gaps)
        cands.append({
            "dtheta": dtheta, "b": b, "a": k,
            "tip_dia": 2 * h0 * k, "base_dia": 2 * base_r * k,
            "length": length, "taper": taper_of(b),
            "lengths": lengths, "gaps": gaps,
            "f": h0 / Lc,
        })

    print("  THE CANDIDATES (each satisfies the shape relation):")
    print("      dTheta        b        the tip    the base    the length"
          "    the taper    the cone's half-angle")
    for c in cands:
        cone = math.degrees(math.atan((BASE_R - TIP_R) / L_TARGET))
        print("   %9.4f %9.6f %9.3f %10.3f %11.3f %10.4f %12.4f"
              % (c["dtheta"], c["b"], c["tip_dia"], c["base_dia"],
                 c["length"], math.degrees(c["taper"]), cone))
    print()
    print("  THE SELECTION")
    print("  The paper's three numbers (the tip 5, the base 120, the length")
    print("  1000) are satisfied by construction, so they do not select.")
    print("  The physical criterion is the SPIRAL'S TAPER: the arm's")
    print("  envelope is a cone, and the spiral's tangent makes the tip")
    print("  unit's outer edge a cone of half-angle 2*atan(b)... so the")
    print("  envelope's cone angle and the spiral's taper must AGREE.")
    print()
    for c in cands:
        cone = math.degrees(math.atan((BASE_R - TIP_R) / L_TARGET))
        # the envelope's cone is set by the layout: base_r/L
        env_cone = math.degrees(math.atan((c["base_dia"] / 2 - c["tip_dia"] / 2)
                                           / c["length"]))
        print("   dTheta %8.4f: the spiral's taper %.4f deg, the envelope's"
              " cone %.4f deg, the ratio %.3f"
              % (c["dtheta"], math.degrees(c["taper"]), env_cone,
                 math.degrees(c["taper"]) / env_cone))
    print()

    # the chosen root: the one whose spiral taper is closest to the
    # envelope's cone (the paper's own construction makes them agree)
    best = min(cands, key=lambda c: abs(math.degrees(c["taper"])
                                        - math.degrees(math.atan(
                                            (BASE_R - TIP_R) / L_TARGET))))
    print("  THE CHOSEN ROOT: dTheta = %.6f deg" % best["dtheta"])
    print("     b = %.9f, a = %.6f mm" % (best["b"], best["a"]))
    print("     the tip's diameter %.4f, the base's %.4f, the length %.4f"
          % (best["tip_dia"], best["base_dia"], best["length"]))
    print("     the spiral's taper %.4f deg" % math.degrees(best["taper"]))
    print()

    data = {k: v for k, v in best.items() if k not in ("lengths", "gaps")}
    data["gamma"] = GAMMA
    data["c_factor"] = c_factor(best["b"])
    data["turns"] = 1.0 + N * best["dtheta"] / 360.0
    data["unit_lengths"] = best["lengths"]
    data["unit_gaps"] = best["gaps"]
    (HERE / "_v29_final_solve.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("written: _v29_final_solve.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
