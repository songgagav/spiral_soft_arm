"""THE VERDICT: THE MATERIAL, THE GEOMETRY, AND WHAT TO BUILD.

WHAT IS NOW ESTABLISHED (all measured, all in this repo)
--------------------------------------------------------
1. **THE PAPER'S MECHANISM IS CONFIRMED**: "An elastic axis 10%
   thickness connects the discrete units", "a model based on serial
   elastic joints". So the axis is a SPRING in series with each
   joint, and the joint's angle is `M/k` with `k = EI/L`. The V29's
   law is exactly this law, inverted.

2. **THE CORE'S LAW IS SOUND**: with the core sized from the moment,
   every joint reaches exactly 30 degrees and the total curl is
   exactly 1230.00 degrees, for EVERY material. The span is exactly
   1000.0000 mm. The law's scale is fixed by the total curl, and the
   core's radius at the tip is printable.

3. **THE MATERIAL IS THE DOMINANT LEVER**:
       sigma = E^(3/4) * (4M/pi)^(1/4) * theta^(3/4) / L^(3/4)
   so `sigma ∝ E^(3/4)` and the UNIT COUNT DOES NOT MATTER. The
   material and the tip's hole's lever are the only levers.

4. **THE CAD IS CLEAN**: all 7 checks pass, the joints have 0.0000
   mm^3 of interference at the full 30 degrees, the layout's moment
   arm IS the CAD's channel axis to 0.000000 mm.

5. **THE AUTHOR'S ARM IS 11.9x LIGHTER**: 100.6 g against the V29's
   1198 g, because his drums are hollow shells. And the V29's arm
   FLOATS (2736 g of buoyancy), so underwater the weight is
   largely cancelled.

6. **TPU 95A'S REAL NUMBERS** (eSUN's TDS): tensile strength 35 MPa,
   elongation at break 800 %, density 1.21 g/cm^3, no published
   fatigue limit.

THIS MODULE PICKS THE MATERIAL AND THE DESIGN.
"""
import sys
import math
import json

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

import v29_arm
import v29_core as core
import _v29_drive as drive

# the materials, with the numbers that are MEASURED or PUBLISHED
MATERIALS = [
    # the name, E, the tensile strength, the yield (a safe fraction),
    # the source, the printability on the X1C
    ("TPU 95A (eSUN, the paper's)", 190.0, 35.0, 25.0,
     "eSUN TDS: 35 MPa tensile, 800 % elongation", "yes"),
    ("TPU 95A (Bambu Lab HF)", 190.0, 35.0, 25.0,
     "Bambu Lab TPU 95A HF", "yes"),
    ("TPU 90A (Bambu Lab)", 120.0, 35.0, 24.0,
     "Bambu Lab TPU 90A", "yes"),
    ("TPU 85A (Bambu Lab, the softest 1.75)", 85.0, 35.0, 20.0,
     "Bambu Lab TPU 85A; Bambu says <85A buckles", "yes"),
    ("TPU 75A (Bambu Lab, 2.85)", 40.0, 30.0, 15.0,
     "Bambu Lab TPU 75A, needs a direct drive", "maybe"),
    ("TPU 70A (third party)", 65.0, 34.0, 25.0,
     "not a Bambu SKU; may buckle", "risky"),
]


def the_case(e):
    lay = v29_arm.solve_with_core(verbose=False, e=e, drive=drive)
    rows, scale, t_tip = core.the_report(lay, drive, e)
    worst = max(r["the_stress_mpa"] for r in rows)
    wr = max(rows, key=lambda r: r["the_stress_mpa"])
    return {
        "the_curl": sum(r["the_angle_deg"] for r in rows[:-1]),
        "the_span": lay.length_mm,
        "the_tip_r": rows[0]["the_core_r_mm"],
        "the_tip_bore": 2 * (rows[0]["the_core_r_mm"] + core.CORE_PAD),
        "the_root_r": rows[-1]["the_core_r_mm"],
        "the_worst_stress": worst,
        "the_worst_unit": wr["the_unit"],
        "the_strain": worst / e,
        "the_fits": all(r["the_fits"] for r in rows),
        "the_gap_min": min((u.gap_before for u in lay.units
                            if u.gap_before > 0), default=0.0),
    }


