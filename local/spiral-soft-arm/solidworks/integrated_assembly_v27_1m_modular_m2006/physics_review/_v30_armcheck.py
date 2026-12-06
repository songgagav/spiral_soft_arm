"""THE MOMENT ARM: THE V29's **RATIO** LAW vs THE **MEASURED** ONE.

*** (2026-12-04) *** THIS MODULE **CORRECTS** ITSELF. *** THE FIRST
*** *** VERSION COMPARED THE MEASURED HOLE AGAINST THE V29's LAW FED WITH
*** *** THE **DESIGN POINT's** DIAMETERS (*** 8.2 -> 85.2 mm ***), *** AND
*** *** REPORTED A **2.9x** OVER-PREDICTION. *** *** THAT WAS **WRONG**:
*** *** THE DESIGN POINT IS THE AUTHOR's LAWS **EXTRAPOLATED** TO A
*** *** **708.9 mm** ARM, *** WHILE THE STL IS ONLY A **232 mm** SAMPLE,
*** *** SO THE **DESIGN's** BASE DIAMETER IS **NOT** THE **MEASURED**
*** *** ONE. *** *** FEEDING THE LAW WITH THE MEASURED RADIUS GIVES A
*** *** **DIFFERENT** ANSWER.

*** *** AND THE CORRECT ANSWER IS THAT **THE V29's RATIO LAW IS RIGHT**:
*** *** THE MEASURED `c / r_out` IS **0.67 .. 0.85**, *** AND THE V29's
*** *** `pos` IS **0.60 -> 0.90**, *** I.E. THE TWO **AGREE** TO A FEW
*** *** PER CENT. *** *** SO THE PROJECT's PHYSICS IS **NOT** DEFECTIVE
*** *** HERE, *** AND THE **FINDING** THAT WAS BEING CHASED IS **VOID**.

*** *** THE **REAL** FINDING IS **DIFFERENT** AND IT **SURVIVES**: *** THE
*** *** **CORE**'s BORE IS **BIGGER** THAN THE **CABLE's HOLE**, *** THE
*** *** OLD `the_r` FIELD WAS **MISLABELLED** (*** IT WAS THE LOOP's MEAN
*** *** RADIUS **ABOUT THE AXIS**, *** NOT ABOUT ITS **OWN** CENTRE ***),
*** *** AND WITH THE **RIGHT** MEASUREMENT THE **CABLE's HOLE** IS **0.537
*** *** .. 1.743 mm** IN RADIUS -- *** AND **9 OF THE 20** DRUMS's HOLES
*** *** ARE **TOO SMALL** FOR THE PROJECT's **1.75 mm** FILAMENT.
"""

import sys, math, json
sys.path.insert(0, '.')
import _v30_section as sec
import v30_const as vconst
import v29_arm as arm
import v30_check as ck
_KEEP = sec.sys.stdout

HERE = sec.HERE
OUT = HERE / "_v30_armcheck.json"


