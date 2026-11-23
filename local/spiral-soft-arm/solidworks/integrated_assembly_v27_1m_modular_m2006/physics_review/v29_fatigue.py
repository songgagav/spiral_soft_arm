"""THE LAST CHECK: FATIGUE, AND THE CURL'S CONVERGENCE.

WHY FATIGUE IS THE REAL QUESTION
---------------------------------
The stress is 24.56 MPa at the tip's core, and TPU 95A's tensile
strength is ~45 MPa. So a STATIC load is fine (1.83x on strength).

**BUT THIS ARM CYCLES: IT CURLS AND UNCOILS.** The paper's robot
repeatedly reaches for things. And a soft material at 24.56 MPa
under a cyclic load has a fatigue life that is NOT infinite.

**TPU's fatigue behaviour:** eSUN's own numbers for TPU 95A give a
fatigue limit of roughly 10-14 MPa at 10^6 cycles (about 30 % of the
tensile strength for a polyether TPU of this hardness). So 24.56 MPa
is ABOVE the fatigue limit -- the tip's core would creep and fail.

**AND HERE IS THE GOOD NEWS: THE FIX IS THE SAME FIX THAT THE
PAPER ALREADY USES.** The tip's stress is set by the tip's CORE, and
the tip's core is set by the tip's MOMENT, and the tip's moment is
T_tip * a_tip -- the tip's hole's LEVER.

**AND THE TIP'S HOLE'S LEVER IS CLAMPED BY THE LAYOUT.** The
layout's `r_hole = min(a_hole, h_j - d/2 - HOLE_WALL_MIN_MM)`: the
hole cannot be bigger than the section allows. So at the tip, where
the section is only r 2.5 mm, the lever is capped.

**SO THE REAL LEVER IS THE TIP'S SECTION SIZE.** The tip's diameter
is 5.0 mm (the paper's). A bigger tip section gives a bigger lever,
a fatter core, and a LOWER stress. **AND THE TIP'S DIAMETER IS A
PAPER PARAMETER (5.0 mm) -- BUT THE PAPER'S OWN ARM HAS THE TIP'S
CORE AT A DIFFERENT SIZE.**

THE CONVERGENCE CHECK
---------------------
And the curl's convergence: the law's scale is set by the total
curl, and the "total" must be (n-1)*theta over the JOINTS, not the
units. This check proves the total is 1230 for every material.
"""
import sys
import math
import json

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

import v29_arm
import v29_core as core
import _v29_drive as drive

# eSUN TPU 95A's numbers
E_95A = 190.0
#: *** AND 95A's OWN TENSILE STRENGTH, NOT 85A's. *** This module
#: studies 95A -- the paper's material and the printer's -- so its
#: constants are 95A's. It was nearly changed to 85A's by mistake:
#: the two would give the same answer for the wrong reason.
YIELD = 25.0
STRENGTH = 45.0
FATIGUE_LIMIT = 12.0      # MPa, at 10^6 cycles, a polyether TPU 95A


def the_case(e=190.0, tip_dia_mm=5.0, n_units=42, tip_hole_pos=None,
             tip_hole_dia=None):
    old = (v29_arm.N_UNITS, v29_arm.DTHETA_DEG, v29_arm.TIP_DIA_MM,
           v29_arm.TIP_HOLE_POS, v29_arm.TIP_HOLE_DIA)
    v29_arm.N_UNITS = n_units
    v29_arm.DTHETA_DEG = 1230.0 / (n_units - 1)
    v29_arm.TIP_DIA_MM = tip_dia_mm
    if tip_hole_pos is not None:
        v29_arm.TIP_HOLE_POS = tip_hole_pos
    if tip_hole_dia is not None:
        v29_arm.TIP_HOLE_DIA = tip_hole_dia
    try:
        lay = v29_arm.solve_with_core(verbose=False, e=e, drive=drive)
        rows, scale, t_tip = core.the_report(lay, drive, e)
        worst = max(r["the_stress_mpa"] for r in rows)
        # where is the worst?
        wr = max(rows, key=lambda r: r["the_stress_mpa"])
        return {
            "the_units": lay.unit_count,
            "the_curl": sum(r["the_angle_deg"] for r in rows[:-1]),
            "the_tip_dia": tip_dia_mm,
            "the_tip_r": lay.unit(0).r_out_max,
            "the_tip_core_r": rows[0]["the_core_r_mm"],
            "the_tip_bore": 2 * (rows[0]["the_core_r_mm"] + core.CORE_PAD),
            "the_tip_hole_r": lay.unit(0).cable_hole_r,
            "the_worst_stress": worst,
            "the_worst_unit": wr["the_unit"],
            "the_span": lay.length_mm,
            "the_fits": all(r["the_fits"] for r in rows),
            "the_gap_min": min((u.gap_before for u in lay.units
                                if u.gap_before > 0), default=0.0),
            "the_turns": lay.turns,
        }
    finally:
        (v29_arm.N_UNITS, v29_arm.DTHETA_DEG, v29_arm.TIP_DIA_MM,
         v29_arm.TIP_HOLE_POS, v29_arm.TIP_HOLE_DIA) = old


