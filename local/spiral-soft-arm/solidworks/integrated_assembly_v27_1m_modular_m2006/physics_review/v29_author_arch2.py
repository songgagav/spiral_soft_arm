"""THE AUTHOR'S ARCHITECTURE, WITH THE CORRECT JOINT MODEL.

THE PHYSICS BUG IN THE LAST PASS
---------------------------------
The last pass computed the joint's angle as

    theta_j = M_j / k_j,  k_j = E pi r_axis^4 / (4 L_j)

**THAT IS THE AXIS'S BENDING, NOT THE JOINT'S.** It asks how much the
axis bends as a cantilever under the joint's moment -- which for a
short, stubby unit is a huge angle (1313 degrees at the tip), and
that is not what a hinge does.

**THE CORRECT JOINT MODEL.** The axis is a CANTILEVER from unit j-1 to
unit j. The joint's rotation is the axis's SLOPE at unit j relative
to unit j-1 -- so the angle is the cantilever's tip slope:

    theta_j = M_j L_j^2 / (2 E I) = 2 M_j L_j^2 / (E pi r^4)

**AND THAT IS A DIFFERENT SCALING:** the angle goes as L^2/r^4, not
L/r^4. So:

    the total curl = the sum of (2 M_j L_j^2 / (E pi r_j^4))

**AND NOW THE KEY COMPARISON WITH THE V29's LAW.** The V29's law
sizes r from M so that the ANGLE is 30 degrees:
    r^4 ∝ M L^2 / (E theta)     <- the cantilever slope
So the V29's law is **the cantilever-slope law**, and it is the
CORRECT one. The old `k = E pi r^4/(4L)` law (which V29 uses in
`the_report`) is the STIFFNESS form, and it is wrong by a factor of
L/2 in the angle.

**SO THE V29's LAW AND THE AUTHOR'S LAW ARE THE SAME KIND OF LAW,
AND THE COMPARISON IS FAIR.** Both size the axis; the question is
whether the author's fixed geometric axis gives the paper's curl.

**AND THE TIP'S AXIS IS THE PROBLEM: at 10 % the tip's axis is
r 0.2585 mm, and the tip's unit is 2.72 mm long, so the tip's joint
is a hair-thin, very short cantilever -- and it wants to bend a LOT.**
"""
import sys
import math
import json

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

import v29_arm
import v29_core as core
import _v29_drive as drive

E_95A = 190.0


def the_joint_angle(m, length, r, e):
    """The joint's angle: the cantilever's tip slope.

    theta = M L^2 / (2 E I) = 2 M L^2 / (E pi r^4)
    """
    i = math.pi * r ** 4 / 4.0
    return math.degrees(m * length ** 2 / (2.0 * e * i))


def the_joint_angle_stiffness(m, length, r, e):
    """The OLD form, for the comparison: theta = M L / (E I) * (1/2)?

    The V29's `the_report` uses theta = m / k with k = E pi r^4/(4L),
    i.e. theta = 4 m L / (E pi r^4) = 8 m L^2/(2 E I)... no:
    4 m L/(E pi r^4) = m L /(E I/4) = 4 m L/(E I) -> hmm.
    Let me just write it out: k = E pi r^4/(4L) = E I/L.
    theta = m/k = m L/(E I) = 4 m L/(E pi r^4).
    And the cantilever slope is 2 m L^2/(E pi r^4) = m L^2/(2 E I).
    So the two differ by the factor L/2 (times 4 vs 2, so L/2 exactly).
    """
    i = math.pi * r ** 4 / 4.0
    return math.degrees(m * length / (e * i))


def the_case(elastic_percent=10.0, e=E_95A, n_units=42, lay=None,
             model="cantilever"):
    old = (v29_arm.N_UNITS, v29_arm.DTHETA_DEG)
    v29_arm.N_UNITS = n_units
    v29_arm.DTHETA_DEG = 1230.0 / (n_units - 1)
    try:
        if lay is None:
            lay = v29_arm.solve(verbose=False)
        tensions, t_tip, growth = core.the_tension_profile(lay, drive.MU)
        fn = (the_joint_angle if model == "cantilever"
              else the_joint_angle_stiffness)
        rows = []
        total = 0.0
        for j in range(lay.unit_count - 1):
            u = lay.unit(j)
            r = 0.5 * (elastic_percent / 100.0) * 2.0 * lay.radius_at(u.mid)
            m = tensions[j] * u.cable_hole_r
            ang = fn(m, u.length, r, e)
            rows.append({
                "the_unit": j, "the_x": u.mid, "the_axis_r": r,
                "the_length": u.length, "the_tension": tensions[j],
                "the_moment": m, "the_angle": ang,
                "the_stress": m / (math.pi * r ** 3 / 4.0),
            })
            total += ang
        return {
            "the_percent": elastic_percent, "the_e": e,
            "the_model": model,
            "the_curl": total, "the_rows": rows,
            "the_tip_r": rows[0]["the_axis_r"],
            "the_root_r": rows[-1]["the_axis_r"],
            "the_tip_angle": rows[0]["the_angle"],
            "the_root_angle": rows[-1]["the_angle"],
            "the_worst_stress": max(r["the_stress"] for r in rows),
        }
    finally:
        v29_arm.N_UNITS, v29_arm.DTHETA_DEG = old


