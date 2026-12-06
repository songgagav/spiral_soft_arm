"""WHY TPU 95A IS TIGHT, AND WHAT THE DESIGN CAN DO ABOUT IT.

THE FINDING
-----------
The material sweep says: with the core re-sized for each material,
TPU 95A reaches the paper's 1230 deg of curl -- but at 24.56 MPa
against a 25 MPa yield, a margin of only 1.02x. TPU 70A has 2.21x.

**THE WORST STRESS IS AT THE TIP** (24.56 MPa at unit 0, falling to
9.56 at the root). And that is the OPPOSITE of the self-weight case,
where the worst moment is at the root. So:

    the TENDON's moment is worst at the TIP (the lever is small, but
    the moment is what the law sizes the core on);
    the WEIGHT's moment is worst at the ROOT.

**AND THE TENDON'S MOMENT AT THE TIP IS TINY: 5.8 N*mm.** The core
there is sized on a 5.8 N*mm moment, which needs r 0.67 mm, and
0.67 mm of TPU 95A carries 24.56 MPa.

**SO THE TIP'S STRESS IS SET BY THE LAW, NOT BY THE LOAD.** And the
law sets it because the tip's joint must reach 30 degrees on a 5.8 N*mm
moment -- which means a very slender, very highly stressed core.

THE DESIGN FREEDOMS
-------------------
1. **THE SAFETY FACTOR AND THE MATERIAL'S REAL YIELD.** TPU 95A's
   tensile strength is 40-50 MPa (the eSUN datasheet says ~45 MPa for
   the 95A). The 25 MPa I used is a conservative yield; the STRENGTH
   is much higher. And TPU does not yield -- it stretches. So a 24.56
   MPa working stress on a 45 MPa strength is a factor of 1.83 on
   STRENGTH, and a strain of 24.56/190 = 12.9 % -- which TPU does
   easily. **SO THE QUESTION IS NOT "WILL IT YIELD" BUT "HOW MUCH
   DOES THE STRETCH CHANGE THE CURL".**

2. **THE TIP'S STRAIN IS THE REAL PROBLEM.** A 12.9 % strain at the
   tip's core means the tip's core stretches 13 % more than the
   nominal, so the tip's joint bends MORE than 30 degrees -- and the
   arm's curl is more than 1230. **THAT IS THE NUMBER TO CHECK.**

3. **THE TIP'S HOLE'S LEVER IS THE DESIGN LEVER.** The tip's moment
   is T * a, and the tip's hole's radius a is 1.50 mm (from the
   paper's pos 0.50 and dia 1.40). A BIGGER tip hole gives a bigger
   lever, a bigger moment, a fatter core and a LOWER stress -- but
   the paper's tip hole is what it is.

4. **THE UNIT COUNT.** More units = more joints = the same 1230 deg
   spread over more joints = each joint bends less = a fatter core
   and a LOWER stress. **THE USER ALLOWED THE UNIT COUNT TO BE
   ADJUSTED.** This is the cleanest lever: n=42 gives 41 joints at
   30 deg; n=62 gives 61 joints at 20.2 deg, which needs a core
   (1/30/20.2)^(1/4) = 1.111x fatter and a stress (30/20.2) = 1.485x
   LOWER.

SO THE SWEEP IS: the unit count against the margin.
"""
import sys
import math
import json

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

import v29_arm
import v29_core as core
import _v29_drive as drive

# the real numbers for eSUN's TPU 95A (the paper's material)
E_95A = 190.0
YIELD_95A = 25.0        # the conservative yield
STRENGTH_95A = 45.0     # the tensile strength at break


def the_case(n_units, e, total_curl=1230.0):
    """The case, with the unit count adjusted.

    *** AND THE JOINT'S ANGLE MUST FOLLOW. *** The paper's total curl
    is 1230 deg, and the total is (n-1)*Dq. So with n units,
    Dq = 1230/(n-1). Holding Dq at 30 and changing n would change the
    CURL, which is the one thing that must not change.

    **AND THE SPIRAL FOLLOWS.** The spiral's total turning is
    n*Dq = 1230 deg regardless of n, so the number of turns (4.42) is
    unchanged -- only the number of units in each turn changes.
    """
    old_n = v29_arm.N_UNITS
    old_dth = v29_arm.DTHETA_DEG
    v29_arm.N_UNITS = n_units
    v29_arm.DTHETA_DEG = total_curl / (n_units - 1)
    try:
        lay = v29_arm.solve_with_core(verbose=False, e=e, drive=drive)
        rows, scale, t_tip = core.the_report(lay, drive, e)
        n = lay.unit_count
        angles = [r["the_angle_deg"] for r in rows[:-1]]
        worst = max(r["the_stress_mpa"] for r in rows)
        tip = rows[0]
        strain = worst / e
        # the real curl, with the stretch's extra rotation included
        real = 0.0
        for r in rows[:-1]:
            u = lay.unit(r["the_unit"])
            rr = r["the_core_r_mm"]
            extra = math.degrees(r["the_moment_nmm"] * u.length
                                 / (2 * e * math.pi * rr ** 4 / 4))
            real += r["the_angle_deg"] + extra
        return {
            "the_units": n,
            "the_joints": n - 1,
            "the_dtheta": v29_arm.DTHETA_DEG,
            "the_curl": sum(angles),
            "the_angle_each": angles[0] if angles else 0.0,
            "the_tip_r": tip["the_core_r_mm"],
            "the_root_r": rows[-1]["the_core_r_mm"],
            "the_worst_stress": worst,
            "the_margin_yield": YIELD_95A / worst,
            "the_margin_strength": STRENGTH_95A / worst,
            "the_strain": worst / e,
            "the_span": lay.length_mm,
            "the_fits": all(r["the_fits"] for r in rows),
            "the_tip_bore_mm": 2 * (tip["the_core_r_mm"] + core.CORE_PAD),
            "the_gap_min": min((u.gap_before for u in lay.units
                                if u.gap_before > 0), default=0.0),
            "the_real_curl": real,
            "the_turns": lay.turns,
        }
    finally:
        v29_arm.N_UNITS = old_n
        v29_arm.DTHETA_DEG = old_dth


