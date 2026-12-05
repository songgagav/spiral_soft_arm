"""V29: THE 1 m ARM, SOLVED WITH THE VALIDATED ALGEBRA.

THE VALIDATION (see _v29_solve1m.py and the memory
spirobs-reference-layout-is-validated)
=========================================
The reference's own layout code with the author's default parameters
(a = 4.95, b = 0.1764, dTheta = 30 deg, p = 0.5, N = 24, turns = 3.0)
reproduces the author's MEASURED arm exactly:
    the length   464.082120 mm  (measured 464.0821)
    the tip L      5.491679 mm  (measured 5.4917)

So the layout's algebra is EXACT:

    gamma     = e^(b*dTheta)
    c_factor  = (1-p) + p*e^(2*pi*b)
    Lc        = c_factor * a * |gamma*e^(i*dTheta) - 1|
    L_tot     = Lc * (gamma^N - 1) / (gamma - 1)
    the base/tip radius ratio = gamma^(N-1)

THE 1 m ARM
===========
    42 units (the paper), the tip's diameter 5 mm, the base's 120 mm,
    the length 1000 mm.

    the base/tip ratio 24 = gamma^(N-1)  ->  gamma = 24^(1/41)
    the length fixes the scale: L_tot = Lc*(gamma^N-1)/(gamma-1) = 1000

    and dTheta (hence b) is the last unknown - it is fixed by the
    requirement that the tip's DIAMETER is 5 mm, because h0 (the tip
    polygon's max y) depends on dTheta through the chord's direction.

SO THE SOLVE IS:  dTheta is the ONE free parameter, and the tip's
diameter is the constraint that closes it. Everything else follows.

THE FRACTIONAL dTheta PROBLEM
=============================
The reference's code does `int(dtheta_deg)`, so a fractional step is
truncated. V29 must therefore REPLICATE the reference's geometry with a
fractional step. The clean way: the layout's tip unit is the quadrilateral

    p0 = rot(r0, 0), p1 = rot(r1, dTheta), q1 = rot(rc1, dTheta),
    q0 = rot(rc0, 0)

with the rotation that makes the central spiral's chord horizontal.
With a fractional dTheta the four points are still exactly computable,
so V29 computes the layout directly rather than calling the reference's
integer-only code. It is checked against the reference's own output at
an integer step, where the two must agree to 1e-12.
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

N = 42
TIP_DIA = 5.0
BASE_DIA = 120.0
L_TARGET = 1000.0


def c_factor(b):
    return (1.0 - P) + P * math.exp(2.0 * math.pi * b)


def layout_fractional(a, b, dtheta_deg, n):
    """The reference's layout, with a FRACTIONAL dTheta.

    Reproduces `_build_unfold_polygons` exactly, except that dtheta is
    not truncated to an integer.
    """
    dtheta = math.radians(dtheta_deg)
    gamma = math.exp(b * dtheta)
    cf = c_factor(b)

    r0 = a
    r1 = a * math.exp(b * dtheta)
    rc0 = cf * r0
    rc1 = cf * r1

    def pol(th, r):
        return (r * math.cos(th), r * math.sin(th))

    p0 = pol(0.0, r0)
    p1 = pol(dtheta, r1)
    q0 = pol(0.0, rc0)
    q1 = pol(dtheta, rc1)

    dq = (q1[0] - q0[0], q1[1] - q0[1])
    angle = -math.atan2(dq[1], dq[0])
    ca, sa = math.cos(angle), math.sin(angle)

    def rot(pt):
        x, y = pt
        return (x * ca - y * sa, x * sa + y * ca)

    base = [rot(p0), rot(p1), rot(q1), rot(q0)]

    prim = []
    cur_x = 0.0
    for k in range(n):
        s = gamma ** k
        scaled = [(x * s, y * s) for x, y in base]
        q0s, q1s = scaled[3], scaled[2]
        dx = cur_x - q0s[0]
        dy = -q0s[1]
        placed = [(x + dx, y + dy) for x, y in scaled]
        prim.append(placed)
        cur_x = dx + q1s[0]
    return prim


def metrics(a, b, dtheta_deg, n):
    prim = layout_fractional(a, b, dtheta_deg, n)
    h0 = max(y for _x, y in prim[0])
    Lc = max(x for x, _y in prim[0]) - min(x for x, _y in prim[0])
    L_tot = max(x for x, _y in prim[-1])
    base_r = max(y for _x, y in prim[-1])
    gamma = math.exp(b * math.radians(dtheta_deg))
    return {"a": a, "b": b, "dtheta_deg": dtheta_deg, "n": n,
            "h0": h0, "Lc": Lc, "L_tot": L_tot, "base_r": base_r,
            "gamma": gamma, "prim": prim,
            "c_factor": c_factor(b),
            "turns": 1.0 + n * dtheta_deg / 360.0}


def check_against_the_reference():
    """The fractional layout must agree with the reference's own code
    at an integer step."""
    a, b, d, n = 4.95, 0.1764, 30, 24
    turns = 1.0 + n * d / 360.0
    tv, rv, rcv, up, um, uc = _build_polar_units(a, b, d, turns, P)
    ref, _m = _build_unfold_polygons(a, b, d, P, turns, uc)
    mine = layout_fractional(a, b, d, n)
    worst = 0.0
    for pr, pm in zip(ref, mine):
        for (x0, y0), (x1, y1) in zip(pr, pm):
            worst = max(worst, math.hypot(x0 - x1, y0 - y1))
    print("  the fractional layout vs the reference's own code:")
    print("     the worst vertex difference: %.3e mm" % worst)
    return worst < 1e-12


def solve():
    """dTheta is the one free parameter; the tip's diameter closes it."""
    ratio = BASE_DIA / TIP_DIA
    gamma = ratio ** (1.0 / (N - 1))
    ln_g = math.log(gamma)
    best = None
    for i in range(1, 12001):
        dtheta = 5.0 + 0.01 * i
        b = ln_g / math.radians(dtheta)
        m = metrics(1.0, b, dtheta, N)
        if m["h0"] <= 0:
            continue
        # scale a so the tip's diameter is right
        k = TIP_DIA / (2.0 * m["h0"])
        m2 = metrics(m["a"] * k, b, dtheta, N)
        err = abs(m2["L_tot"] - L_TARGET)
        if best is None or err < best["err"]:
            best = dict(m2, err=err)
    return best