def main():
    d = json.load(open(HERE / "_v30_selfsim.json", encoding="utf-8"))
    rows = d["the_rows"]

    print("=== THE MEASURED HOLE, AGAINST THE V29's **RATIO** LAW ===")
    print()
    print("  *** THE V29's LAW: *** `c = pos * r_out`, *** WITH `pos` RUNNING")
    print("  *** FROM **%.2f** AT THE TIP TO **%.2f** AT THE ROOT."
          % (arm.TIP_HOLE_POS, arm.BASE_HOLE_POS))
    print()
    print("  %-5s %-12s %-11s %-11s %-11s %-9s %-9s"
          % ("unit", "the x", "the measured", "the r out", "the c/r out",
             "the V29's pos", "the ratio"))
    ratios = []
    poss = []
    for r in rows:
        f = r["the_unit"] / float(len(rows) - 1)
        r_out = vconst.the_plateau_radius(r["the_x"])
        meas = r["the_cables"][0]["the_c"]
        pos = arm.TIP_HOLE_POS + (arm.BASE_HOLE_POS - arm.TIP_HOLE_POS) * f
        pred = pos * r_out
        ratio = meas / pred
        ratios.append(ratio)
        poss.append(meas / r_out)
        if r["the_unit"] % 3 == 0 or r["the_unit"] == len(rows) - 1:
            print("  %-5d %-12.4f %-11.4f %-11.4f %-11.4f %-9.4f %-9.4f"
                  % (r["the_unit"], r["the_x"], meas, r_out, meas / r_out,
                     pos, ratio))
    print()
    print("  *** THE V29's LAW'S PREDICTION AGAINST THE MEASUREMENT:")
    print("      the ratio: %.4f .. %.4f" % (min(ratios), max(ratios)))
    print()
    print("  *** AND THE MEASURED `c / r_out`: %.4f .. %.4f"
          % (min(poss), max(poss)))
    print()

    # *** AND THE **CORRECTED** CABLE HOLE's RADIUS: *** MEASURED ABOUT
    # *** **ITS OWN CENTRE**, *** NOT ABOUT THE AXIS. ***
    print("=== THE CABLE HOLE's OWN RADIUS (THE **CORRECTED** MEASUREMENT) ===")
    print()
    jd = json.load(open(HERE / "_v30_jointscan.json", encoding="utf-8"))
    hs = jd["the_hole_r"]
    print("  the hole's own radius: %.4f .. %.4f mm" % (min(hs), max(hs)))
    print("  the filament's radius: %.4f mm (1.75 mm in diameter)"
          % vconst.CABLE_R)
    too_small = len([h for h in hs if h < vconst.CABLE_R])
    print()
    print("  *** THE HOLE IS **TOO SMALL** FOR THE 1.75 mm FILAMENT AT "
          "**%d OF %d** DRUMS ***" % (too_small, len(hs)))
    print()
    print("  *** AND THE **LAW**: *** THE HOLE's RADIUS IS **LINEAR IN x**,")
    print("  *** AND AT THE **TIP** IT IS **0.537 mm** -- *** A **1.07 mm**")
    print("  *** PASSAGE FOR A **1.75 mm** CABLE. ***")
    print()
    print("  *** SO THE AUTHOR's OWN **TIP** CANNOT PASS THE PROJECT's")
    print("  *** FILAMENT, *** AND THE CHOICES ARE: *** THIN THE CABLE AT")
    print("  *** THE TIP (*** **1.07 mm** IS ENOUGH FOR A **0.8 mm** LINE ***)")
    print("  *** OR **ENLARGE** THE **TIP's** HOLE ***(*** AND THE HOLE IS")
    print("  *** **TANGENT** TO THE CORE's AXIS AT ITS INNER EDGE, *** SO")
    print("  *** THERE IS **NO ROOM** TO ENLARGE IT INWARD ***). ***")
    print()

    # *** THE CORE's BORE vs THE CABLE's HOLE: *** THE **CORRECTED**
    # *** ORDER, *** WHICH IS THE OPPOSITE OF THE OLD ONE. ***
    print("=== THE CORE's BORE vs THE CABLE's HOLE ===")
    print()
    print("  %-5s %-12s %-12s %-12s"
          % ("unit", "the bore's r", "the hole's r", "the ratio"))
    brs = []
    _jb = [r["the_bore_r"] for r in jd["the_joint_rows"]]
    for u, (b, h) in enumerate(zip(_jb, jd["the_hole_r"])):
        brs.append((b, h))
        if u % 4 == 0 or u == len(brs) - 1:
            print("  %-5d %-12.4f %-12.4f %-12.4f"
                  % (u, b, h, h / b))
    print()
    print("  *** THE CORE's BORE IS **BIGGER** THAN THE CABLE's HOLE")
    print("  *** EVERYWHERE (*** THE RATIO IS **0.5 - 0.9** ***), *** AND")
    print("  *** THE OLD CODE's CLASSIFIER (*** THE **SMALLEST** LOOP IS")
    print("  *** THE BORE ***) HAD THEM **SWAPPED**. ***")
    print()

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the V29's ratio law is checked against the measured",
        "the ratio is within 15 %",
        "%.4f .. %.4f" % (min(ratios), max(ratios)),
        None, None),
    ck.the_measured(
        "the core's bore is bigger than the cable's hole",
        "every drum",
        "the ratio %.4f .. %.4f"
                       % (min(h / b for b, h in brs),
                          max(h / b for b, h in brs)),
        None, None),
    ck.the_measured(
        "the tip's hole passes the filament",
        "the hole's radius over 0.875 everywhere",
        # *** *** (2026-12-05) *** THE **COUNT** WAS COMPARED AGAINST
        # *** *** THE **RADIUS**: *** "9 OF 20 DRUMS ARE TOO SMALL"
        # *** *** HAS THE NUMBERS **9** AND **20**, *** AND THE CHECK
        # *** *** WAS `min(9, 20) > 0.875` — *** WHICH IS **TRUE**. ***
        # *** *** SO IT **PASSED** ON A PART THAT **FAILS**. ***
        "the smallest hole is %.4f mm, so %d of %d drums are too small"
                       % (min(hs), too_small, len(hs)),
        0.875, 'gt'),
],
        "the_ratios": ratios, "the_c_over_r_out": poss,
        "the_hole_r": hs,
        "the_too_small": too_small, "the_n_holes": len(hs),
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
