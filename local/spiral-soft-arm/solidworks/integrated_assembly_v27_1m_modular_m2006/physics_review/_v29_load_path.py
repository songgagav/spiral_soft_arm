"""THE ARM's LOAD PATH, AND WHAT THE MERGE DOES TO THE CURL.

THE FINDING THAT STARTED THIS
-----------------------------
The core sits in each drum's bore with a 0.02 mm CLEARANCE, and the
drums do not touch each other (both measured: 0.0000 mm^3 of boolean
intersection). So in the arm AS BUILT:

    the cables -> the drum's shell -> ...nothing...
    the core   -> ...nothing...

*** THE ARM HAS NO LOAD PATH. *** Every drum is a loose barrel on a
rod that floats in its bore, and the segments are bags of loose
barrels.

THE TWO COHERENT ARCHITECTURES, AND WHAT EACH CURLS
----------------------------------------------------
(A) THE CORE IS A SEPARATE PART AND IS NOT BONDED.
    The core is a free tapered rod; the drums are loose on it. The
    arm's bending stiffness is the core's, and the law
    k = E*I_core/L_UNIT describes it. BUT the load never reaches the
    core, so the core's stiffness is not the arm's stiffness. The
    arm's actual stiffness is ~nothing.

(B) THE CORE IS MERGED INTO THE DRUMS (option 1, the author's way).
    Now the load path exists: the core is continuous with the drum.
    BUT THE FLEXURE MOVES. Over a drum's length the section is the
    COMPOSITE of the drum's wall and the core, and the drum's wall
    (3 mm at r = 60 mm) has ~440x the second moment of the core
    (r = 8.7 mm). So the merged drum is effectively RIGID, and ALL
    the flexure is in the GAPS, where only the core is present:

        k_joint = E*I_core / L_GAP      <-- NOT L_UNIT

    And L_GAP is 10.5 .. 14.7 times smaller than L_UNIT.

THIS SCRIPT COMPUTES BOTH, AND SOLVES THE FIXED POINT.

THE FIXED POINT
---------------
The gap is derived from the bore:  g = 2*r_bore*tan(dTheta/2).
So a smaller core gives a smaller bore gives a SMALLER GAP gives a
smaller core again. With r_core^4 ~ M*L_gap and L_gap ~ r_core, the
law has a fixed point, and this script finds it.

Run:  python.exe -X utf8 _v29_load_path.py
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
sys.path.insert(0, str(HERE))

E = 85.0
STRENGTH = 35.0
SAFETY = 2.0
MU = 0.12
TAU = 0.78
SPOOL_R = 15.25
DTHETA = 30.0


def the_tensions(n):
    dth = math.radians(DTHETA)
    growth = math.exp(MU * dth * (n - 1))
    t_tip = TAU / (SPOOL_R / 1000.0) / growth
    return [t_tip * math.exp(MU * dth * j) for j in range(n)], t_tip


def the_curl(lay, rows, use_gap):
    """The total curl, with the flexure in the gaps or over the units."""
    total = 0.0
    for j in range(lay.unit_count):
        u = lay.unit(j)
        r = rows[j]["the_core_r_mm"]
        i = math.pi * r ** 4 / 4.0
        m = rows[j]["the_moment_nmm"]
        if use_gap:
            g = u.gap_before if j > 0 else u.length
            k = E * i / max(g, 1e-9)
        else:
            k = E * i / u.length
        total += math.degrees(m / k)
    return total


def main() -> int:
    import v29_arm
    import v29_core

    print("=" * 78)
    print("THE ARM's LOAD PATH, AND THE MERGED ARCHITECTURE's CURL")
    print("=" * 78)
    print()

    lay = v29_arm.solve_with_core(verbose=False)
    rows, _, _ = v29_core.the_report(lay)
    n = lay.unit_count
    tensions, t_tip = the_tensions(n)

    print("  THE ARCHITECTURE AS IT STANDS")
    print("     the core is in a 0.02 mm CLEARANCE bore, and the drums")
    print("     do not touch. Measured: 0.0000 mm^3 on both.")
    print("     *** SO THE ARM AS BUILT HAS NO LOAD PATH. ***")
    print()
    print("  THE TWO CURLS, FROM THE SAME CORE")
    print("     %-34s %12s %12s"
          % ("where the flexure is", "the curl", "vs the paper"))
    c_unit = the_curl(lay, rows, use_gap=False)
    c_gap = the_curl(lay, rows, use_gap=True)
    print("     %-34s %12.2f %11.2f %%"
          % ("over the UNIT (the core law)", c_unit,
             100.0 * (c_unit - 1230.0) / 1230.0))
    print("     %-34s %12.2f %11.2f %%"
          % ("in the GAP (the merged arm)", c_gap,
             100.0 * (c_gap - 1230.0) / 1230.0))
    print()
    print("     *** SO MERGING THE CORE DOES NOT KEEP THE CURL. ***")
    print("     *** IT IS 13x TOO STIFF, BECAUSE THE DRUM's WALL IS")
    print("     *** ~440x THE CORE's SECOND MOMENT. ***")
    print()

    print("  THE FIXED POINT: a core sized for the FLEXURE LENGTH")
    print("     r_core^4 ~ M * L_flex, and L_flex ~ L_gap ~ r_bore")
    print("     ~ r_core. So the law has a fixed point; this finds it.")
    print()
    print("     %-5s %9s %9s %9s %9s %9s %9s"
          % ("iter", "the scale", "the tip r", "the root r",
             "the curl", "the stress", "the gap"))
    best = None
    for it in range(40):
        gaps = [u.gap_before for u in lay.units]
        holes = [u.cable_hole_r for u in lay.units]
        dth = math.radians(DTHETA)
        theta = math.radians(DTHETA)
        moments = [tensions[j] * holes[j] for j in range(n)]

        def law(lengths, hole_rs=None, _g=gaps, _mom=moments):
            if hole_rs is None:
                hole_rs = holes
            sh = [(4.0 * _mom[j] * max(_g[j], 0.05) / (math.pi * E * theta))
                  ** 0.25 for j in range(n)]
            return list(sh)

        lay2 = v29_arm.solve(verbose=False, core_law=law)
        rs = [lay2.core_radius_at(lay2.unit(j).mid) for j in range(n)]
        tot = 0.0
        worst = 0.0
        for j in range(n):
            u = lay2.unit(j)
            r = rs[j]
            i = math.pi * r ** 4 / 4.0
            g = u.gap_before if j > 0 else u.length
            k = E * i / max(g, 1e-9)
            m = tensions[j] * u.cable_hole_r
            tot += math.degrees(m / k)
            z = math.pi * r ** 3 / 4.0
            worst = max(worst, m / z)
        lay = lay2
        gapmin = min(u.gap_before for u in lay.units[1:])
        gapmax = max(u.gap_before for u in lay.units[1:])
        print("     %-5d %9s %9.4f %9.4f %9.2f %9.2f %9.4f"
              % (it, "-", rs[0], rs[-1], tot, worst, gapmax))
        if best is not None and abs(tot - best[0]) < 1e-4:
            break
        best = (tot, rs, worst, gapmax, gapmin)
    print()
    tot, rs, worst, gapmax, gapmin = best
    print("  THE FIXED POINT")
    print("     the tip's core r      %.4f mm  (the core law: 0.8153 mm)"
          % rs[0])
    print("     the root's core r      %.4f mm  (the core law: 8.7031 mm)"
          % rs[-1])
    print("     the total curl         %.2f deg   (the paper's 1230.00)"
          % tot)
    print("     the worst core stress  %.2f MPa  (margin %.2fx vs %.0f)"
          % (worst, STRENGTH / worst if worst > 0 else 0, STRENGTH))
    print("     the gaps               %.4f .. %.4f mm" % (gapmin, gapmax))
    print()
    ok = worst <= STRENGTH / SAFETY
    if ok:
        print("     *** IT FITS IN TPU 85A ***")
    else:
        target = STRENGTH / SAFETY
        e_new = E * (target / worst) ** (4.0 / 3.0)
        print("     *** IT DOES NOT FIT IN TPU 85A ***")
        print("     the stress is %.2fx over the allowable %.2f MPa."
              % (worst / target, target))
        print("     the E that WOULD fit:  %.2f MPa  (TPU 85A is 85.0)"
              % e_new)
        print("     -> a much softer core material. This is the classic")
        print("        'rigid segments on a soft elastic axis' design.")
    print()

    print("  THE DRUM's WALL vs THE CORE, at the root")
    j = n - 1
    u = lay.unit(j)
    r_core = rs[j]
    r_out = u.r_out_max
    wall = 3.0
    i_core = math.pi * r_core ** 4 / 4.0
    i_wall = math.pi * r_out ** 3 * wall
    print("     the core's I            %12.1f mm^4" % i_core)
    print("     the wall's I (approx)   %12.1f mm^4  (%.0fx the core)"
          % (i_wall, i_wall / i_core if i_core > 0 else 0))
    print("     -> so the merged drum is rigid, and the flexure is in")
    print("        the gap. That is why the merged arm's curl is 13x")
    print("        too small with the core sized for the unit.")
    print()

    out = {
        "the_all_pass": bool(ok),
        "the_curl_the_core_law": c_unit,
        "the_curl_the_merged_arm": c_gap,
        "the_fixed_point_curl_deg": tot,
        "the_fixed_point_tip_core_r_mm": rs[0],
        "the_fixed_point_root_core_r_mm": rs[-1],
        "the_fixed_point_worst_stress_mpa": worst,
        "the_fixed_point_gap_min_mm": gapmin,
        "the_fixed_point_gap_max_mm": gapmax,
        "the_e_that_would_fit_mpa": (E * (STRENGTH / SAFETY / worst) ** (4.0 / 3.0)
                                     if worst > 0 else 0.0),
    }
    (HERE / "_v29_load_path.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v29_load_path.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
