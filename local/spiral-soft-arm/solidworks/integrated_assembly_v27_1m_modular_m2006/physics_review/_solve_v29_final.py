"""V29: THE FINAL SOLVE, WITH THE CORRECT ENVELOPE.

THE CORRECTION THAT MATTERS
===========================
The band's true radii, in the spiral's own polar frame, are:

    the BORE     = the ORIGINAL spiral,  r(theta) = a * e^(b*theta)
    the ENVELOPE = the CENTRAL spiral,  r_c(theta) = c_factor * a * e^(b*theta)
    c_factor = (1 - p) + p * e^(2*pi*b),  p = 0.5 (the true central spiral)

The reference's STRAIGHTENED layout puts the CENTRAL spiral on y = 0 and
the ORIGINAL spiral at y = the band's height. Revolved about the layout
axis (what the reference's three-cable branch does, and what V28
inherited) that puts y = 0 on the arm's axis: the bore becomes ZERO
and the units touch. That is V28's defect.

Revolved in the SPIRAL'S OWN POLAR FRAME, the unit is an annular
sector with a real bore, and the elastic axis - a separate cone -
passes through it. That is what the paper describes ("An elastic axis
10% thickness connects the discrete units") and what the author's
printed parts show.

THE THREE NUMBERS
==================
    42 units, 1000 mm long, the tip's envelope 2.5 mm (the paper's 5 mm
    tip diameter), the root's envelope 60 mm (the 120 mm base).

The envelope's ratio fixes b, given dTheta:
    60 / 2.5 = e^(b * n * dTheta)      (c_factor cancels)
    -> b = ln(24) / (n * dTheta)
Then c_factor(b), then a = 2.5 / c_factor.

And the LENGTH is then DETERMINED by the reference's layout. So dTheta
is the single free parameter, and the length picks it. That is the
whole solve - and if it does not close, the paper's three numbers are
not all compatible with this construction, which is a finding to
report, not a failure to hide.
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

N = 42
P = 0.5
TIP_ENV = 2.5
ROOT_ENV = 60.0
TARGET_LEN = 1000.0


def c_factor(b, p=P):
    return (1.0 - p) + p * math.exp(2.0 * math.pi * b)


def solve_b(dtheta_deg):
    """b from the envelope's ratio: e^(b*n*dTheta) = ROOT/TIP."""
    dth = math.radians(dtheta_deg)
    b = math.log(ROOT_ENV / TIP_ENV) / (N * dth)
    # c_factor depends on b; the envelope's ratio is
    #   (c(b) * a * e^(b*n*dth)) / (c(b) * a) = e^(b*n*dth),
    # so c cancels exactly and b is closed-form. But the layout's
    # units are indexed from the tip, and the envelope at the ROOT
    # END of the last unit is at theta = n*dTheta, so:
    return b


def layout(a, b, dtheta_deg):
    turns = 1.0 + N * dtheta_deg / 360.0
    tv, rv, rcv, up, um, uc = _build_polar_units(a, b, dtheta_deg, turns, P)
    if uc != N:
        return None
    prim, _mir = _build_unfold_polygons(a, b, dtheta_deg, P, turns, uc)
    if not prim:
        return None
    return {"length": max(x for x, _y in prim[-1]), "prim": prim,
            "spiral_r": rv, "central_r": rcv, "unit_count": uc}


def solve(dtheta_deg):
    """The full solve for a given dTheta."""
    b = solve_b(dtheta_deg)
    cf = c_factor(b)
    a = TIP_ENV / cf
    L = layout(a, b, dtheta_deg)
    if L is None:
        return None
    dth = math.radians(dtheta_deg)
    env_tip = cf * a
    env_root = cf * a * math.exp(b * N * dth)
    bore_tip = a
    bore_root = a * math.exp(b * N * dth)
    return {"dtheta_deg": dtheta_deg, "b": b, "c_factor": cf, "a": a,
            "length": L["length"], "prim": L["prim"],
            "spiral_r": L["spiral_r"], "central_r": L["central_r"],
            "env_tip": env_tip, "env_root": env_root,
            "bore_tip": bore_tip, "bore_root": bore_root,
            "gamma": math.exp(b * dth)}


