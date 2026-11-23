"""THE CORE'S LAW, INTEGRATED INTO THE LAYOUT. AND VERIFIED.

WHAT THIS CHECKS
----------------
The re-derived core law has to survive being put INTO the layout,
which means three things:

  1. **THE LAYOUT'S SPAN IS STILL 1000 mm.** The core's radius changed,
     so the bore changed, so the trims changed, so the gaps changed,
     so the span changed -- and the layout's `p` is solved so the span
     comes back to 1000. **THE COUPLED FIXED POINT HAS TO CONVERGE.**

  2. **EVERY JOINT REACHES THE PAPER'S 30 DEG.** Not approximately --
     the law is sized so that the joint's angle is the same at every
     joint, and the sum is the paper's total curl.

  3. **EVERY CORE FITS ITS DRUM**, with a wall left.

AND THE WHOLE THING IS RE-SOLVED, so `p` is re-found against the new
bore. The order matters: the fixed point has to be OUTSIDE the `p`
solve, because `p` depends on the gaps, which depend on the bore.

THE ORDER OF THE SOLVE
----------------------
  1. solve for p with the layout's own core (the bare layout);
  2. build with the plugin's law;
  3. recompute the law from the new lengths;
  4. repeat 2-3 until it stops moving;
  5. re-solve p against the settled bore, and repeat from 2.

**THE STEP 5 IS THE ONE THAT MATTERS.** The core's radius changed, so
the gaps changed, so the length that 1000 mm buys changed, so `p`
changed. And `p` changes the lengths, so the law has to be redone.
"""
import sys
import json
import math

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

import v29_arm
import v29_core as core
import _v29_drive as drive


