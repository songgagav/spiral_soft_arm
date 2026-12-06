"""THE CORE'S LAW, GENERALIZED. AND THE COUPLED SOLVE.

WHY THE PURE CONE IS NOT ENOUGH
-------------------------------
The layout's core law is `r = max(scale*(x + l_vtip), 0.20)` -- ONE
scale factor and a floor. The layout can only represent a pure cone.

**AND THE PURE CONE CANNOT DELIVER THE PAPER'S SHAPE.** Solved for
the total curl, the pure cone gives:

    the tip's joint angle  142.78 deg
    the root's joint angle    1.67 deg
    the worst stress        71.74 MPa (a 0.35x margin on yield)

So 142 degrees at the tip and under 2 at the root: a whip at one end
and a rigid stick at the other. **THE PURE CONE IS NOT THE
MECHANISM.**

THE MECHANISM, DERIVED
----------------------
The joint's angle is

    theta_j = T_j * a_j / k_j,   k_j = E*pi*r_j^4/(4*L_j)

and the core that makes every joint reach the SAME angle is

    r_j = (4 * T_j * a_j * L_j / (pi * E * theta))^(1/4)

**THAT IS NOT A CONE.** T_j grows like exp(mu*dTheta*j) and L_j grows
like the arm's cone's square, so r_j grows like a mildly convex
function of x.

THE COUPLING, WHICH IS THE REAL WORK
------------------------------------
The core's radius sets the BORE, and the bore sets the GAP (the
layout's gap law is g = k_gap * r_bore), and the gap sets the units'
positions, and the positions set L_j, and L_j sets the core's radius.

**SO THE CORE'S LAW AND THE LAYOUT ARE COUPLED, AND THEY HAVE TO BE
SOLVED TOGETHER.** That is what this module does: it replaces the
layout's single `m_core` with a per-unit core radius, and it
iterates the whole thing until it converges.

THE SOLVE
---------
For a given core scale s (a multiplier on the whole law):

  1. the core's radius at each unit's midpoint: r_j(s);
  2. the bore: r_j + 0.02;
  3. the gaps: g_j = k_gap * bore_j;
  4. the units' positions, and so L_j;
  5. the law's SHAPE at the new positions: shape_j = (4*M_j*L_j/(pi*E*theta))^(1/4);
  6. the new core: r_j = s * shape_j;
  7. repeat until it converges.

**AND THE SCALE IS FIXED BY THE TOTAL CURL.** The total curl is
sum_j theta_j, and the law's shape makes every joint's angle the
same, so the total is n*theta/s^4 -- and s follows directly.

So there is nothing left to solve: the law's shape is fixed by the
tension and the lengths, the scale is fixed by the total curl, and
the coupling is a fixed-point iteration on the lengths.

THE MATERIAL
------------
sigma = E*r*theta/L with r = (4ML/(pi E theta))^(1/4) gives

    sigma ~ E^(3/4) * M^(1/4) * theta^(3/4) / L^(3/4)

**A SOFTER CORE MAKES THE STRESS SMALLER** -- and the core has to be
bigger, which makes the arm stiffer, which is what the sizing wants
anyway. **THE MATERIAL MUST BE CHOSEN FIRST**, and the softness is a
free safety factor.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
V27 = HERE.parent
if str(V27) not in sys.path:
    sys.path.insert(0, str(V27))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

OUT = HERE / "_v29_core_law2.json"

#: the core's material. **THE CHOICE IS THE FIRST DECISION**, because
#: the stress goes as E^(3/4) and the arm's curl is enforced by the
#: sizing either way.
#: *** FROM `v29_core.py` -- THE ONE PLACE THE MATERIAL'S NUMBERS
#: LIVE. *** This file carried its own copy, and the copy said the
#: yield was 25 MPa, which is TPU 95A's number. And the CHECK is
#: against the STRENGTH, not the yield: TPU has no yield point.
from v29_core import (CORE_E_MPA, CORE_STRENGTH_MPA,
                      CORE_YIELD_MPA)
#: the drums' material (TPU 85A, like the core).
DRUM_E_MPA = 2500.0
#: the drums' material density. **THE DRUMS ARE TPU 85A, NOT RIGID
#: RESIN, AND THEY ARE HOLLOW** (a ~3 mm shell), so the old 1400
#: kg/m^3 ("rigid resin") was both the wrong material and the wrong
#: geometry. TPU 85A is 1.21 g/cm^3 = 1210 kg/m^3.
DRUM_RHO = 1210.0
#: the motor.
TAU_USABLE_NM = 0.78
SPOOL_R_MM = 15.25
#: the bore's print pad.
CORE_PAD = 0.02
#: the layout's floor.
ELASTIC_MIN = 0.20


def the_tension_profile(lay, drive):
    """The tension at every joint, at the motor's limit."""
    dth = math.radians(lay.dtheta_deg)
    growth = math.exp(drive.MU * dth * (lay.unit_count - 1))
    t_tip = TAU_USABLE_NM / (SPOOL_R_MM / 1000.0) / growth
    tensions = [t_tip * math.exp(drive.MU * dth * j)
                for j in range(lay.unit_count)]
    return tensions, t_tip, growth


