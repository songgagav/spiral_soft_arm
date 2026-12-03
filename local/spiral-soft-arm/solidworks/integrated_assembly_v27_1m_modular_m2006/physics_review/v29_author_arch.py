"""THE AUTHOR'S ARCHITECTURE, PUT THROUGH THE V29's LOADS.

THE DISCOVERY
-------------
The author's own code (`design-tool/blender/blender_geometry.py`):

    def _axis_radius(params, z, length, tip_width):
        ratio = z / length
        theta = ratio * num_units * radians(delta_theta_deg)
        width = tip_width * exp(b * theta)
        return max(0.08, 0.5 * percent_to_fraction(elastic_percent) * width)

**SO THE AUTHOR'S ELASTIC AXIS IS A PURE GEOMETRIC LAW:**
    r_axis(x) = 0.5 * (elastic_percent/100) * width(x)
and the width grows as the spiral's exp(b*theta). **NOTHING IN IT
DEPENDS ON THE LOAD.**

**AND THAT IS THE OPPOSITE OF THE V29's LAW.** The V29 sizes the
core from the moment, so every joint reaches exactly 30 degrees. The
author FIXES the core geometrically and lets the cable tension decide
the angle.

**SO THE QUESTION IS: WITH THE AUTHOR'S AXIS, DOES THE V29's MOTOR
PRODUCE THE PAPER'S 1230 DEGREES?**

If the answer is yes, the author's architecture is validated against
this project's motor, and the V29 can adopt it -- which also removes
the bond (one material, one part).

If the answer is no, then the author's arm must run at a different
tension, and the motor has to be re-sized.

THE CALCULATION
---------------
For each joint j:
    the cable's moment      M_j = T_j * a_j
    the axis's stiffness    k_j = E pi r_axis^4 / (4 L_j)
    the joint's angle       theta_j = M_j / k_j
and the total = the sum over the JOINTS.

**AND THE TENSION PROFILE IS THE PAPER'S OWN:** mu = 0.12, and the
root's tension is set by the motor's 0.78 N*m.
"""
import sys
import math
import json

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

import v29_arm
import v29_core as core
import _v29_drive as drive


def the_author_axis_radius(lay, x, elastic_percent=10.0):
    """The author's axis law, applied to the V29's layout.

    `r_axis = 0.5 * percent * width(x)` and `width(x) = 2 * r_arm(x)`
    (the unit's width is its diameter).
    """
    return 0.5 * (elastic_percent / 100.0) * 2.0 * lay.radius_at(x)


