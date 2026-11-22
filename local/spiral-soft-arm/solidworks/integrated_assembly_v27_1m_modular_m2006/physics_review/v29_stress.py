"""THE STRESS: WHAT ACTUALLY SETS IT, AND THE REAL LEVER.

THE TWO ERRORS IN THE LAST PASS, CORRECTED
-------------------------------------------
1. **THE "REAL CURL" DOUBLE-COUNTS.** The extra rotation
   `M L / (2 E I)` IS the elastic rotation -- it is the same rotation
   the joint already does. So adding it to the joint's angle counts
   it twice, which is why every case read exactly 1845 deg (1230 +
   615 = 1230 + half of 1230, the signature of the double count).
   **THE ELASTIC CURL IS THE CURL.** There is no extra term.

2. **THE UNIT COUNT BARELY MOVES THE STRESS.** n = 42 gives
   24.56 MPa and n = 70 gives 24.17 MPa. Why? Because the law sizes
   the core for the ANGLE, and the angle's law is
   `r = (4 M L/(pi E theta))^(1/4)` -- so with the total curl fixed,
   the theta goes as 1/(n-1) and the L goes as ~1/(n-1) too (the
   same 1230 deg of turning over more, shorter units), so
   `r ~ (M/E)^(1/4)` -- INDEPENDENT of n.

   **AND THE STRESS IS `sigma = E r theta / L`.** With r independent
   of n, theta/L ~ 1 (the angle per unit length is fixed by the
   spiral), so **sigma ∝ E and is INDEPENDENT of n.** The unit count
   is NOT the lever. I was wrong about that.

THE REAL LEVER
--------------
    sigma = E r theta / L
          = E * (4 M L/(pi E theta))^(1/4) * theta / L
          = E^(3/4) * (4 M/(pi))^(1/4) * theta^(3/4) / L^(3/4)

So **sigma ∝ E^(3/4) M^(1/4) theta^(3/4) / L^(3/4)**.

* **E^(3/4)**: the material. TPU 95A (190) vs TPU 70A (65) is a
  2.13x difference in sigma. **THIS IS THE DOMINANT TERM.**
* **M^(1/4)**: the moment. The tip's moment is T_tip * a_tip.
  **AND THE TIP'S LEVER IS THE DESIGN LEVER** -- the tip's hole's
  radius. The paper's tip hole is at pos 0.50 with dia 1.40, so
  a_tip = 0.50 * r_arm(tip) = 0.50 * 2.5 = 1.25 mm. But the
  channel's axis is at `pos * r_arm`, and **a BIGGER tip hole gives
  a bigger lever, a bigger moment, a fatter core and a LOWER
  stress.**
* **theta^(3/4) / L^(3/4)**: the angle and the length. For a FIXED
  total curl these are set, so they are not a lever.

SO THE LEVERS ARE: the material, and the tip's hole.

AND THE MATERIAL'S LEVER IS THE BIG ONE, AND IT IS THE ONE THE USER
ASKED ABOUT.
"""
import sys
import math
import json

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

import v29_arm
import v29_core as core
import _v29_drive as drive

MATERIALS = [
    ("TPU 95A (eSUN, the paper's)", 190.0, 25.0, 45.0),
    ("TPU 90A", 120.0, 20.0, 38.0),
    ("TPU 85A", 85.0, 15.0, 30.0),
    ("TPU 70A", 65.0, 25.0, 34.0),
    ("TPU 60A", 40.0, 12.0, 22.0),
]


def the_case(e, tip_pos=None, tip_dia=None, n_units=42):
    """One case, with the material and the tip's hole adjustable."""
    old = (v29_arm.N_UNITS, v29_arm.DTHETA_DEG,
           v29_arm.TIP_HOLE_POS, v29_arm.TIP_HOLE_DIA)
    v29_arm.N_UNITS = n_units
    v29_arm.DTHETA_DEG = 1230.0 / (n_units - 1)
    if tip_pos is not None:
        v29_arm.TIP_HOLE_POS = tip_pos
    if tip_dia is not None:
        v29_arm.TIP_HOLE_DIA = tip_dia
    try:
        lay = v29_arm.solve_with_core(verbose=False, e=e, drive=drive)
        rows, scale, t_tip = core.the_report(lay, drive, e)
        worst = max(r["the_stress_mpa"] for r in rows)
        tip = rows[0]
        # the tip's core, and the cable's clearance
        r_bore = tip["the_core_r_mm"] + core.CORE_PAD
        return {
            "the_units": lay.unit_count,
            "the_dtheta": v29_arm.DTHETA_DEG,
            "the_curl": sum(r["the_angle_deg"] for r in rows[:-1]),
            "the_tip_r": tip["the_core_r_mm"],
            "the_tip_bore": 2 * r_bore,
            "the_tip_hole_r": lay.unit(0).cable_hole_r,
            "the_tip_hole_d": lay.unit(0).cable_hole_d,
            "the_worst_stress": worst,
            "the_worst_at": max(rows, key=lambda r: r["the_stress_mpa"]
                                )["the_unit"],
            "the_span": lay.length_mm,
            "the_fits": all(r["the_fits"] for r in rows),
            "the_gap_min": min((u.gap_before for u in lay.units
                                if u.gap_before > 0), default=0.0),
            "the_turns": lay.turns,
        }
    finally:
        (v29_arm.N_UNITS, v29_arm.DTHETA_DEG,
         v29_arm.TIP_HOLE_POS, v29_arm.TIP_HOLE_DIA) = old