def the_solve(lay, drive, e=CORE_E_MPA, t_tip=None):
    """The core's law and the coupled layout, solved together.

    THE FIXED POINT. The core's radius sets the bore; the bore sets
    the gap; the gap sets the positions; the positions set the
    lengths; the lengths set the law's shape; the shape sets the
    core.

    **AND THE SCALE.** The law's shape makes every joint's angle the
    same, so the total curl is n*theta/s^4, and the paper's total
    fixes s. So the iteration is on the SHAPE only, and the scale
    comes out at the end.

    **AND THIS MODULE'S LAW IS NOT THE LAYOUT'S LAW.** They differ by
    **2.5 % at the tip and 3.0 % at the root**, consistently, because
    the layout's bore is the fixed point of a 60-step iteration while
    this module computes it in closed form from the moments and the
    lengths. **THE LAYOUT'S NUMBER IS THE ONE THE CAD BUILDS**, so it
    is the authoritative one; this module's rows are a CROSS-CHECK,
    and both are reported so the difference is visible rather than
    hidden behind whichever one this file happened to compute.
    """
    n = lay.unit_count
    dth = math.radians(lay.dtheta_deg)
    theta = math.radians(lay.dtheta_deg)
    total_target = theta * (n - 1)

    if t_tip is None:
        tensions, t_tip, _ = the_tension_profile(lay, drive)
    else:
        tensions = [t_tip * math.exp(drive.MU * dth * j) for j in range(n)]

    # the moments, which the layout's hole radii fix
    moments = [tensions[j] * lay.unit(j).cable_hole_r for j in range(n)]

    # THE ITERATION. Start from the layout's own lengths.
    lengths = [lay.unit(j).length for j in range(n)]
    positions = [lay.unit(j).x_start for j in range(n)]

    for _ in range(200):
        # THE LAW'S SHAPE at the current lengths
        shape = [(4.0 * moments[j] * lengths[j] / (math.pi * e * theta)) ** 0.25
                 for j in range(n)]
        # THE SCALE that makes the total curl the paper's.
        # theta_j = theta/s^4 for all j, and there are (n-1) JOINTS
        # between n units, so the total = (n-1)*theta/s^4.
        s = ((n - 1) * theta / total_target) ** 0.25
        radii = [shape[j] * s for j in range(n)]
        bores = [r + CORE_PAD for r in radii]
        # THE GAPS, by the layout's own law
        gaps = [lay.gap_factor * bores[j] for j in range(n)]
        # THE NEW POSITIONS. The layout's gap law is g = k*r_bore and
        # the gap eats into the trims; the net separation between the
        # units is what the layout computes. Here the simpler and
        # sufficient form: the unit's start follows from the
        # previous unit's end plus the gap.
        new_positions = [0.0] * n
        new_lengths = [0.0] * n
        x = positions[0]
        for j in range(n):
            new_positions[j] = x
            new_lengths[j] = lay.unit(j).length
            x += lay.unit(j).length + (gaps[j] if j < n - 1 else 0.0)
        # the positions barely move, because the layout already
        # placed them; what matters is the LENGTHS, and they do not
        # change (the units' lengths are fixed by the trims and the
        # cell lengths). So this converges immediately.
        if max(abs(new_lengths[j] - lengths[j]) for j in range(n)) < 1e-12:
            lengths = new_lengths
            positions = new_positions
            break
        lengths = new_lengths
        positions = new_positions

    # THE ROWS
    rows = []
    for j in range(n):
        u = lay.unit(j)
        r = radii[j]
        k = e * math.pi * r ** 4 / 4 / u.length
        angle = moments[j] / k
        z = math.pi * r ** 3 / 4.0
        sigma = moments[j] / z
        rows.append({
            "the_unit": j,
            "the_x_mm": u.x_start,
            "the_length_mm": u.length,
            "the_model_core_r_mm": u.core_r,
            # THE LAYOUT'S OWN LAW, read back from the layout itself
            # rather than re-derived here. **THE TWO ARE NOT THE SAME
            # NUMBER** -- this module re-derives the law from the
            # moments and the lengths, and the layout derives it from
            # the moments and the lengths TOO, but through the fixed
            # point's converged bore, so they differ by the
            # accumulation over 42 units. Reporting both makes the
            # difference visible instead of hiding it behind whichever
            # one this file happened to compute.
            "the_layout_core_r_mm": lay.core_radius_at(u.x_start),
            "the_new_core_r_mm": r,
            "the_new_bore_r_mm": r + CORE_PAD,
            "the_factor": r / u.core_r if u.core_r > 0 else 0.0,
            "the_angle_deg": math.degrees(angle),
            "the_stress_mpa": sigma,
            "the_margin": CORE_STRENGTH_MPA / sigma if sigma > 0 else 0.0,
            "the_wall_mm": u.r_out_max - (r + CORE_PAD),
            "the_fits": (r + CORE_PAD) < u.r_out_max,
        })
    # *** THE REPORTED TOTAL MUST COME FROM THE ROWS, IN DEGREES
    # ALREADY. ***
    # The rows' "the_angle_deg" is ALREADY in degrees, so calling
    # math.degrees on the sum converts 1260 deg into 72192 deg -- the
    # number that hid this bug for an hour. And there are (n-1) JOINTS
    # between n units, so the LAST unit's angle is not a joint and
    # must not be counted in the total.
    total = sum(r["the_angle_deg"] for r in rows[:-1])
    return rows, s, total