def main():
    print("=" * 78)
    print("THE AUTHOR'S ARCHITECTURE, WITH THE CORRECT JOINT MODEL")
    print("=" * 78)
    print()

    print("  THE JOINT MODEL")
    print("     the axis is a cantilever from unit j-1 to unit j, so")
    print("     the joint's rotation is its tip SLOPE:")
    print("        theta_j = M_j L_j^2 / (2 E I) = 2 M_j L_j^2/(E pi r^4)")
    print()
    print("     *** AND THE V29's LAW IS EXACTLY THIS: it sizes r so that")
    print("     *** the slope is 30 degrees. SO THE TWO LAWS ARE THE SAME")
    print("     *** KIND OF LAW AND THE COMPARISON IS FAIR. ***")
    print()

    lay = v29_arm.solve_with_core(verbose=False, drive=drive)

    print("  THE SWEEP OVER THE ELASTIC PERCENTAGE (TPU 95A,"
          " the cantilever model)")
    print()
    print("     the percent   the tip's r   the root's r   the tip's angle"
          "   the root's angle   the total curl   the worst stress")
    out = {}
    for pct in (5.0, 8.0, 10.0, 12.0, 15.0, 18.0, 20.0, 25.0, 30.0):
        c = the_case(pct, E_95A, lay=lay)
        print("     %9.1f   %9.4f   %9.4f   %12.4f   %13.4f   %12.2f"
              "   %10.2f MPa"
              % (pct, c["the_tip_r"], c["the_root_r"], c["the_tip_angle"],
                 c["the_root_angle"], c["the_curl"], c["the_worst_stress"]))
        out[pct] = {k: v for k, v in c.items() if k != "the_rows"}
    print()

    # the percent that gives 1230
    lo, hi = 0.5, 80.0
    for _ in range(70):
        mid = 0.5 * (lo + hi)
        c = the_case(mid, E_95A, lay=lay)
        if c["the_curl"] > 1230.0:
            lo = mid
        else:
            hi = mid
    c = the_case(hi, E_95A, lay=lay)
    print("  THE PERCENTAGE THAT GIVES THE PAPER'S 1230 DEGREES")
    print("     the elastic percent %.4f %% -> the curl %.2f deg"
          % (hi, c["the_curl"]))
    print("     the tip's axis r %.4f, the root's r %.4f"
          % (c["the_tip_r"], c["the_root_r"]))
    print("     the tip's angle %.4f deg, the root's %.4f deg"
          % (c["the_tip_angle"], c["the_root_angle"]))
    print()

    # ---- and the V29's own law under the same model ----------------------
    print("  AND THE V29's OWN LAW UNDER THE SAME MODEL")
    print()
    rows, scale, t_tip = core.the_report(lay, drive, E_95A)
    tot = 0.0
    for r in rows[:-1]:
        u = lay.unit(r["the_unit"])
        tot += the_joint_angle(r["the_moment_nmm"], u.length,
                               r["the_core_r_mm"], E_95A)
    print("     the V29's law (the core sized for 30 deg):")
    print("        the total curl with the cantilever model: %.2f deg" % tot)
    print("        (the V29's own report says %.2f deg, using the"
          % sum(r["the_angle_deg"] for r in rows[:-1]))
    print("         STIFFNESS form -- so the report's angle is off by")
    print("         the factor L/2.)")
    print()
    tot_stiff = sum(r["the_angle_deg"] for r in rows[:-1])
    print("     *** THE V29's REPORTED ANGLES USE THE WRONG FORM. ***")
    print("     *** THE CORRECT FORM GIVES %.1f deg, NOT %.1f. ***"
          % (tot, tot_stiff))
    print()

    # ---- the stiffness model, for the comparison -------------------------
    print("  AND THE OLD (STIFFNESS) MODEL, FOR THE COMPARISON")
    print()
    print("     the percent   the total curl   the tip's angle")
    for pct in (5.0, 10.0, 15.0, 20.0):
        c = the_case(pct, E_95A, lay=lay, model="stiffness")
        print("     %9.1f   %12.2f   %12.4f"
              % (pct, c["the_curl"], c["the_tip_angle"]))
    print()

    data = {"the_sweep": {str(k): v for k, v in out.items()}}
    open("_v29_author_arch.json", "w", encoding="utf-8").write(
        json.dumps(data, indent=2, default=float))
    print("written: _v29_author_arch.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
