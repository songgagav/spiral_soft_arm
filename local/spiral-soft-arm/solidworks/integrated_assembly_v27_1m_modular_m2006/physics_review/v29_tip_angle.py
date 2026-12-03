"""THE TIP'S ANGLE, TRADED AGAINST THE TOTAL CURL. PROPERLY.

WHERE THE LAST PASS WENT WRONG
-------------------------------
The last pass minimised the tip's angle and reported "the best: 3 deg,
a margin of 6.31x". **THAT IS DEGENERATE.** Making every joint bend
less makes the arm curl less: the total fell to 126 deg against the
paper's 1230. A margin bought by throwing away the arm's shape is
not a margin, it is a different machine.

**THE TOTAL CURL MUST STAY AT THE PAPER'S 1230 deg. WHAT IS FREE IS
HOW THE 1230 IS DISTRIBUTED AMONG THE 41 JOINTS.**

THE DEGREE OF FREEDOM
----------------------
The core's law has one shape (fixed by the tension profile and the
stiffness) and one scale. The scale sets the total curl. So with the
shape fixed, every joint's angle is the SAME -- there is no freedom
in the distribution.

**TO GET A FREE DISTRIBUTION, THE SHAPE ITSELF MUST BE CHANGED.**
And the shape is fixed by M_j*L_j, where M_j is the tension profile
times the hole's radius. So the only lever on the shape is the
MOTOR'S TENSION, and the only lever on the distribution is...

**WAIT. THE HOLE'S RADIUS. a_j IS NOT FIXED BY THE PAPER.**

The hole's radius is the moment arm: the tendon passes at radius a_j
from the arm's axis, and it pulls the drum's hole toward the root.
The paper fixes the hole's POSITION as a percentage of the section's
width; the V29's layout chose a value. **AND THE JOINT'S MOMENT IS
M_j = T_j * a_j, WHILE THE JOINT'S STIFFNESS IS E*I/L -- SO THE
MOMENT'S EFFECT ON THE ANGLE IS PROPORTIONAL TO a_j.**

So moving the hole INWARD (a smaller a_j) reduces every joint's angle
without changing the core's shape, and the scale then makes up the
total. And a smaller a_j reduces the moment, hence the stress.

**BUT THE HOLE'S POSITION IS ALSO THE TENDON'S PATH, AND THE PAPER'S
TENDON PATH IS WHAT MAKES THE ARM GRASP.** Moving it changes the
grasp's geometry.

SO THE REAL QUESTION IS THE SIMPLE ONE: **at the paper's 30 deg per
joint and the motor's tension, what is the margin?** And the answer
was 1.12x -- too tight.

**AND THE REAL LEVER IS THE MATERIAL.** The stress is
sigma = E*r*theta/L with r = (4ML/(pi E theta))^(1/4), so

    sigma ~ E^(3/4) * M^(1/4) * theta^(3/4) / L^(3/4)

**A STIFFER TPU MAKES IT WORSE** (E^3/4), and a SOFTER TPU MAKES IT
BETTER. **TPU 85A AT 85 MPa IS TOO STIFF FOR THIS.**

**AND THAT IS THE REAL FINDING.** The paper's arm is ONE PIECE OF
TPU with NO SEPARATE CORE, so its compliance comes from the
SECTION'S SHAPE (the waist at 0.475*rmax) -- and the section is a
much better compliant element than a thin rod, because it is thick
in the direction that matters while still being narrow.

**THE V29'S PROBLEM IS NOT THE CORE'S DIAMETER. IT IS THAT THE V29
REPLACED THE AUTHOR'S SECTION-SHAPE COMPLIANCE WITH A ROD'S.**

SO THE FIX IS NOT TO TUNE THE CORE. IT IS TO RECOGNISE THAT THE
MECHANISM NEEDS A COMPLIANT SECTION, NOT A COMPLIANT ROD -- OR TO
ACCEPT A LOWER TIP ANGLE AND A SHORTENED ARM.

THIS MODULE QUANTIFIES THE TRADE, HONESTLY: the total curl is HELD
at the paper's, and the only free parameter is the hole's radius,
and it reports what each choice costs.
"""
import sys
import json
import math

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

import v29_arm
import _v29_drive as drive

E = 190.0
YIELD = 15.0
TAU = 0.78
SPOOL_R = 15.25


