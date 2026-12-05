"""SOLVE THE 1 m ARM'S PARAMETERS FROM THE REFERENCE'S OWN FORMULAS.

WHAT IS FIXED
=============
  * 42 units, 1000 mm long, a 5 mm tip diameter, a 120 mm base diameter.
  * the construction: the reference's `_build_unfold_polygons` (extracted
    verbatim into `v29_reference_geometry.py`).

THE THREE UNKNOWNS: a, b, dTheta
=================================
  a      the scale of the spiral
  b      its growth rate
  dTheta the angular step per unit

THE THREE EQUATIONS, ALL FROM THE REFERENCE'S OWN OUTPUT
=========================================================
  1. the layout's total axial length = 1000 mm
  2. the tip unit's envelope (the max y over the tip unit) = 2.5 mm
  3. the root unit's envelope = 60 mm

Note the envelope is measured as the reference's max y, i.e. the
DISTANCE FROM THE LAYOUT'S AXIS, because the layout's lower edge (the
central spiral's chord) is the axis the reference revolves about.

THE SOLVER
==========
The system is solved by a nested bisection:
  * the outer loop bisects on dTheta;
  * for each dTheta, a is scaled to satisfy the LENGTH (the length is
    linear in a, so one probe suffices);
  * then the residual is the envelope mismatch.
Because the length is linear in a, and the envelopes are proportional
to a as well, the envelope RATIO (60/2.5 = 24) is independent of a, so
b is determined by dTheta alone:
    e^(b * n * dTheta) ~ 24, with the reference's c_factor folded in.
Then a is fixed by the length, and the envelope ratio is CHECKED.
That leaves one degree of freedom to scan: dTheta.

The result is reported whether or not it converges. If the paper's
three numbers cannot be satisfied by this construction, that is a
finding, not a failure to be hidden.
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

OUT = HERE / "_v29_layout_solved.json"

N = 42
P = 0.5
TIP_R = 2.5
ROOT_R = 60.0
LENGTH = 1000.0


def layout(a, b, dtheta_deg):
    turns = 1.0 + N * dtheta_deg / 360.0
    tv, rv, rcv, up, um, uc = _build_polar_units(a, b, dtheta_deg, turns, P)
    if uc != N:
        return None
    prim, _mir = _build_unfold_polygons(a, b, dtheta_deg, P, turns, uc)
    if not prim:
        return None
    env = []
    for poly in prim:
        env.append(max(y for _x, y in poly))
    return {
        "length": max(x for x, _y in prim[-1]),
        "env_tip": env[0],
        "env_root": env[-1],
        "env": env,
        "prim": prim,
    }


def solve_a(b, dtheta_deg):
    """Scale a so the length is 1000 mm."""
    probe = layout(1.0, b, dtheta_deg)
    if probe is None or probe["length"] <= 0:
        return None
    return LENGTH / probe["length"]


def scan():
    """Scan dTheta; for each, solve b from the envelope ratio, then a
    from the length, and score the envelope mismatch."""
    rows = []
    for i in range(1, 901):
        dtheta_deg = 10.0 + 0.05 * i
        dth = math.radians(dtheta_deg)
        # b from the envelope ratio: the envelope is proportional to
        # a * exp(b * n * dTheta) up to the band's shape, so
        #   exp(b*n*dTheta) = ROOT_R/TIP_R * (the tip's factor)/(root's)
        # and the factor depends on b through c_factor. Iterate.
        b = 0.10
        for _ in range(40):
            cf = (1.0 - P) + P * math.exp(2.0 * math.pi * b)
            b_new = math.log(ROOT_R / TIP_R) / (N * dth)
            b_new = min(max(b_new, 0.01), 0.9)
            if abs(b_new - b) < 1e-13:
                b = b_new
                break
            b = 0.5 * b + 0.5 * b_new
        a = solve_a(b, dtheta_deg)
        if a is None:
            continue
        r = layout(a, b, dtheta_deg)
        if r is None:
            continue
        # now correct b so the envelope ratio matches exactly
        b2 = b
        for _ in range(60):
            a2 = solve_a(b2, dtheta_deg)
            if a2 is None:
                break
            r2 = layout(a2, b2, dtheta_deg)
            if r2 is None:
                break
            ratio = r2["env_root"] / r2["env_tip"]
            want = ROOT_R / TIP_R
            # d(log ratio)/d(b) is positive; nudge
            eps = 1e-5
            a3 = solve_a(b2 + eps, dtheta_deg)
            r3 = layout(a3, b2 + eps, dtheta_deg) if a3 else None
            if r3 is None:
                break
            ratio2 = r3["env_root"] / r3["env_tip"]
            deriv = (ratio2 - ratio) / eps
            if abs(deriv) < 1e-12:
                break
            b2 -= (ratio - want) / deriv
            b2 = min(max(b2, 0.005), 0.9)
        a2 = solve_a(b2, dtheta_deg)
        if a2 is None:
            continue
        r2 = layout(a2, b2, dtheta_deg)
        if r2 is None:
            continue
        score = (abs(r2["env_tip"] - TIP_R) / TIP_R
                 + abs(r2["env_root"] - ROOT_R) / ROOT_R)
        rows.append({"dtheta_deg": dtheta_deg, "b": b2, "a": a2,
                     "length": r2["length"], "env_tip": r2["env_tip"],
                     "env_root": r2["env_root"], "score": score})
    return rows


def main():
    print("=" * 74)
    print("SOLVING THE 1 m ARM FROM THE REFERENCE'S OWN FORMULAS")
    print("=" * 74)
    print()
    print("  the target: %d units, %.0f mm long, the tip's envelope %.1f mm,"
          " the root's %.1f mm"
          % (N, LENGTH, TIP_R, ROOT_R))
    print()
    rows = scan()
    if not rows:
        print("  no layout was produced")
        return 1
    rows.sort(key=lambda r: r["score"])
    print("  the best 8 candidates:")
    print("    dTheta      b          a       the length   the tip   the root"
          "   the error")
    for r in rows[:8]:
        print("   %7.3f  %.6f  %8.4f  %10.3f  %8.4f  %8.4f  %8.4f%%"
              % (r["dtheta_deg"], r["b"], r["a"], r["length"], r["env_tip"],
                 r["env_root"], 100 * r["score"]))
    best = rows[0]
    print()
    print("  the best:")
    print("     dTheta = %.6f deg" % best["dtheta_deg"])
    print("     b      = %.8f" % best["b"])
    print("     a      = %.6f mm" % best["a"])
    print("     gamma  = %.8f" % math.exp(best["b"] * math.radians(best["dtheta_deg"])))
    print("     the length    = %.4f mm" % best["length"])
    print("     the tip       = %.4f mm (target %.1f)" % (best["env_tip"], TIP_R))
    print("     the root      = %.4f mm (target %.1f)" % (best["env_root"], ROOT_R))

    # the geometry of the best
    r = layout(best["a"], best["b"], best["dtheta_deg"])
    print()
    print("  the units:")
    print("    j    x_start     x_end       L   the envelope  the band's y")
    for j in (0, 1, 5, 20, 40, 41):
        poly = r["prim"][j]
        xs = [x for x, _y in poly]
        ys = [y for _x, y in poly]
        print("   %3d %10.4f %10.4f %8.4f  %10.4f   %8.4f..%8.4f"
              % (j, min(xs), max(xs), max(xs) - min(xs), r["env"][j],
                 min(ys), max(ys)))

    # the taper and the elastic axis
    b = best["b"]
    taper = 2.0 * math.atan(
        (b * (math.exp(2 * math.pi * b) - 1.0))
        / (math.sqrt(b * b + 1.0) * (math.exp(2 * math.pi * b) + 1.0)))
    cf = (1.0 - P) + P * math.exp(2.0 * math.pi * b)
    l_vtip = (cf * best["a"] * math.sqrt(b * b + 1.0)) / b
    print()
    print("  the taper angle: %.4f deg" % math.degrees(taper))
    print("  the reference's cone check: the envelope's slope = %.6f,"
          " and tan(taper/2) = %.6f"
          % ((ROOT_R - TIP_R) / LENGTH, math.tan(taper / 2)))
    print("  l_vtip = %.4f mm" % l_vtip)
    print()
    print("  the elastic axis (the reference's law) for the paper's 10%:")
    m = math.tan(math.radians(10.0 / 100.0 * math.degrees(taper) / 2.0))
    print("     the radius: %.4f (tip) .. %.4f (root)"
          % (m * l_vtip, m * (LENGTH + l_vtip)))

    data = {
        "unit_count": N, "p": P,
        "dtheta_deg": best["dtheta_deg"], "b": best["b"], "a": best["a"],
        "gamma": math.exp(best["b"] * math.radians(best["dtheta_deg"])),
        "length_mm": best["length"],
        "env_tip_mm": best["env_tip"], "env_root_mm": best["env_root"],
        "score": best["score"], "taper_deg": math.degrees(taper),
        "c_factor": cf, "l_vtip_mm": l_vtip,
        "top_candidates": rows[:8],
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
