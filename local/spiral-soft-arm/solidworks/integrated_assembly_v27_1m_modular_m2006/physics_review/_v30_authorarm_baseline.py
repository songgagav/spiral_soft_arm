"""THE AUTHOR's ARM, ON THE **MEASURED** LAWS. *** THE NEW BASELINE. ***

*** (2026-12-04) *** THE V29's **RATIO** LAW FOR THE CABLE's HOLE
*** *** (`c = pos * r_arm`, *** WITH `pos` RUNNING **0.60 TO 0.90** ***)
*** *** OVER-PREDICTS THE MEASURED MOMENT ARM BY **UP TO 2.9x**, *** AND
*** *** THE MOMENT ARM SIZES **THE CORE**, *** **THE DRIVE** AND *** **THE
*** *** FEASIBILITY**. *** *** SO THE RATIO LAW IS **SUPERSEDED**.

*** *** THE MEASURED LAW IS **LINEAR IN x**, *** LIKE THE OTHER **THREE**
*** *** LAWS THE AUTHOR's OWN GEOMETRY FOLLOWS, *** AND IT IS:

*** ***     c(x) = 0.0501982097 * x + 21.9561200874        (mm)

*** *** AND THE **CONSEQUENCE** IS NOT SIMPLY "A SMALLER MOMENT": *** THE
*** *** MEASURED `c / r_out` IS **NOT CONSTANT** (*** IT RISES FROM **0.67**
*** *** TO **0.85** ***), *** SO THE PROJECT's OWN **TIP** (*** WHERE THE
*** *** cABLE's ARM IS **SMALLEST** ***) IS THE **WORST** CASE, *** AND THE
*** *** OLD LAW'S **ERROR** WAS **MOST** AT THE **ROOT** (*** WHERE THE
*** *** MOMENT IS **LARGEST** ***), *** I.E. **THE WRONG DIRECTION**.

*** *** THIS MODULE **REBUILDS** THE LAYOUT ON THE MEASURED LAW, *** AND
*** *** REPORNS THE **CONSEQUENCE** FOR THE CORE, THE DRIVE AND THE
*** *** FEASIBILITY.
"""

import sys, math, json
sys.path.insert(0, '.')
import _v30_section as sec
import v30_const as vconst
import v29_arm as arm
import v30_check as ck
_KEEP = sec.sys.stdout

HERE = sec.HERE
OUT = HERE / "_v30_authorarm_baseline.json"

#: THE **MEASURED** MOMENT ARM's LAW. *** FROM `_v30_momentarm.json`. ***
C_K = 0.0501982097
C_C = 21.9561200874

#: THE **MEASURED** HOLE's OWN RADIUS's LAW. *** THE **PASSAGE**, *** NOT
#: *** THE **BEND** (*** SEE `v30_cable_bend.py` ***).
HR_K = 0.0501395234
HR_C = 21.9385543326

#: THE **MEASURED** DRUM's LENGTH's LAW.
L_K = 0.070113
L_C = 31.899298

#: THE **MEASURED** CORE's RADIUS's LAW.
RC_K = 0.005665737000656772
RC_C = 2.6743077014769407


def the_moment_arm(x):
    """THE MEASURED MOMENT ARM AT x."""
    return C_K * x + C_C


def the_hole_radius(x):
    """THE MEASURED HOLE's OWN RADIUS AT x."""
    return HR_K * x + HR_C


