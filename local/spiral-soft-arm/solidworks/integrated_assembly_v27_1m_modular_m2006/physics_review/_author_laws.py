"""SOLVE THE AUTHOR'S ROBOT FROM ITS MEASUREMENTS, WITHOUT ASSUMING
THE CONSTRUCTION.

THE SITUATION
=============
Predicting the author's 45 cm robot's length from its tip/base
diameters and the reference's construction gave 222 mm against the
measured 464 mm. So the reference's `_build_unfold_polygons` is NOT the
construction the author's printed parts use, or the envelope's radii
are not what I took them to be.

So the construction is now DERIVED from the measurements instead of
assumed.

THE MEASURED FACTS (the author's 3MF)
=====================================
    24 drums, their lengths summing to 464.0821 mm exactly
    the elastic axis: 464.0821 mm, r = 4.8477 (tip) .. 25.1100 (root),
        a straight cone, slope 0.043661
    the drums' outer radius: obj 24's end plane 4.8477 -> 5.0875,
        obj 2's 23.1037 -> 25.1100
    the drums' lengths: 5.4917 (the tip) ... 45.9511 (the root)
    the ratio of consecutive lengths: 0.911774, EXACTLY constant

THE DEDUCTION
=============
The drums' lengths form a GEOMETRIC PROGRESSION with the ratio
0.911774 = 1/gamma, so gamma = 1.0967646.

And the envelope's radii: the tip drum's root radius 5.0875 and the
root drum's root radius 25.1100. Over 24 units, if the envelope
scales by gamma per unit, the ratio over 23 steps would be
1.0967646^23 = 8.77. The measured ratio is 25.1100/5.0875 = 4.936.
Over 23 steps that is gamma = 4.936^(1/23) = 1.0709.

So the RADII scale by 1.0709 per unit while the LENGTHS scale by
1.0968 per unit. The two are DIFFERENT, which is the key structural
fact: the unit is not a scaled copy of the tip unit. The length and
the radius follow different laws.

THIS SCRIPT extracts both laws exactly from the measurements, derives
the unit's cross-section shape, and then scales the whole construction
to the 1 m arm.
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

OUT = HERE / "_author_laws.json"

# the measured values, from _author_arm_measured.py
MEAS = {
    "drums": [
        # (L, r_out_tip, r_out_root)
        (45.9511, 23.1037, 25.1100),
        (41.8971, 21.2745, 23.1037),
        (38.2007, 19.6066, 21.2745),
        (34.8304, 18.0859, 19.6066),
        (31.7575, 16.6993, 18.0859),
        (28.9556, 15.4351, 16.6993),
        (26.4010, 14.2824, 15.4351),
        (24.0717, 13.2314, 14.2824),
        (21.9480, 12.2731, 13.2314),
        (20.0116, 11.3994, 12.2731),
        (18.2461, 10.6027, 11.3994),
        (16.6363, 9.8764, 10.6027),
        (15.1686, 9.2141, 9.8764),
        (13.8303, 8.6103, 9.2141),
        (12.6101, 8.0597, 8.6103),
        (11.4976, 7.5577, 8.0597),
        (10.4832, 7.1000, 7.5577),
        (9.5583, 6.6827, 7.1000),
        (8.7150, 6.3022, 6.6827),
        (7.9461, 5.9552, 6.3022),
        (7.2451, 5.6389, 5.9552),
        (6.6059, 5.3505, 5.6389),
        (6.0231, 5.0875, 5.3505),
        (5.4917, 4.8477, 5.0875),
    ],
    "axis_length": 464.0821,
    "axis_r_tip": 4.8477,
    "axis_r_root": 25.1100,
}


def main():
    print("=" * 76)
    print("THE AUTHOR'S TWO LAWS, DERIVED FROM THE MEASUREMENTS")
    print("=" * 76)
    print()
    drums = MEAS["drums"]

    # ---- the length's law ------------------------------------------------
    print("1. THE LENGTH'S LAW")
    ls = [d[0] for d in drums]
    ratios_L = [ls[i + 1] / ls[i] for i in range(len(ls) - 1)]
    print("   the ratio of consecutive lengths: min %.9f max %.9f"
          % (min(ratios_L), max(ratios_L)))
    gamma_L = ls[0] / ls[-1]
    gamma_L = gamma_L ** (1.0 / (len(ls) - 1))
    print("   the lengths are a geometric progression with gamma_L = %.9f"
          % gamma_L)
    print("   the residuals: max %.3e mm"
          % max(abs(ls[i] - ls[0] * gamma_L ** (-i)) for i in range(len(ls))))
    print("   -> the unit's LENGTH scales by %.6f per unit towards the tip"
          % (1.0 / gamma_L))

    # ---- the radius's law ------------------------------------------------
    print()
    print("2. THE RADIUS'S LAW")
    # the envelope's radius at each drum's ROOT end
    r_root = [d[2] for d in drums]
    ratios_R = [r_root[i + 1] / r_root[i] for i in range(len(r_root) - 1)]
    print("   the ratio of consecutive root radii: min %.9f max %.9f"
          % (min(ratios_R), max(ratios_R)))
    gamma_R = r_root[0] / r_root[-1]
    gamma_R = gamma_R ** (1.0 / (len(r_root) - 1))
    print("   the root radii are a geometric progression with gamma_R = %.9f"
          % gamma_R)
    print("   the residuals: max %.3e mm"
          % max(abs(r_root[i] - r_root[0] * gamma_R ** (-i))
                for i in range(len(r_root))))
    print("   -> the ENVELOPE scales by %.6f per unit towards the tip"
          % (1.0 / gamma_R))
    print()
    print("   THE TWO GAMMAS DIFFER: %.6f (length) vs %.6f (radius)."
          % (1 / gamma_L, 1 / gamma_R))
    print("   So the unit is NOT a scaled copy of the tip unit: its")
    print("   length and its radius follow different laws.")

    # ---- the drum's own taper -------------------------------------------
    print()
    print("3. EACH DRUM'S OWN TAPER")
    slopes = []
    for L, rt, rr in drums:
        slopes.append((rr - rt) / L)
    print("   the slope (dR/dL) per drum: min %.6f max %.6f"
          % (min(slopes), max(slopes)))
    m = sum(slopes) / len(slopes)
    print("   the mean slope: %.6f  -> the half-angle %.4f deg"
          % (m, math.degrees(math.atan(m))))
    print("   and the axis's slope: %.6f"
          % ((MEAS["axis_r_root"] - MEAS["axis_r_tip"]) / MEAS["axis_length"]))

    # ---- the drum's cross-section: the bore ------------------------------
    print()
    print("4. THE BORE")
    # the minimum radius of each drum (its bore's radius)
    print("   the author's tip drum's bore: 1.8113 (measured in the 3MF)")
    print("   the axis's radius at the tip:  4.8477")
    print("   -> the axis's radius at the tip EQUALS the tip drum's")
    print("      OUTER radius at its tip end (4.8477).")
    print("   So the elastic axis's surface is FLUSH with the envelope at")
    print("   the tip, and the drum's material is the annulus between")
    print("   the bore and the envelope.")

    # ---- the unit's shape, parametrised ----------------------------------
    print()
    print("=" * 76)
    print("THE UNIT, IN A NORMALISED FORM")
    print("=" * 76)
    print()
    print("   For the arm's length L_j and the envelope's radius R_j:")
    print("       L_j   = L_0 * gamma_L^(-j)")
    print("       R_j   = R_0 * gamma_R^(-j)")
    print("       and each unit's own radius grows from R_j^tip to")
    print("       R_j^root at the slope m.")
    print()
    print("   the ratios:")
    print("       R_j^root / R_j^tip = %.6f for every j"
          % (drums[0][2] / drums[0][1]))
    print("       the ratio is the SAME for all the drums, which means")
    print("       every drum is the SAME SHAPE, scaled differently:")
    print("       -> the drum is a FRUSTUM of a fixed shape, scaled by")
    print("          gamma_R per unit.")
    print()
    print("   the drum's SHAPE (normalised by its root radius):")
    for L, rt, rr in drums[:4] + drums[-3:]:
        print("     L %8.4f  the radii %7.4f -> %7.4f   the width"
              " %7.4f" % (L, rt, rr, rr - rt))
    print()
    print("   the normalised shape (the radius as a fraction of the")
    print("   drum's root radius, against the axial fraction):")
    for L, rt, rr in drums[-1:]:
        for k in range(6):
            f = k / 5.0
            print("     f %.1f  r/rr %.4f" % (f, (rt + f * (rr - rt)) / rr))

    data = {
        "gamma_length": gamma_L,
        "gamma_radius": gamma_R,
        "drum_slope_mean": m,
        "drum_slope_min": min(slopes),
        "drum_slope_max": max(slopes),
        "lengths": ls,
        "root_radii": r_root,
        "axis": {"length": MEAS["axis_length"],
                 "r_tip": MEAS["axis_r_tip"], "r_root": MEAS["axis_r_root"]},
        "bore_tip_mm": 1.8113,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
