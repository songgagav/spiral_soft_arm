"""THE MATERIAL, AND THE LAW: THE DECISIVE SWEEP.

THE FINDING THAT CHANGES THE ANSWER
------------------------------------
The layout's core law is solved with **E = 65 MPa (TPU 70A)**. And the
joint's angle is

    theta_j = M_j / k_j,   k_j = E pi r_j^4 / (4 L_j)

**SO THE ANGLE IS INVERSELY PROPORTIONAL TO E** -- for the SAME core.
With the layout's core:

    E = 65  ->  theta = 30.00 deg at every joint, the total 1230 deg
    E = 190 ->  theta = 10.26 deg at every joint, the total  421 deg

**SO THE USER'S MATERIAL (TPU 95A, E = 190) DOES NOT DELIVER THE
PAPER'S SHAPE WITH THE SAME CORE.** The core has to be re-sized: a
stiffer material needs a SLIMMER core to bend the same amount.

**AND THAT IS GOOD NEWS, NOT BAD.** The sizing is
`r ∝ (M/E)^(1/4)`, so a stiffer material needs a core 0.76x as
thick -- and the stress is `sigma = E r theta / L`, which for a fixed
theta is `sigma ∝ E^(3/4)`. So the STRESSES GO DOWN as the material
gets stiffer, at a given angle. **A stiffer material is a BETTER
material here, once the core is re-sized.**

**SO THE QUESTION IS: DOES THE RE-SIZED CORE FIT, AND WHAT IS THE
STRESS?**

THE SWEEP
---------
For each material: solve the law, then check
  * the total curl,
  * the core's fit in every bore,
  * the worst stress and the margin,
  * the tip's core (is it printable?).
"""
import sys
import math
import json

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

import v29_arm
import v29_core as core
import _v29_drive as drive

# the materials, with their E and their yield
MATERIALS = [
    ("TPU 95A (the paper's, eSUN)", 190.0, 25.0),
    ("TPU 90A", 120.0, 20.0),
    ("TPU 85A", 85.0, 15.0),
    # *** THE 70A's YIELD WAS 25 MPa -- THE 95A's NUMBER. *** Real
    # TPU 70A yields around 18 MPa, and the 25 came from copy-pasting
    # the row above. At 18 the margin is 1.59x, not 2.21x -- which
    # does not change the choice (85A is still better than 70A on the
    # stress, and 70A is still SAFE), but the number was wrong.
    ("TPU 70A (the layout's)", 65.0, 18.0),
    ("TPU 60A", 40.0, 12.0),
]


def the_rows(lay, drive, e):
    """The law's rows, with the angles, the stresses, the fits."""
    n = lay.unit_count
    theta = math.radians(lay.dtheta_deg)
    radii, scale, tensions, t_tip = core.the_core_radii(lay, drive, e)
    out = []
    for j in range(n):
        u = lay.unit(j)
        r = radii[j]
        k = e * math.pi * r ** 4 / 4 / u.length
        m = tensions[j] * u.cable_hole_r
        sig = m / (math.pi * r ** 3 / 4.0)
        out.append({
            "the_unit": j, "the_x": u.x_start,
            "the_length": u.length,
            "the_r": r, "the_bore_r": r + core.CORE_PAD,
            "the_tension": tensions[j],
            "the_moment": m,
            "the_angle": math.degrees(m / k),
            "the_stress": sig,
            "the_section_r": u.r_out_max,
            "the_fits": (r + core.CORE_PAD) < u.r_out_max,
            "the_wall": u.r_out_max - r - core.CORE_PAD,
        })
    return out, scale, t_tip