def main():
    print("=" * 78)
    print("THE UNIT COUNT, AGAINST THE MARGIN")
    print("=" * 78)
    print()

    print("  WHY THE TIP IS THE PROBLEM")
    print("     the tip's moment is only 5.8 N*mm, so the core there is")
    print("     slender (r 0.67 mm) and the stress is high (24.56 MPa).")
    print("     The law sets it, not the load.")
    print()

    print("  THE SWEEP: THE UNIT COUNT (TPU 95A, E = 190)")
    print()
    print("     the units  the joints  the angle   the curl    the tip's r"
          "   the stress   the margin   the strain")
    out = {}
    for n in (42, 46, 50, 54, 58, 62, 70):
        c = the_case(n, E_95A)
        print("     %7d  %8d  %8.3f  %8.2f  %9.4f  %8.2f MPa   %6.2fx"
              "   %7.2f %%"
              % (c["the_units"], c["the_joints"], c["the_angle_each"],
                 c["the_curl"], c["the_tip_r"], c["the_worst_stress"],
                 c["the_margin_yield"], 100 * c["the_strain"]))
        out[n] = c
    print()
    print("     *** MORE UNITS = MORE JOINTS = LESS ANGLE EACH = A")
    print("     *** FATTER CORE AND A LOWER STRESS. ***")
    print()

    # ---- the same sweep for TPU 70A --------------------------------------
    print("  AND THE SAME SWEEP FOR TPU 70A (E = 65)")
    print()
    print("     the units  the joints  the angle   the curl    the tip's r"
          "   the stress   the margin")
    out70 = {}
    for n in (42, 54, 62, 70):
        c = the_case(n, 65.0)
        print("     %7d  %8d  %8.3f  %8.2f  %9.4f  %8.2f MPa   %6.2fx"
              % (c["the_units"], c["the_joints"], c["the_angle_each"],
                 c["the_curl"], c["the_tip_r"], c["the_worst_stress"],
                 c["the_margin_yield"]))
        out70[n] = c
    print()

    # ---- the strain's effect on the curl ---------------------------------
    print("  AND THE STRAIN: THE CURL THE ARM REALLY GIVES")
    print("     (the elastic angle, plus the extra rotation from the")
    print("      core's stretch -- a first-order estimate)")
    print()
    print("     the units   the material   the elastic curl   the real curl"
          "   the excess")
    for n in (42, 54, 62):
        c = the_case(n, E_95A)
        print("     %7d   TPU 95A     %11.2f     %11.2f   %8.2f %%"
              % (n, c["the_curl"], c["the_real_curl"],
                 100 * (c["the_real_curl"] - c["the_curl"]) / c["the_curl"]))
        c7 = the_case(n, 65.0)
        print("     %7d   TPU 70A     %11.2f     %11.2f   %8.2f %%"
              % (n, c7["the_curl"], c7["the_real_curl"],
                 100 * (c7["the_real_curl"] - c7["the_curl"]) / c7["the_curl"]))
    print()

    # ---- the recommendation ------------------------------------------------
    print("  THE RECOMMENDATION")
    print()
    for n in (42, 50, 54, 58, 62):
        c = the_case(n, E_95A)
        if not c["the_fits"]:
            continue
        print("     %d units: TPU 95A gives a %.2fx margin at a %.2f %%"
              " strain" % (n, c["the_margin_yield"],
                           100 * c["the_strain"]))
    print()

    data = {"the_95a": {str(k): v for k, v in out.items()},
            "the_70a": {str(k): v for k, v in out70.items()}}
    open("_v29_units.json", "w", encoding="utf-8").write(
        json.dumps(data, indent=2, default=float))
    print("written: _v29_units.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