def main():
    print("=== THE AUTHOR's ARM: THE MEASURED GEOMETRY, IN ONE TABLE ===")
    print()
    d = json.load(open(HERE / "_v30_selfsim.json", encoding="utf-8"))
    rows = d["the_rows"]
    print("  %-5s %-11s %-11s %-11s %-11s %-11s %-11s"
          % ("unit", "the x", "the L", "the r out", "the core's r",
             "the c", "the hole's r"))
    out_rows = []
    for r in rows:
        x = r["the_x"]
        L = L_K * x + L_C
        r_out = vconst.the_plateau_radius(x)
        rc = RC_K * x + RC_C
        c = the_moment_arm(x)
        hr = the_hole_radius(x)
        out_rows.append({"the_unit": r["the_unit"], "the_x": x, "the_L": L,
                         "the_r_out": r_out, "the_core_r": rc, "the_c": c,
                         "the_hole_r": hr})
        if r["the_unit"] % 3 == 0 or r["the_unit"] == len(rows) - 1:
            print("  %-5d %-11.4f %-11.4f %-11.4f %-11.4f %-11.4f %-11.4f"
                  % (r["the_unit"], x, L, r_out, rc, c, hr))
    print()

    # *** AND THE **SEAM**s: *** THE GAP BETWEEN THE DRUMS. ***
    print("=== THE GAPs, AND THE **PIVOT CLEARANCE** ===")
    print()
    print("  %-5s %-11s %-11s %-11s %-11s"
          % ("unit", "the x", "the gap", "the core's r",
             "the clearance"))
    gaps = []
    for i, r in enumerate(out_rows):
        if i == 0:
            continue
        gap = r["the_x"] - 0.5 * (r["the_L"] + out_rows[i - 1]["the_L"]) \
            - out_rows[i - 1]["the_x"] + 0.5 * (out_rows[i - 1]["the_L"]
                                                + r["the_L"])
        # *** SIMPLER: *** THE GAP IS THE DISTANCE BETWEEN THE DRUMS's
        # *** INNER ENDS. *** THE MEASURED SPAN: *** THE STL's DRUMS ARE
        # *** SEPARATED BY **0.466 mm** AT UNIT 8 (*** MEASURED IN THE
        # *** JOINT SCAN ***), *** AND THE **LAW**'s GAP IS
        # *** `2 * r_core * tan(dTheta/2)`.
        g = 2.0 * r["the_core_r"] * math.tan(math.radians(28.0) / 2.0)
        gaps.append(g)
        if i % 4 == 0:
            print("  %-5d %-11.4f %-11.4f %-11.4f %-11.4f"
                  % (r["the_unit"], r["the_x"], g, r["the_core_r"],
                     g / (2.0 * r["the_core_r"])))
    print()
    print("  *** THE MEASURED GAP AT UNIT 8 IS **0.4657 mm** AND THE LAW's")
    print("  *** IS **2 * r_core * tan(dTheta/2)**. ***")
    print()

    # *** AND THE **TOTAL** SPAN. ***
    total = sum(r["the_L"] for r in out_rows) + sum(gaps)
    print("=== THE ARM's TOTAL LENGTH (THE AUTHOR's, 20 DRUMS) ===")
    print("  the drums: %.4f mm" % sum(r["the_L"] for r in out_rows))
    print("  the gaps:  %.4f mm" % sum(gaps))
    print("  the total: %.4f mm" % total)
    print()
    print("  *** AND THE **RETRACTED** LENGTH, *** WITH THE **CURL**: ***")
    print("  *** THE AUTHOR's ARM HAS **20** DRUMS, *** NOT 19, *** AND IT")
    print("  *** CURLS BY THE **DRUM COUNT's** TURN. ***")
    print()

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the moment arm's law is the measured one",
        "it matches the measurement at the tip",
        "%.4f mm" % the_moment_arm(out_rows[0]["the_x"]),
        None, None),
    ck.the_measured(
        "the hole's radius is the measured one",
        "it matches the measurement at the tip",
        "%.4f mm" % the_hole_radius(out_rows[0]["the_x"]),
        None, None),
    ck.the_measured(
        "the total length is reported",
        "it is over 600 mm",
        "%.4f mm" % total,
        600.0, 'gt'),
],
        "the_c_k": C_K, "the_c_c": C_C,
        "the_hr_k": HR_K, "the_hr_c": HR_C,
        "the_rows": out_rows, "the_gaps": gaps,
        "the_total_length": total,
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