def main():
    print("=" * 78)
    print("V29: THE 1 m ARM")
    print("=" * 78)
    print()
    ok = check_against_the_reference()
    print("     -> %s" % ("PASS" if ok else "FAIL"))
    print()

    ratio = BASE_DIA / TIP_DIA
    gamma = ratio ** (1.0 / (N - 1))
    print("  N = %d, the tip's diameter %.1f, the base's %.1f, the length %.0f"
          % (N, TIP_DIA, BASE_DIA, L_TARGET))
    print("  the base/tip ratio %.1f = gamma^(N-1)  ->  gamma = %.9f"
          % (ratio, gamma))
    print()

    s = solve()
    print("  THE SOLVE:")
    print("     dTheta = %.6f deg" % s["dtheta_deg"])
    print("     b      = %.9f" % s["b"])
    print("     a      = %.6f mm" % s["a"])
    print("     gamma  = %.9f" % s["gamma"])
    print("     c_factor = %.7f" % s["c_factor"])
    print("     the turns = %.7f" % s["turns"])
    print("     Lc (the tip unit's chord) = %.6f mm" % s["Lc"])
    print("     the length = %.4f mm (the target %.0f, the error %.4f mm)"
          % (s["L_tot"], L_TARGET, s["err"]))
    print("     the tip's diameter  = %.4f (the target %.1f)"
          % (2 * s["h0"], TIP_DIA))
    print("     the base's diameter = %.4f (the target %.1f)"
          % (2 * s["base_r"], BASE_DIA))
    print()

    # --- the taper angle --------------------------------------------------
    eb = math.exp(2 * math.pi * s["b"])
    taper = 2.0 * math.atan(s["b"] * (eb - 1.0)
                             / (math.sqrt(1 + s["b"] ** 2) * (eb + 1.0)))
    m_env = (s["base_r"] - s["h0"]) / s["L_tot"]
    print("  THE CONE:")
    print("     the paper's taper formula: %.4f deg" % math.degrees(taper))
    print("     the layout's envelope slope: %.8f -> %.4f deg"
          % (m_env, math.degrees(math.atan(m_env))))
    print("     -> the arm's envelope is a cone of half-angle %.4f deg,"
          % math.degrees(math.atan(m_env)))
    print("        i.e. a full cone angle of %.4f deg."
          % (2 * math.degrees(math.atan(m_env))))
    print()

    # --- the units -------------------------------------------------------
    print("  THE 42 UNITS:")
    print("     j    x_start      x_end         L      the outer r"
          "   the inner r   the wall")
    rows = []
    for j, poly in enumerate(s["prim"]):
        xs = [x for x, _y in poly]
        ys = [y for _x, y in poly]
        x0, x1 = min(xs), max(xs)
        # the inner radius: the polygon's y at the SMALLER-x end, which
        # is the central spiral's end (the polygon's vertex 3, q0)
        q0x, q0y = poly[3]
        q1x, q1y = poly[2]
        rows.append({"j": j, "x0": x0, "x1": x1, "L": x1 - x0,
                     "r_out": max(ys), "r_in": q0y,
                     "q0": [q0x, q0y], "q1": [q1x, q1y]})
    for j in (0, 1, 2, 5, 10, 20, 30, 38, 39, 40, 41):
        r = rows[j]
        print("   %3d %11.4f %11.4f %10.4f %12.4f %12.4f %10.4f"
              % (j, r["x0"], r["x1"], r["L"], r["r_out"], r["r_in"],
                 r["r_out"] - r["r_in"]))
    print()
    print("  the lengths sum to %.4f; the units' advance per step:"
          % sum(r["L"] for r in rows))
    print("     the ratio of consecutive lengths: %.9f .. %.9f (gamma %.9f)"
          % (min(rows[i + 1]["L"] / rows[i]["L"] for i in range(len(rows) - 1)),
             max(rows[i + 1]["L"] / rows[i]["L"] for i in range(len(rows) - 1)),
             s["gamma"]))

    data = {
        "n": N, "p": P,
        "dtheta_deg": s["dtheta_deg"], "b": s["b"], "a": s["a"],
        "gamma": s["gamma"], "c_factor": s["c_factor"],
        "turns": s["turns"], "Lc": s["Lc"],
        "length_mm": s["L_tot"],
        "tip_dia_mm": 2 * s["h0"], "base_dia_mm": 2 * s["base_r"],
        "envelope_slope": m_env,
        "envelope_half_angle_deg": math.degrees(math.atan(m_env)),
        "taper_formula_deg": math.degrees(taper),
        "units": rows,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