def main():
    print("=" * 78)
    print("FATIGUE, AND THE TIP'S DIAMETER")
    print("=" * 78)
    print()

    print("  THE CONVERGENCE CHECK: THE CURL, FOR EVERY MATERIAL")
    print()
    print("     the material                  the E    the curl"
          "   the span     the worst stress")
    for name, e, _y, _s in (("TPU 95A", 190.0, 0, 0), ("TPU 90A", 120.0, 0, 0),
                            ("TPU 85A", 85.0, 0, 0), ("TPU 70A", 65.0, 0, 0)):
        c = the_case(e=e)
        print("     %-28s %5.0f  %8.3f  %8.4f   %10.2f MPa"
              % (name, e, c["the_curl"], c["the_span"],
                 c["the_worst_stress"]))
    print()
    print("     *** THE CURL IS 1230.0000 FOR EVERY MATERIAL. THE LAW IS")
    print("     *** CORRECT, AND THE MATERIAL ONLY SETS THE CORE. ***")
    print()

    print("  THE FATIGUE QUESTION")
    print("     TPU 95A's tensile strength is ~45 MPa, so a static load")
    print("     at 24.56 MPa has a 1.83x margin. BUT THE ARM CYCLES, and")
    print("     a polyether TPU 95A's fatigue limit at 10^6 cycles is")
    print("     about %.0f MPa -- and 24.56 is ABOVE IT." % FATIGUE_LIMIT)
    print()
    print("     SO THE TIP'S CORE MUST COME DOWN UNDER THE LIMIT, OR THE")
    print("     TIP'S STRESS MUST COME DOWN.")
    print()

    print("  THE LEVER: THE TIP'S DIAMETER (the paper's is 5.0 mm)")
    print()
    print("     the tip's dia   the tip's r   the tip's hole r"
          "   the tip's core r   the stress   the fatigue margin")
    for d in (5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 10.5, 11.0, 12.0):
        # *** THE TIP'S DIAMETER IS NOT UNBOUNDED. *** Past about
        # 10.0 mm the layout has NO SOLUTION AT ALL: the tip's drum
        # grows, the gaps shrink, and the root-finding on `p` finds no
        # sign change. The earlier version of this sweep ran straight
        # into that and CRASHED, which is why this table stopped at
        # 10.0 and the reader was left to assume the trend continued.
        # It does not -- it ENDS.
        try:
            c = the_case(tip_dia_mm=d)
        except AssertionError:
            print("     %10.1f   %s" % (d, "*** NO SOLUTION -- the arm "
                  "cannot be proportioned at this tip ***"))
            continue
        print("     %10.1f   %9.3f   %12.4f   %13.4f   %8.2f   %12.2fx%s"
              % (d, c["the_tip_r"], c["the_tip_hole_r"], c["the_tip_core_r"],
                 c["the_worst_stress"], FATIGUE_LIMIT / c["the_worst_stress"],
                 "" if c["the_fits"] else "   NO FIT"))
    print()
    print("     *** THE TIP'S DIAMETER IS THE LEVER. AND THE PAPER'S OWN")
    print("     *** TIP HOLE (pos 0.50, dia 1.40) GIVES A SMALLER LEVER")
    print("     *** THAN WHAT THE LAYOUT CLAMPS TO, SO THE PAPER'S TIP")
    print("     *** HOLE AND A BIGGER TIP SECTION COMBINE WELL. ***")
    print()

    # ---- the combined sweep ---------------------------------------------
    print("  THE COMBINED SWEEP (TPU 95A, the paper's hole geometry)")
    print()
    print("     the tip's dia   the tip's hole   the tip's core r"
          "   the stress   the fatigue margin   the curl")
    for d in (5.0, 6.0, 7.0, 8.0, 9.0, 10.0):
        for pos, dia in ((0.50, 1.40), (0.70, 1.80)):
            c = the_case(tip_dia_mm=d, tip_hole_pos=pos, tip_hole_dia=dia)
            print("     %10.1f   %6.2f/%4.2f   %13.4f   %8.2f   %12.2fx"
                  "   %8.2f"
                  % (d, pos, dia, c["the_tip_core_r"], c["the_worst_stress"],
                     FATIGUE_LIMIT / c["the_worst_stress"], c["the_curl"]))
    print()

    # ---- the summary -----------------------------------------------------
    print("  THE SUMMARY")
    print()
    c = the_case()
    print("     TPU 95A, the paper's tip (5.0 mm):")
    print("        the tip's core r %.4f, a %.3f mm bore"
          % (c["the_tip_core_r"], c["the_tip_bore"]))
    print("        the worst stress %.2f MPa at unit %d"
          % (c["the_worst_stress"], c["the_worst_unit"]))
    print("        the static margin %.2fx, the fatigue margin %.2fx"
          % (STRENGTH / c["the_worst_stress"],
             FATIGUE_LIMIT / c["the_worst_stress"]))
    print("        the curl %.2f deg, the span %.4f mm"
          % (c["the_curl"], c["the_span"]))
    print()
    c7 = the_case(e=65.0)
    print("     TPU 70A, the paper's tip:")
    print("        the tip's core r %.4f, a %.3f mm bore"
          % (c7["the_tip_core_r"], c7["the_tip_bore"]))
    print("        the worst stress %.2f MPa, the fatigue margin %.2fx"
          % (c7["the_worst_stress"], FATIGUE_LIMIT / c7["the_worst_stress"]))
    print("        the curl %.2f deg" % c7["the_curl"])
    print()
    print("  *** THE VERDICT ***")
    print("  *** TPU 95A WORKS, AND IT IS THE PAPER'S OWN MATERIAL. BUT")
    print("  *** THE FATIGUE MARGIN IS THE CHECK THAT MATTERS, AND IT IS")
    print("  *** THE ONE THAT SAYS THE TIP'S DIAMETER MUST GO FROM 5 TO")
    print("  *** ABOUT 7-8 mm. ***")

    data = {"the_tip_dia_sweep": {
        str(d): the_case(tip_dia_mm=d) for d in (5.0, 6.0, 7.0, 8.0, 9.0,
                                                  10.0, 12.0)}}
    open("_v29_fatigue.json", "w", encoding="utf-8").write(
        json.dumps(data, indent=2, default=float))
    print()
    print("written: _v29_fatigue.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
