"""THE CORE'S LAW: DOES IT FIT THE LAYOUT'S SINGLE SCALE FACTOR?

THE LAYOUT'S FORM
-----------------
`core_radius_at(x) = max(core_scale * (x + l_vtip), ELASTIC_MIN_HALF_THICK)`

**ONE SCALE FACTOR AND A FLOOR.** So the core is a pure cone from the
tip, floored at 0.20 mm.

**AND THE RE-DERIVED LAW IS NOT A PURE CONE.** It goes as
(M_j * L_j)^(1/4), and M_j = T_j * a_j grows like exp(mu*j), while
L_j grows like the cone's square. So the law is a mildly convex
function of x, not a straight line.

**SO THE QUESTION IS: DOES THE PURE CONE -- WHICH THE LAYOUT CAN
REPRESENT -- COME CLOSE ENOUGH?**

This is the practical question, and it has to be asked with the
numbers, because the layout's machinery only knows about one scale
factor. If the pure cone is within a few percent of the re-derived
law's behaviour, the layout needs one number changed. If not, the
layout needs its core law generalised.

AND THE TWO NUMBERS THAT MATTER
-------------------------------
  * THE TOTAL CURL, which must be the paper's 1230 deg.
  * THE WORST STRESS, which must be under the material's yield with
    a margin.

BOTH ARE COMPUTED FOR THE PURE CONE, WITH THE SCALE SOLVED FROM THE
TOTAL CURL.

**AND THE TIP'S FLOOR MATTERS.** The layout floors the core at 0.20
mm, and the re-derived law's tip is 0.67 mm, so the floor is not
active. But if the pure cone wants a tip below 0.20 mm, the floor
bites and the law is not representable.

THE MATERIAL
------------
The stress goes as E^(3/4), so the material is a real lever:
TPU 95A (190 MPa) gives 1.14x, TPU 85A (85 MPa) gives 2.09x.

**AND HERE IS THE KEY INSIGHT ABOUT THE MATERIAL: A SOFTER CORE
MATERIAL MAKES THE ARM STIFFER, BECAUSE THE CORE HAS TO BE BIGGER
TO HOLD THE MOMENT. THAT IS BACKWARDS FROM THE INTUITION.**

The intuition is that a softer core makes a floppier arm. It does --
but the sizing says the core must be BIGGER to hold the moment, and a
bigger core is stiffer. So the arm's total compliance is set by the
SIZING, not by the material: the sizing enforces the paper's curl.

**WHICH MEANS THE CORE'S LAW IS A FUNCTION OF THE MATERIAL, AND THE
MATERIAL MUST BE CHOSEN FIRST.**
"""
import sys
import json
import math

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

import v29_arm
import _v29_drive as drive

YIELD = 25.0
TAU = 0.78
SPOOL_R = 15.25
ELASTIC_MIN = 0.20
CORE_PAD = 0.02


def the_pure_cone(lay, e, t_tip):
    """The pure cone's scale, solved from the total curl.

    THE PURE CONE'S TIP RADIUS IS THE SCALE TIMES l_vtip. So THE
    SCALE IS THE TIP RADIUS OVER l_vtip, and the total curl is a
    FUNCTION OF THE SCALE -- so a simple root-find gives the tip
    radius that makes the total curl the paper's.
    """
    n = lay.unit_count
    dth = math.radians(lay.dtheta_deg)
    tensions = [t_tip * math.exp(drive.MU * dth * j) for j in range(n)]
    target = math.radians(lay.dtheta_deg) * (n - 1)

    def the_total(tip_r):
        scale = tip_r / lay.l_vtip_mm
        total = 0.0
        for j in range(n):
            u = lay.unit(j)
            r = max(scale * (u.x_start + lay.l_vtip_mm), ELASTIC_MIN)
            k = e * math.pi * r ** 4 / 4 / u.length
            total += tensions[j] * u.cable_hole_r / k
        return total

    # the total DECREASES as the tip radius grows, so a bisection
    # works: find tip_r where the_total == target.
    lo, hi = 0.05, 5.0
    if the_total(hi) > target:
        return None, None, "the target curl is unreachable: even a 5 mm"
    if the_total(lo) < target:
        return None, None, "the target curl is unreachable: even a 0.05 mm"
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if the_total(mid) > target:
            lo = mid
        else:
            hi = mid
    tip_r = 0.5 * (lo + hi)

    # now the rows
    scale = tip_r / lay.l_vtip_mm
    rows = []
    for j in range(n):
        u = lay.unit(j)
        r = max(scale * (u.x_start + lay.l_vtip_mm), ELASTIC_MIN)
        k = e * math.pi * r ** 4 / 4 / u.length
        m = tensions[j] * u.cable_hole_r
        angle = m / k
        z = math.pi * r ** 3 / 4.0
        rows.append({
            "the_unit": j,
            "the_x_mm": u.x_start,
            "the_core_r_mm": r,
            "the_bore_r_mm": r + CORE_PAD,
            "the_angle_deg": math.degrees(angle),
            "the_stress_mpa": m / z,
            "the_margin": YIELD / (m / z),
            "the_wall_mm": u.r_out_max - (r + CORE_PAD),
            "the_fits": (r + CORE_PAD) < u.r_out_max,
        })
    return rows, the_total(tip_r), None