def main():
    lay = v29_arm.solve_with_core(verbose=False)
    n = lay.unit_count
    dth = math.radians(lay.dtheta_deg)
    t_tip_max = TAU / (SPOOL_R / 1000.0) / math.exp(
        drive.MU * dth * (n - 1))
    total_target = math.radians(lay.dtheta_deg) * (n - 1)

    print("=" * 76)
    print("THE TRADE, WITH THE TOTAL CURL HELD AT THE PAPER'S")
    print("=" * 76)
    print()
    print("  the motor's tip tension: %.4f N" % t_tip_max)
    print("  the paper's total curl:  %.0f deg" % math.degrees(total_target))
    print()

    # THE TENSION PROFILE, at the motor's limit
    tensions = [t_tip_max * math.exp(drive.MU * dth * j) for j in range(n)]

    print("  THE HOLE'S RADIUS: THE ONE FREE LEVER")
    print("  (the joint's moment is T*a, so the angle is proportional")
    print("   to a; the scale then makes up the total curl)")
    print()
    print("     the hole's scale   the total curl   the worst stress"
          "   the margin   the tip's core")
    best = None
    for scale_a in (1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3):
        # the shape law, with the hole's radius scaled
        shape = []
        for j in range(n):
            u = lay.unit(j)
            m = tensions[j] * u.cable_hole_r * scale_a
            shape.append((4.0 * m * u.length
                          / (math.pi * E * math.radians(lay.dtheta_deg))) ** 0.25)
        # the scale that makes the total curl the paper's
        # theta_j = theta_1/s^4 for all j, so the total = n*theta_1/s^4
        s = (n * math.radians(lay.dtheta_deg) / total_target) ** 0.25
        rows = []
        for j in range(n):
            u = lay.unit(j)
            r = shape[j] * s
            k = E * math.pi * r ** 4 / 4 / u.length
            m = tensions[j] * u.cable_hole_r * scale_a
            angle = m / k
            z = math.pi * r ** 3 / 4.0
            rows.append({"the_unit": j, "the_core_r_mm": r,
                         "the_angle_deg": math.degrees(angle),
                         "the_stress_mpa": m / z,
                         "the_wall_mm": u.r_out_max - (r + 0.02),
                         "the_fits": (r + 0.02) < u.r_out_max})
        total = sum(r["the_angle_deg"] for r in rows)
        worst = max(r["the_stress_mpa"] for r in rows)
        margin = YIELD / worst
        fits = all(r["the_fits"] for r in rows)
        tip_core = rows[0]["the_core_r_mm"]
        print("     %11.2fx   %9.1f deg   %9.2f MPa   %8.2fx   %8.4f mm%s"
              % (scale_a, total, worst, margin, tip_core,
                 "" if fits else "   DOES NOT FIT"))
        if fits and (best is None or margin > best[1]):
            best = (scale_a, margin, rows, total)

    print()
    if best:
        scale_a, margin, rows, total = best
        print("  THE BEST: the hole's radius at %.2fx the model's,"
              % scale_a)
        print("  a margin of %.2fx, a total curl of %.1f deg."
              % (margin, total))
        print()
        print("     the unit   the core r    the angle    the stress"
              "   the margin   the wall")
        for r in rows:
            if r["the_unit"] % 6 != 0 and r["the_unit"] != n - 1:
                continue
            print("     %5d   %9.4f   %8.2f deg  %8.2f MPa   %7.2fx"
                  "   %7.3f"
                  % (r["the_unit"], r["the_core_r_mm"], r["the_angle_deg"],
                     r["the_stress_mpa"], YIELD / r["the_stress_mpa"],
                     r["the_wall_mm"]))
        print()
        print("     THE TIP: the core %.4f mm, the DIAMETER %.3f mm"
              % (rows[0]["the_core_r_mm"], 2 * rows[0]["the_core_r_mm"]))
        print("     THE ROOT: the core %.4f mm, the DIAMETER %.3f mm"
              % (rows[-1]["the_core_r_mm"], 2 * rows[-1]["the_core_r_mm"]))
        print()
        data = {"the_hole_scale": scale_a, "the_margin": margin,
                "the_total_curl_deg": total, "the_rows": rows}
        open("_v29_hole_scale.json", "w", encoding="utf-8").write(
            json.dumps(data, indent=2, default=float))
        print("written: _v29_hole_scale.json")

    print()
    print("  AND THE OTHER LEVER, WHICH IS THE HONEST ONE:")
    print("     THE MATERIAL. sigma ~ E^(3/4), so a SOFTER core")
    print("     material makes the stress SMALLER. TPU 85A at 85 MPa")
    print("     gives the tightest margin. TPU 85A at 65 MPa would")
    print("     give:")
    for e in (190.0, 120.0, 85.0, 65.0):
        s = (n * math.radians(lay.dtheta_deg) / total_target) ** 0.25
        shape = []
        for j in range(n):
            u = lay.unit(j)
            m = tensions[j] * u.cable_hole_r
            shape.append((4.0 * m * u.length
                          / (math.pi * e * math.radians(lay.dtheta_deg))) ** 0.25)
        rows = []
        for j in range(n):
            u = lay.unit(j)
            r = shape[j] * s
            k = e * math.pi * r ** 4 / 4 / u.length
            m = tensions[j] * u.cable_hole_r
            z = math.pi * r ** 3 / 4.0
            rows.append({"the_stress_mpa": m / z, "the_core_r_mm": r,
                         "the_fits": (r + 0.02) < u.r_out_max})
        worst = max(r["the_stress_mpa"] for r in rows)
        print("       E = %5.0f MPa: the worst stress %6.2f MPa, a"
              " margin %5.2fx, the tip's core %.4f mm%s"
              % (e, worst, YIELD / worst, rows[0]["the_core_r_mm"],
                 "" if all(r["the_fits"] for r in rows) else "  DOES NOT FIT"))
    print()
    print("     (the yield is held at %.0f MPa for all of them, which is" % YIELD)
    print("      conservative for the softer grades -- but it shows the")
    print("      DIRECTION: the softer the core, the safer it is, and")
    print("      the softer it is, the stiffer the ARM is, because the")
    print("      core has to be bigger.)")


if __name__ == "__main__":
    main()