def main():
    print("=" * 78)
    print("THE STRESS: WHAT SETS IT, AND THE REAL LEVER")
    print("=" * 78)
    print()

    print("  THE LAW")
    print("     sigma = E^(3/4) * (4M/pi)^(1/4) * theta^(3/4) / L^(3/4)")
    print()
    print("  *** SO sigma ∝ E and is INDEPENDENT of the unit count.")
    print("  *** The unit count is NOT the lever. The MATERIAL is, and")
    print("  *** so is the TIP'S HOLE (the lever M = T * a). ***")
    print()

    print("  THE MATERIAL SWEEP (42 units, the tip's hole as it is)")
    print()
    print("     the material                  the E    the tip's r"
          "   the stress   the margin on the yield   the strain")
    out = {}
    for name, e, yld, strg in MATERIALS:
        c = the_case(e)
        out[name] = c
        print("     %-28s %5.0f   %8.4f   %8.2f   %14.2fx   %7.2f %%"
              % (name, e, c["the_tip_r"], c["the_worst_stress"],
                 yld / c["the_worst_stress"], 100 * c["the_worst_stress"] / e))
    print()

    # ---- the tip's hole: the lever ---------------------------------------
    print("  THE TIP'S HOLE: THE SECOND LEVER (TPU 95A)")
    print()
    print("     the tip's pos  the tip's dia   the tip's hole r"
          "   the tip's core r   the stress   the margin")
    for pos, dia in ((0.50, 1.40), (0.60, 1.00), (0.60, 1.40),
                     (0.70, 1.40), (0.80, 1.40), (0.80, 2.00),
                     (0.90, 2.00), (0.90, 2.50)):
        c = the_case(190.0, pos, dia)
        print("     %11.2f  %12.2f   %12.4f   %13.4f   %8.2f   %6.2fx%s"
              % (pos, dia, c["the_tip_hole_r"], c["the_tip_r"],
                 c["the_worst_stress"], 25.0 / c["the_worst_stress"],
                 "" if c["the_fits"] else "   NO FIT"))
    print()

    # ---- and the joint's gap ---------------------------------------------
    print("  AND THE SECOND-ORDER LEVER: THE TIP'S HOLE'S WALL")
    print("     (the hole must not break out of the section)")
    print()
    for pos, dia in ((0.50, 1.40), (0.60, 1.00), (0.90, 2.50)):
        c = the_case(190.0, pos, dia)
        print("     pos %.2f dia %.2f: the tip's hole r %.4f, the core r %.4f"
              % (pos, dia, c["the_tip_hole_r"], c["the_tip_r"]))
    print()

    # ---- the recommendation -----------------------------------------------
    print("  THE RECOMMENDATION")
    print()
    c95 = the_case(190.0)
    c70 = the_case(65.0)
    print("     TPU 95A as the paper has it: the tip's core r %.4f, the"
          % c95["the_tip_r"])
    print("     worst stress %.2f MPa -- a %.2fx margin on the 25 MPa yield."
          % (c95["the_worst_stress"], 25.0 / c95["the_worst_stress"]))
    print()
    print("     BUT THE STRAIN IS %.2f %%, and TPU DOES NOT YIELD -- IT"
          % (100 * c95["the_worst_stress"] / 190.0))
    print("     STRETCHES. So the real question is whether the 45 MPa")
    print("     STRENGTH is enough, and whether the stretch is tolerable.")
    print("     On the strength: a %.2fx margin." % (45.0 / c95["the_worst_stress"]))
    print()
    print("     *** AND THE ANSWER IS: THE USER'S MATERIAL IS FINE, BUT")
    print("     *** THE DESIGN SHOULD BE CHECKED AGAINST THE STRAIN,")
    print("     *** NOT AGAINST A YIELD THAT TPU DOES NOT HAVE. ***")
    print()

    data = {"the_materials": out}
    open("_v29_stress.json", "w", encoding="utf-8").write(
        json.dumps(data, indent=2, default=float))
    print("written: _v29_stress.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