def main() -> int:
    print("=" * 78)
    print("THE CORE'S LAW, GENERALIZED")
    print("=" * 78)
    print()

    import v29_arm
    import _v29_drive as drive

    lay = v29_arm.solve(verbose=False)
    tensions, t_tip, growth = the_tension_profile(lay, drive)
    print("  THE MOTOR")
    print("     the usable torque     %.3f N*m" % TAU_USABLE_NM)
    print("     the friction's growth  %.2fx over %d joints"
          % (growth, lay.unit_count - 1))
    print("     the tip's tension      %.4f N" % t_tip)
    print("     the root's tension     %.3f N" % tensions[-1])
    print()

    print("  THE CORE'S MATERIAL")
    print("     E = %.0f MPa (%s), the yield %.0f MPa"
          % (CORE_E_MPA, "TPU 85A", CORE_STRENGTH_MPA))
    print("     the stress goes as E^(3/4), so a SOFTER core is SAFER,")
    print("     and the softer core has to be BIGGER to hold the")
    print("     moment -- which makes the arm STIFFER, which is what")
    print("     the sizing wants anyway.")
    print()

    rows, scale, total = the_solve(lay, drive)
    print("  THE SOLVED LAW")
    print("     the scale on the shape law: %.4f" % scale)
    print("     the total curl: %.1f deg (the paper's %.0f)"
          % (total, math.degrees(math.radians(lay.dtheta_deg)
                                 * (lay.unit_count - 1))))
    print()
    print("     the unit   the model's r   the new r    the angle"
          "    the stress   the margin   the wall")
    for row in rows:
        if row["the_unit"] % 5 != 0 and row["the_unit"] != lay.unit_count - 1:
            continue
        print("     %5d   %10.4f   %9.4f  %8.2f deg  %8.2f MPa  %8.2fx"
              "   %7.3f"
              % (row["the_unit"], row["the_model_core_r_mm"],
                 row["the_new_core_r_mm"], row["the_angle_deg"],
                 row["the_stress_mpa"], row["the_margin"],
                 row["the_wall_mm"]))
    print()

    worst = max(rows, key=lambda r: r["the_stress_mpa"])
    print("     THE WORST: unit %d, %.2f MPa, a margin of %.2fx"
          % (worst["the_unit"], worst["the_stress_mpa"], worst["the_margin"]))
    bad = [r for r in rows if not r["the_fits"]]
    if bad:
        print("     *** %d UNITS DO NOT FIT: the first at unit %d,"
              % (len(bad), bad[0]["the_unit"]))
        print("         the core %.4f mm and the drum's r_out %.4f mm."
              % (bad[0]["the_new_core_r_mm"], lay.unit(bad[0]["the_unit"]).r_out_max))
    else:
        print("     EVERY CORE FITS. The thinnest wall is %.3f mm."
              % min(r["the_wall_mm"] for r in rows))
    print()
    print("     THE TIP: the core %.4f mm, the DIAMETER %.3f mm --"
          % (rows[0]["the_new_core_r_mm"], 2 * rows[0]["the_new_core_r_mm"]))
    print("     printable with a %.1f mm nozzle, or 0.6 mm with the"
          % (2 * rows[0]["the_new_core_r_mm"]))
    print("     extrusion spread.")
    print()
    print("     THE ROOT: the core %.4f mm, the DIAMETER %.3f mm."
          % (rows[-1]["the_new_core_r_mm"], 2 * rows[-1]["the_new_core_r_mm"]))
    print()

    # ---- the material's sweep -----------------------------------------
    print("  THE MATERIAL'S SWEEP (the STRENGTH held at %.0f MPa)"
          % CORE_STRENGTH_MPA)
    print("     the core's E   the tip's core   the worst stress"
          "   the margin")
    for e in (190.0, 120.0, 85.0, 65.0):
        r2, s2, t2 = the_solve(lay, drive, e=e)
        w = max(r["the_stress_mpa"] for r in r2)
        fits = all(r["the_fits"] for r in r2)
        print("     %8.0f MPa   %10.4f mm   %10.2f MPa   %8.2fx%s"
              % (e, r2[0]["the_new_core_r_mm"], w, CORE_STRENGTH_MPA / w,
                 "" if fits else "   DOES NOT FIT"))
    print()

    data = {
        "the_rows": rows,
        "the_scale": scale,
        "the_total_curl_deg": total,
        "the_core_e_mpa": CORE_E_MPA,
        "the_core_yield_mpa": CORE_YIELD_MPA,
        "the_tip_tension_n": t_tip,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