def main():
    print("=" * 74)
    print("V29: THE 1 m ARM, SOLVED")
    print("=" * 74)
    print()
    print("  the structure:")
    print("     the bore     = the original spiral   r = a*e^(b*theta)")
    print("     the envelope = the central spiral   r_c = c_factor*r")
    print("     c_factor = %.6f at b = 0.148" % c_factor(0.148))
    print()
    print("  the target: %d units, %.0f mm, the tip's envelope %.2f mm,"
          " the root's %.2f mm" % (N, TARGET_LEN, TIP_ENV, ROOT_ENV))
    print()

    rows = []
    for i in range(1, 1401):
        d = 12.0 + 0.02 * i
        r = solve(d)
        if r:
            rows.append(r)
    rows.sort(key=lambda r: abs(r["length"] - TARGET_LEN))
    print("  the length as a function of dTheta:")
    print("     dTheta      b         a       the length   the tip"
          "    the root    the bore tip/root")
    for r in rows[::max(1, len(rows) // 12)][:12]:
        print("   %7.3f  %.6f  %8.4f  %10.3f  %8.4f  %8.4f   %7.4f /%8.4f"
              % (r["dtheta_deg"], r["b"], r["a"], r["length"], r["env_tip"],
                 r["env_root"], r["bore_tip"], r["bore_root"]))

    best = rows[0]
    print()
    print("  the solution:")
    print("     dTheta = %.6f deg" % best["dtheta_deg"])
    print("     b      = %.8f" % best["b"])
    print("     a      = %.6f mm" % best["a"])
    print("     c_factor = %.6f" % best["c_factor"])
    print("     gamma  = %.8f" % best["gamma"])
    print("     the length    = %.4f mm (target %.0f, the error %.4f %%)"
          % (best["length"], TARGET_LEN,
             100 * (best["length"] - TARGET_LEN) / TARGET_LEN))
    print("     the tip's envelope = %.4f mm (the diameter %.4f, the"
          " paper's 5)" % (best["env_tip"], 2 * best["env_tip"]))
    print("     the root's envelope = %.4f mm (the diameter %.4f, the"
          " paper's 120)" % (best["env_root"], 2 * best["env_root"]))
    print("     the bore: %.4f (tip) .. %.4f (root)"
          % (best["bore_tip"], best["bore_root"]))
    print("     the WALL: %.4f (tip) .. %.4f (root)"
          % (best["env_tip"] - best["bore_tip"],
             best["env_root"] - best["bore_root"]))

    # ---- the units' axial extents and the gap --------------------------
    prim = best["prim"]
    print()
    print("  the units:")
    print("    j    x_start     x_end       L    the bore   the envelope")
    for j in (0, 1, 5, 20, 40, 41):
        poly = prim[j]
        xs = [x for x, _y in poly]
        dth = math.radians(best["dtheta_deg"])
        b = best["b"]
        cf = best["c_factor"]
        br0 = best["a"] * math.exp(b * j * dth)
        br1 = best["a"] * math.exp(b * (j + 1) * dth)
        print("   %3d %10.4f %10.4f %8.4f  %8.4f  %8.4f"
              % (j, min(xs), max(xs), max(xs) - min(xs),
                 0.5 * (br0 + br1), cf * 0.5 * (br0 + br1)))

    # ---- the taper and the elastic axis --------------------------------
    b = best["b"]
    taper = 2.0 * math.atan(
        (b * (math.exp(2 * math.pi * b) - 1.0))
        / (math.sqrt(b * b + 1.0) * (math.exp(2 * math.pi * b) + 1.0)))
    cf = best["c_factor"]
    l_vtip = (cf * best["a"] * math.sqrt(b * b + 1.0)) / b
    print()
    print("  the taper angle: %.4f deg" % math.degrees(taper))
    print("  the envelope's slope: %.6f   tan(taper/2) = %.6f"
          % ((best["env_root"] - best["env_tip"]) / best["length"],
             math.tan(taper / 2)))
    print("  l_vtip = %.4f mm" % l_vtip)
    print()
    print("  the elastic axis (the reference's law, elastic_percent):")
    print("     pct    the radius at the tip   at the root   the clearance"
          " at the tip   at the root")
    for pct in (5.0, 10.0, 15.0, 20.0):
        m = math.tan(math.radians(pct / 100.0 * math.degrees(taper) / 2.0))
        r_tip = m * l_vtip
        r_root = m * (best["length"] + l_vtip)
        print("    %4.1f   %18.4f  %12.4f   %17.4f  %12.4f"
              % (pct, r_tip, r_root, best["bore_tip"] - r_tip,
                 best["bore_root"] - r_root))

    data = {
        "unit_count": N, "p": P,
        "dtheta_deg": best["dtheta_deg"], "b": best["b"], "a": best["a"],
        "c_factor": best["c_factor"], "gamma": best["gamma"],
        "length_mm": best["length"],
        "envelope_tip_r_mm": best["env_tip"],
        "envelope_root_r_mm": best["env_root"],
        "bore_tip_r_mm": best["bore_tip"],
        "bore_root_r_mm": best["bore_root"],
        "wall_tip_mm": best["env_tip"] - best["bore_tip"],
        "wall_root_mm": best["env_root"] - best["bore_root"],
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