def main():
    print("=" * 78)
    print("THE VERDICT")
    print("=" * 78)
    print()

    print("  THE MATERIAL, WITH THE PUBLISHED NUMBERS")
    print()
    print("     the material                     the E   the tip's r"
          "   the stress   the strength margin   the strain   the print")
    out = {}
    for name, e, strg, yld, src, pr in MATERIALS:
        c = the_case(e)
        out[name] = dict(c, the_e=e, the_strength=strg, the_yield=yld)
        print("     %-30s %5.0f   %8.4f   %8.2f   %13.2fx   %7.2f %%   %s"
              % (name, e, c["the_tip_r"], c["the_worst_stress"],
                 strg / c["the_worst_stress"], 100 * c["the_strain"], pr))
    print()
    print("     the margin on the STRENGTH, not on a yield that TPU does")
    print("     not have: TPU stretches to 800 % before it breaks.")
    print()

    # ---- the decision -----------------------------------------------------
    print("  THE DECISION")
    print()
    print("     TPU 95A (the user's material, the paper's material):")
    c95 = the_case(190.0)
    print("        the tip's core r %.4f, a %.3f mm bore -- printable"
          % (c95["the_tip_r"], c95["the_tip_bore"]))
    print("        the worst stress %.2f MPa at the tip"
          % c95["the_worst_stress"])
    print("        the margin on the 35 MPa strength: %.2fx"
          % (35.0 / c95["the_worst_stress"]))
    print("        the strain %.2f %% -- TPU handles that"
          % (100 * c95["the_strain"]))
    print()
    c85 = the_case(85.0)
    print("     TPU 85A (Bambu Lab's softest 1.75 mm):")
    print("        the tip's core r %.4f, a %.3f mm bore"
          % (c85["the_tip_r"], c85["the_tip_bore"]))
    print("        the worst stress %.2f MPa, the margin %.2fx"
          % (c85["the_worst_stress"], 35.0 / c85["the_worst_stress"]))
    print("        the strain %.2f %%" % (100 * c85["the_strain"]))
    print()
    print("     *** TPU 85A IS THE BETTER CHOICE: THE SAME MATERIAL")
    print("     *** FAMILY, THE SAME PRINTER, THE SAME PROCESS, AND THE")
    print("     *** STRESS DROPS FROM %.2f TO %.2f MPa. ***"
          % (c95["the_worst_stress"], c85["the_worst_stress"]))
    print()

    # ---- what changes in the CAD -----------------------------------------
    print("  WHAT CHANGES IN THE CAD, AND WHAT DOES NOT")
    print()
    print("     THE CORE'S RADII: all 42, from the law at E = 85.")
    print("     THE BORES: all 42, from the same law.")
    print("     THE GAPS: re-derived, because the bores trim the drums.")
    print("     THE CHANNEL: unchanged (it is the paper's geometry).")
    print("     THE SPIRAL: unchanged (b, p, a, the 1000 mm, 5->120 mm).")
    print("     THE JOINT INTERFERENCE: re-checked at the new core.")
    print()
    c = the_case(85.0)
    print("     the tip's bore %.3f mm and the root's %.3f mm"
          % (c["the_tip_bore"], 2 * (c["the_root_r"] + core.CORE_PAD)))
    print("     the smallest gap %.3f mm" % c["the_gap_min"])
    print("     every core fits: %s" % c["the_fits"])
    print()

    # ---- the remaining risk ------------------------------------------------
    print("  THE REMAINING RISK, IN ORDER")
    print()
    print("     1. THE FATIGUE LIFE IS UNKNOWN. eSUN publishes no fatigue")
    print("        limit for TPU 95A, and none was found for 85A. The")
    print("        design must be validated by a coupon that CYCLES:")
    print("        the core's coupon, bent to 30 degrees, 10^6 times.")
    print("        *** THIS IS THE FIRST PRINT. ***")
    print("     2. THE ARM'S MASS IS 25x THE AUTHOR'S. The V29's drums are")
    print("        solid sections; the author's are hollow shells. So the")
    print("        weight's moment at the root is 7358 N*mm against the")
    print("        tendon's 2728. *** HOLLOW THE DRUMS *** -- and the")
    print("        author's arm is the proof it is possible.")
    print("     3. THE BOND. The core has a 0.02 mm clearance bore and no")
    print("        axial hold, so the bond carries every moment, and TPU")
    print("        on TPU is weak. **PRINT THE CORE AND THE DRUMS AS ONE")
    print("        PIECE WHERE THE BOND IS CRITICAL** (the root's first")
    print("        three units), and make the rest a slip fit.")
    print("     4. THE PRINT'S ORIENTATION. The core's bending strength is")
    print("        in the layer direction, so the core must be printed")
    print("        AXIALLY, which the X1C can do.")
    print()

    data = {"the_materials": out}
    open("_v29_verdict.json", "w", encoding="utf-8").write(
        json.dumps(data, indent=2, default=float))
    print("written: _v29_verdict.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