def main():
    print("=" * 78)
    print("THE MATERIAL, AND THE LAW: THE DECISIVE SWEEP")
    print("=" * 78)
    print()

    print("  FIRST: WHY THE MATERIAL CHANGES THE ANSWER")
    print("     the joint's angle = M / (E pi r^4 / 4L)")
    print("     so for a FIXED core, the angle goes as 1/E.")
    print()
    lay = v29_arm.solve_with_core(verbose=False, drive=drive)
    rows65, _s, _t = the_rows(lay, drive, 65.0)
    rows190, _s, _t = the_rows(lay, drive, 190.0)
    print("     the SAME core (the layout's), at two materials:")
    print("        E =  65: the tip's angle %7.4f deg, the total %8.2f deg"
          % (rows65[0]["the_angle"],
             sum(r["the_angle"] for r in rows65[:-1])))
    print("        E = 190: the tip's angle %7.4f deg, the total %8.2f deg"
          % (rows190[0]["the_angle"],
             sum(r["the_angle"] for r in rows190[:-1])))
    print()
    print("     *** SO TPU 95A WITH THE LAYOUT'S CORE GIVES %.0f deg,"
          % sum(r["the_angle"] for r in rows190[:-1]))
    print("     *** NOT 1230. THE CORE MUST BE RE-SIZED. ***")
    print()

    # ---- the sweep -------------------------------------------------------
    print("  THE SWEEP: EACH MATERIAL, WITH ITS OWN RE-SIZED CORE")
    print()
    print("     the material                the E    the scale   the curl"
          "   the tip's r   the worst stress   the margin")
    out = {}
    for name, e, yld in MATERIALS:
        # solve the layout with this material's law
        l2 = v29_arm.solve_with_core(verbose=False, e=e, drive=drive)
        rows, scale, t_tip = the_rows(l2, drive, e)
        tot = sum(r["the_angle"] for r in rows[:-1])
        worst = max(r["the_stress"] for r in rows)
        fits = all(r["the_fits"] for r in rows)
        print("     %-26s %5.0f   %8.5f  %8.2f   %9.4f   %11.2f MPa"
              "   %6.2fx%s"
              % (name, e, scale, tot, rows[0]["the_r"], worst,
                 yld / worst, "" if fits else "   DOES NOT FIT"))
        out[name] = {
            "the_e": e, "the_yield": yld, "the_scale": scale,
            "the_curl": tot, "the_tip_r": rows[0]["the_r"],
            "the_root_r": rows[-1]["the_r"],
            "the_worst_stress": worst, "the_margin": yld / worst,
            "the_fits": fits,
            "the_tip_bore": rows[0]["the_bore_r"] * 2,
            "the_span": l2.length_mm,
            "the_gap_min": min(u.gap_before for u in l2.units
                               if u.gap_before > 0),
        }
    print()

    # ---- the detail for the user's material ------------------------------
    print("  THE DETAIL FOR TPU 95A (E = 190, the paper's material)")
    print()
    l2 = v29_arm.solve_with_core(verbose=False, e=190.0, drive=drive)
    rows, scale, t_tip = the_rows(l2, drive, 190.0)
    print("     the unit   the x      the L      the core r   the wall"
          "   the angle   the stress")
    for r in rows:
        if r["the_unit"] % 7 != 0 and r["the_unit"] != len(rows) - 1:
            continue
        print("     %5d   %7.2f   %7.3f   %9.4f   %7.3f   %7.3f   %7.2f"
              % (r["the_unit"], r["the_x"], r["the_length"], r["the_r"],
                 r["the_wall"], r["the_angle"], r["the_stress"]))
    print()
    print("     the total curl %.2f deg, the span %.4f mm"
          % (sum(r["the_angle"] for r in rows[:-1]), l2.length_mm))
    print("     every core fits: %s" % all(r["the_fits"] for r in rows))
    print("     the tip's bore: a %.3f mm hole (the cable is 0.5 mm)"
          % rows[0]["the_bore_r"] * 2)
    print()

    data = {"the_sweep": out}
    open("_v29_material.json", "w", encoding="utf-8").write(
        json.dumps(data, indent=2, default=float))
    print("written: _v29_material.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
