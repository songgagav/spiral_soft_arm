"""THE DECISIVE TEST: does the reference's construction predict the
author's robot's LENGTH from its tip/base diameters alone?

WHY THIS IS THE TEST THAT MATTERS
==================================
Everything so far has been circular: the length was fitted, so it
always matched. This script breaks the circle.

For the author's robot we know, MEASURED from the 3MF:
    the tip's envelope radius  = 4.8477 mm
    the root's envelope radius = 25.1100 mm
    the length                 = 464.0821 mm
    the unit count             = 24

And the construction gives, for a given dTheta:
    b  = ln(root_env / tip_env) / (n * dTheta)      (the ratio)
    a  = tip_env / c_factor(b)                      (the scale)
    L  = the reference's layout length               (PREDICTED)

So with ONE free parameter (dTheta), the length is a PREDICTION. If
the construction is right, there is a dTheta that makes the prediction
equal 464.0821 mm - and it should land on a round number, because the
reference's UI takes dTheta as an integer degree.

Then the same test is applied to the 1 m arm:
    the tip's envelope = 2.5, the root's = 60, n = 42, L = 1000
and the dTheta that satisfies it is the answer.

THE MEASURED AUTHOR'S ROBOT IS THE VALIDATION. THE 1 m ARM IS THE
SOLVE.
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

OUT = HERE / "_v29_decisive.json"
P = 0.5


def c_factor(b):
    return (1.0 - P) + P * math.exp(2.0 * math.pi * b)


def predict(n, tip_env, root_env, dtheta_deg):
    """The layout's length, predicted from the envelope's two radii."""
    dth = math.radians(dtheta_deg)
    b = math.log(root_env / tip_env) / (n * dth)
    cf = c_factor(b)
    a = tip_env / cf
    turns = 1.0 + n * dtheta_deg / 360.0
    tv, rv, rcv, up, um, uc = _build_polar_units(a, b, dtheta_deg, turns, P)
    if uc != n:
        return None
    prim, _mir = _build_unfold_polygons(a, b, dtheta_deg, P, turns, uc)
    if not prim:
        return None
    length = max(x for x, _y in prim[-1])
    return {"b": b, "c_factor": cf, "a": a, "length": length,
            "gamma": math.exp(b * dth), "prim": prim,
            "spiral_r": rv, "central_r": rcv}


def find_dtheta(n, tip_env, root_env, target_len):
    """The dTheta whose predicted length is the target."""
    best = None
    for i in range(1, 4400):
        d = 1.0 + 0.01 * i
        r = predict(n, tip_env, root_env, d)
        if r is None:
            continue
        err = abs(r["length"] - target_len)
        if best is None or err < best["err"]:
            best = dict(r, dtheta_deg=d, err=err)
    return best


def main():
    print("=" * 76)
    print("THE DECISIVE TEST")
    print("=" * 76)
    print()

    # ---------------- the author's robot, as a validation ---------------
    print("VALIDATION: the author's 45 cm robot, measured from the 3MF")
    print("  the tip's envelope  = 4.8477 mm")
    print("  the root's envelope = 25.1100 mm")
    print("  the length          = 464.0821 mm")
    print("  the units           = 24")
    print()
    print("  the predicted length vs dTheta:")
    print("     dTheta      b         a        the predicted length"
          "     the error")
    for d in (24.0, 26.0, 28.0, 30.0, 32.0, 34.0, 36.0, 40.0):
        r = predict(24, 4.8477, 25.1100, d)
        if r is None:
            print("   %7.2f  (rejected)" % d)
            continue
        print("   %7.2f  %.6f  %8.4f  %16.3f  %10.4f"
              % (d, r["b"], r["a"], r["length"], r["length"] - 464.0821))
    bestA = find_dtheta(24, 4.8477, 25.1100, 464.0821)
    print()
    if bestA:
        print("  the best dTheta: %.4f deg" % bestA["dtheta_deg"])
        print("     b     = %.8f" % bestA["b"])
        print("     a     = %.6f mm" % bestA["a"])
        print("     gamma = %.8f" % bestA["gamma"])
        print("     the predicted length = %.4f mm (the measured 464.0821,"
              " the error %.5f mm)" % (bestA["length"], bestA["length"] - 464.0821))
        print()
        print("  -> THE CONSTRUCTION IS VALIDATED if the error is small")
        print("     and dTheta lands near an integer degree.")
    else:
        print("  NO dTheta PREDICTS 464.0821 mm")

    # ---------------- the 1 m arm ---------------------------------------
    print()
    print("=" * 76)
    print("THE 1 m ARM: 42 units, 1000 mm, the tip's envelope 2.5 mm,"
          " the root's 60 mm")
    print("=" * 76)
    print()
    print("     dTheta      b         a        the predicted length"
          "     the error")
    for d in (30.0, 35.0, 40.0, 45.0, 50.0, 55.0, 60.0, 70.0, 80.0):
        r = predict(42, 2.5, 60.0, d)
        if r is None:
            print("   %7.2f  (rejected)" % d)
            continue
        print("   %7.2f  %.6f  %8.4f  %16.3f  %10.4f"
              % (d, r["b"], r["a"], r["length"], r["length"] - 1000.0))
    best1 = find_dtheta(42, 2.5, 60.0, 1000.0)
    print()
    if best1:
        print("  the solution: dTheta = %.4f deg" % best1["dtheta_deg"])
        print("     b     = %.8f" % best1["b"])
        print("     a     = %.6f mm" % best1["a"])
        print("     gamma = %.8f" % best1["gamma"])
        print("     the length = %.4f mm (the target 1000, the error %.4f mm)"
              % (best1["length"], best1["length"] - 1000.0))
        print("     c_factor = %.6f" % best1["c_factor"])
        print("     the bore: %.4f (tip) .. %.4f (root)"
              % (best1["a"],
                 best1["a"] * math.exp(best1["b"] * 42
                                       * math.radians(best1["dtheta_deg"]))))
        print("     the wall: %.4f (tip) .. %.4f (root)"
              % (best1["a"] * (best1["c_factor"] - 1),
                 best1["a"] * math.exp(best1["b"] * 42
                                       * math.radians(best1["dtheta_deg"]))
                 * (best1["c_factor"] - 1)))
        print()
        print("     the units:")
        dth = math.radians(best1["dtheta_deg"])
        b = best1["b"]
        for j in (0, 1, 5, 20, 40, 41):
            poly = best1["prim"][j]
            xs = [x for x, _y in poly]
            print("      j %3d  x %10.4f..%10.4f  L %8.4f"
                  % (j, min(xs), max(xs), max(xs) - min(xs)))
    else:
        print("  NO dTheta PREDICTS 1000 mm")

    data = {
        "author_validation": None if not bestA else {
            "dtheta_deg": bestA["dtheta_deg"], "b": bestA["b"],
            "a": bestA["a"], "gamma": bestA["gamma"],
            "predicted_length_mm": bestA["length"],
            "measured_length_mm": 464.0821,
            "error_mm": bestA["length"] - 464.0821},
        "solved_1m": None if not best1 else {
            "dtheta_deg": best1["dtheta_deg"], "b": best1["b"],
            "a": best1["a"], "gamma": best1["gamma"],
            "c_factor": best1["c_factor"],
            "length_mm": best1["length"]},
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