def main():
    lay = v29_arm.solve(verbose=False)
    n = lay.unit_count
    dth = math.radians(lay.dtheta_deg)
    t_tip_max = TAU / (SPOOL_R / 1000.0) / math.exp(
        drive.MU * dth * (n - 1))
    target_deg = math.degrees(math.radians(lay.dtheta_deg) * (n - 1))

    print("=" * 76)
    print("THE PURE CONE, WITH THE SCALE SOLVED FROM THE CURL")
    print("=" * 76)
    print()
    print("  the motor's tip tension: %.4f N" % t_tip_max)
    print("  the paper's total curl:  %.0f deg" % target_deg)
    print("  the layout's core law: r = max(scale*(x + %.4f), %.2f)"
          % (lay.l_vtip_mm, ELASTIC_MIN))
    print()

    results = {}
    for e, name in ((190.0, "TPU 95A"), (120.0, "TPU 95A, softer print"),
                    (85.0, "TPU 85A"), (65.0, "TPU 70A")):
        rows, total, err = the_pure_cone(lay, e, t_tip_max)
        if err:
            print("  E = %5.0f MPa (%s): %s" % (e, name, err))
            continue
        worst = max(r["the_stress_mpa"] for r in rows)
        fits = all(r["the_fits"] for r in rows)
        print("  E = %5.0f MPa (%-22s)" % (e, name))
        print("      the tip's core r %.4f mm (a %.3f mm diameter)"
              % (rows[0]["the_core_r_mm"], 2 * rows[0]["the_core_r_mm"]))
        print("      the total curl %.1f deg (the target %.0f)"
              % (math.degrees(total), target_deg))
        print("      the worst stress %.2f MPa, a margin %.2fx"
              % (worst, YIELD / worst))
        print("      the tip's joint angle %.2f deg, the root's %.2f deg"
              % (rows[0]["the_angle_deg"], rows[-1]["the_angle_deg"]))
        print("      the thinnest wall %.3f mm, every core fits: %s"
              % (min(r["the_wall_mm"] for r in rows), fits))
        print()
        results[name] = {"the_e_mpa": e, "the_rows": rows,
                         "the_total_deg": math.degrees(total),
                         "the_worst_mpa": worst}

    print("  THE COMPARISON WITH THE MODEL")
    print("     the model's core: the tip r %.4f mm, the root r %.4f mm"
          % (lay.core_r_tip, lay.core_r_root))
    print("     the model's core reaches 30 deg at the tip at a tension")
    u0 = lay.unit(0)
    t_30 = (math.radians(lay.dtheta_deg) * 190.0 * math.pi
            * lay.core_r_tip ** 4 / 4 / u0.length / u0.cable_hole_r)
    print("     of %.4f N -- and the motor can deliver %.4f N."
          % (t_30, t_tip_max))
    print()
    print("     *** SO THE MODEL'S CORE IS NOT MERELY TOO THIN. AT THE")
    print("     MOTOR'S TENSION IT IS %dx OVER THE PAPER'S ANGLE. ***"
          % round(t_tip_max / t_30))
    print()
    print("     THE ARM AS MODELLED IS A WHIP, NOT AN ARM.")
    print()

    open("_v29_core_cone.json", "w", encoding="utf-8").write(
        json.dumps(results, indent=2, default=float))
    print("written: _v29_core_cone.json")


if __name__ == "__main__":
    main()