def main():
    print("=" * 78)
    print("THE CORE'S LAW, INTEGRATED")
    print("=" * 78)
    print()

    # ---- the bare layout, for the comparison --------------------------
    bare = v29_arm.solve(verbose=False)
    print("  THE BARE LAYOUT (the pure cone)")
    print("     the span %.4f mm, the tip's core r %.4f, the root's %.4f"
          % (bare.length_mm, bare.core_r_tip, bare.core_r_root))
    print("     the bore at the tip r %.4f, at the root %.4f"
          % (bare.units[0].r_bore, bare.units[-1].r_bore))
    print()

    # ---- the coupled solve ---------------------------------------------
    # THE REAL SOLVE: the layout, with the load-derived law.
    lay = v29_arm.solve_with_core(verbose=False, drive=drive)
    print("  THE COUPLED SOLVE")
    print("     the span %.4f mm (the target %.1f)"
          % (lay.length_mm, v29_arm.LENGTH_MM))
    print("     the tip's core r %.4f, the root's %.4f"
          % (lay.core_r_tip, lay.core_r_root))
    print("     the bore at the tip r %.4f, at the root %.4f"
          % (lay.units[0].r_bore, lay.units[-1].r_bore))
    print()

    # ---- the law's rows -------------------------------------------------
    rows, scale, t_tip = core.the_report(lay, drive)
    print("  THE LAW")
    print("     the unit   the length   the tension   the core r"
          "    the angle   the stress   the margin")
    for r in rows:
        if r["the_unit"] % 7 != 0 and r["the_unit"] != lay.unit_count - 1:
            continue
        print("     %5d   %9.4f   %8.3f N   %9.4f   %8.2f deg  %8.2f MPa"
              "   %7.2fx"
              % (r["the_unit"], r["the_length_mm"], r["the_tension_n"],
                 r["the_core_r_mm"], r["the_angle_deg"],
                 r["the_stress_mpa"], r["the_margin"]))
    print()

    # ---- the checks -----------------------------------------------------
    problems = []

    angles = [r["the_angle_deg"] for r in rows]
    total = sum(angles[:-1])
    target = math.radians(lay.dtheta_deg) * (lay.unit_count - 1)
    print("  THE CHECKS")
    print("     the joint angles: %.4f to %.4f deg (a spread of %.4f)"
          % (min(angles), max(angles), max(angles) - min(angles)))
    print("     the total curl: %.2f deg (the target %.2f)"
          % (total, math.degrees(target)))
    if abs(total - math.degrees(target)) > 0.01:
        problems.append("the total curl is %.2f, not %.2f"
                        % (total, math.degrees(target)))
    if max(angles) - min(angles) > 0.01:
        problems.append("the joint angles are not uniform")

    worst = max(rows, key=lambda r: r["the_stress_mpa"])
    print("     the worst stress: %.2f MPa at unit %d, a margin of %.2fx"
          % (worst["the_stress_mpa"], worst["the_unit"], worst["the_margin"]))
    if worst["the_margin"] < 2.0:
        problems.append("the margin is only %.2fx" % worst["the_margin"])

    bad = [r for r in rows if not r["the_fits"]]
    if bad:
        problems.append("%d units do not fit" % len(bad))
        print("     *** %d UNITS DO NOT FIT" % len(bad))
    else:
        thin = min(rows, key=lambda r: r["the_wall_mm"])
        print("     every core fits. The thinnest wall: %.3f mm at unit %d"
              % (thin["the_wall_mm"], thin["the_unit"]))

    if abs(lay.length_mm - v29_arm.LENGTH_MM) > 0.5:
        problems.append("the span is %.3f, not %.1f"
                        % (lay.length_mm, v29_arm.LENGTH_MM))

    # the gaps must still clear
    gk = lay.gap_factor
    worst_gap = 0.0
    for j in range(lay.unit_count - 1):
        x_joint = lay.units[j].x_start + lay.units[j].length
        g = gk * lay.bore_radius_at(x_joint)
        actual = lay.units[j + 1].x_start - lay.units[j].x_end
        worst_gap = min(worst_gap, actual - g)
    print("     the gaps: the tightest is %+.5f mm from the clearance"
          % worst_gap)
    if worst_gap < -1e-6:
        problems.append("a gap is %.5f mm under its clearance"
                        % (-worst_gap))

    print()
    if problems:
        print("  *** THE PROBLEMS ***")
        for p in problems:
            print("     - %s" % p)
    else:
        print("  ALL THE CHECKS PASS")

    print()
    print("  THE COMPARISON WITH THE BARE LAYOUT")
    print("     the bare core's tip r %.4f -> the new %.4f  (%.2fx)"
          % (bare.core_r_tip, lay.core_r_tip,
             lay.core_r_tip / bare.core_r_tip))
    print("     the bare core's root r %.4f -> the new %.4f  (%.2fx)"
          % (bare.core_r_root, lay.core_r_root,
             lay.core_r_root / bare.core_r_root))
    # *** THE RATIO WAS INVERTED, AND IT WAS THE TIP'S ALONE. ***
    # `bare / lay` says how much stiffer the OLD layout was, which is
    # the wrong way round, and it compared the TIP's core only --
    # a number that printed "0.00x" because the two tips are close.
    # The arm's bending stiffness goes as the core's FOURTH POWER, so
    # the meaningful comparison is the WHOLE ARM's compliance.
    def the_compliance(l):
        tot = 0.0
        for j in range(l.unit_count):
            u = l.unit(j)
            I = math.pi * u.core_r ** 4 / 4.0
            tot += u.length / (core.CORE_E_MPA * I)
        return tot
    c_bare = the_compliance(bare)
    c_new = the_compliance(lay)
    print("     the arm's total compliance: %.6f -> %.6f" % (c_bare, c_new))
    print("     so the new arm is %.2fx STIFFER in bending."
          % (c_bare / c_new))
    print()

    data = {
        "the_rows": rows,
        "the_total_curl_deg": total,
        "the_target_curl_deg": math.degrees(target),
        "the_worst_stress_mpa": worst["the_stress_mpa"],
        "the_margin": worst["the_margin"],
        "the_span_mm": lay.length_mm,
        "the_problems": problems,
    }
    open("_v29_core_integrated.json", "w", encoding="utf-8").write(
        json.dumps(data, indent=2, ensure_ascii=False, default=float))
    print("written: _v29_core_integrated.json")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