def the_case(elastic_percent=10.0, e=190.0, n_units=42, lay=None):
    """The author's architecture, under the V29's loads."""
    old = (v29_arm.N_UNITS, v29_arm.DTHETA_DEG)
    v29_arm.N_UNITS = n_units
    v29_arm.DTHETA_DEG = 1230.0 / (n_units - 1)
    try:
        if lay is None:
            lay = v29_arm.solve(verbose=False)
        tensions, t_tip, growth = core.the_tension_profile(lay, drive.MU)
        rows = []
        total = 0.0
        for j in range(lay.unit_count - 1):
            u = lay.unit(j)
            x = u.mid
            r = the_author_axis_radius(lay, x, elastic_percent)
            m = tensions[j] * u.cable_hole_r
            k = e * math.pi * r ** 4 / 4 / u.length
            ang = math.degrees(m / k)
            rows.append({
                "the_unit": j, "the_x": x, "the_axis_r": r,
                "the_length": u.length,
                "the_tension": tensions[j], "the_moment": m,
                "the_angle": ang,
                "the_stress": m / (math.pi * r ** 3 / 4.0),
            })
            total += ang
        return {
            "the_percent": elastic_percent,
            "the_e": e,
            "the_units": lay.unit_count,
            "the_curl": total,
            "the_rows": rows,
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
    print("THE AUTHOR'S ARCHITECTURE, UNDER THE V29's LOADS")
    print("=" * 78)
    print()

    lay = v29_arm.solve_with_core(verbose=False, drive=drive)
    print("  THE AUTHOR'S LAW")
    print("     r_axis(x) = 0.5 * (elastic_percent/100) * width(x)")
    print("     and the width grows as the spiral's exp(b*theta).")
    print()
    print("     *** NOTHING IN IT DEPENDS ON THE LOAD. ***")
    print("     *** THE V29's LAW SIZES THE CORE FROM THE MOMENT. ***")
    print("     *** THESE ARE OPPOSITE ARCHITECTURES. ***")
    print()

    print("  THE SWEEP OVER THE ELASTIC PERCENTAGE (TPU 95A)")
    print()
    print("     the percent   the tip's r   the root's r   the tip's angle"
          "   the root's angle   the total curl")
    out = {}
    for pct in (2.0, 5.0, 8.0, 10.0, 15.0, 20.0, 30.0, 40.0):
        c = the_case(pct, 190.0, lay=lay)
        print("     %9.1f   %9.4f   %9.4f   %12.4f   %13.4f   %12.2f"
              % (pct, c["the_tip_r"], c["the_root_r"], c["the_tip_angle"],
                 c["the_root_angle"], c["the_curl"]))
        out[pct] = {k: v for k, v in c.items() if k != "the_rows"}
    print()

    # what percent gives 1230?
    print("  THE PERCENTAGE THAT GIVES THE PAPER'S 1230 DEGREES")
    print()
    lo, hi = 0.5, 60.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        c = the_case(mid, 190.0, lay=lay)
        if c["the_curl"] > 1230.0:
            lo = mid
        else:
            hi = mid
    c = the_case(hi, 190.0, lay=lay)
    print("     the elastic percent %.4f %% gives a curl of %.2f deg"
          % (hi, c["the_curl"]))
    print("     the tip's axis r %.4f, the root's r %.4f"
          % (c["the_tip_r"], c["the_root_r"]))
    print("     the tip's angle %.4f, the root's angle %.4f"
          % (c["the_tip_angle"], c["the_root_angle"]))
    print()
    print("     *** AND THE PAPER SAYS THE ELASTIC LAYER IS 10 %% FOR")
    print("     *** THE 3-CABLE ROBOTS. SO THE AUTHOR'S 10 %% GIVES: ***")
    print()
    c10 = the_case(10.0, 190.0, lay=lay)
    print("         the total curl %.2f deg (the paper's 1230)"
          % c10["the_curl"])
    print("         the tip's angle %.4f deg, the root's %.4f deg"
          % (c10["the_tip_angle"], c10["the_root_angle"]))
    print("         the worst stress %.2f MPa" % c10["the_worst_stress"])
    print()

    # and at E=65
    print("  AND AT TPU 70A (E = 65), THE PAPER'S 10 %%")
    print()
    c65 = the_case(10.0, 65.0, lay=lay)
    print("         the total curl %.2f deg" % c65["the_curl"])
    print("         the tip's angle %.4f deg, the root's %.4f deg"
          % (c65["the_tip_angle"], c65["the_root_angle"]))
    print("         the worst stress %.2f MPa" % c65["the_worst_stress"])
    print()

    print("  THE READING")
    print("     The author's architecture gives a NON-UNIFORM curl: the")
    print("     tip's joint and the root's joint differ by a factor of")
    print("     %.1f, because the axis's law (geometric) and the moment's"
          % (c10["the_root_angle"] / max(1e-9, c10["the_tip_angle"])))
    print("     law (the cable's lever) do not have the same shape.")
    print()
    print("     *** AND THAT IS EXACTLY WHAT THE PAPER'S NOTE S4 REPORTS:")
    print("     *** THE ROBOT 'STARTS TO CURL FROM THE TIP'. ***")
    print()
    print("     *** SO THE AUTHOR'S ARM IS NOT A UNIFORM-CURL ARM. AND")
    print("     *** THE PAPER'S 30 deg IS ITS TIP'S JOINT, NOT EVERY")
    print("     *** JOINT. ***")

    data = {"the_sweep": {str(k): v for k, v in out.items()}}
    open("_v29_author_arch.json", "w", encoding="utf-8").write(
        json.dumps(data, indent=2, default=float))
    print()
    print("written: _v29_author_arch.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
