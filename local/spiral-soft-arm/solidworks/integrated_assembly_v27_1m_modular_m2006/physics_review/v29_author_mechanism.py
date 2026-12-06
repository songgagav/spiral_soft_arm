"""WHERE DOES THE ARM ACTUALLY BEND?  THE FLEXURE LENGTH, MEASURED.

THE FINDING THAT CHANGES THE CORE LAW
--------------------------------------
The V29's core law sizes the core so that every joint reaches 30 deg:

    k = E*I_core / L_UNIT      and    M = k * 30deg

**L_UNIT IS THE UNIT's LENGTH (17.6 .. 62.8 mm).** And the arm's
flexure is NOT distributed over the unit: the unit is a rigid barrel
and the arm bends in the GAP between units, where only the bare core
is present. So the flexure length is L_GAP (1.67 .. 4.27 mm), not
L_UNIT.

*** AND THAT IS THE AUTHOR's OWN ARCHITECTURE. *** Measured from his
own STL (三缆软体臂_拓展模型.STL, `_v29_author_bore_probe.py`):

    the bore's radius     ~0.11 * r_out   (the wall is 89 % of the
                                           radius, so the unit is a
                                           rigid barrel)
    the core's radius     the bore's radius, with a PRESS fit
                           (an interference of 0.004 .. 0.048 mm)
    the gap between units 0.536 * r_bore  -- exactly the derived
                                           joint clearance
                                           2*r_bore*tan(dTheta/2)

*** SO THE AUTHOR'S CORE IS A PRESS FIT IN A RIGID BARREL, AND THE
ARM BENDS IN THE GAP. *** Which is what the paper says: "the joint
stiffness can be calculated from Young's modulus and the geometry of
THE ELASTIC LAYER CONNECTING THE UNITS".

THE THREE LAWS, COMPARED
------------------------
(A) THE V29's CURRENT LAW:  k = E*I_core/L_UNIT.
(B) THE CORRECTED LAW:      k = E*I_core/L_GAP.
    These differ by L_UNIT/L_GAP = 10.5 .. 14.7 in STIFFNESS, so the
    same core gives an arm 10-15x FLOPPIER.
(C) THE AUTHOR's OWN LAW:   r_core = 0.1 * r_arm (10 % elastic layer),
    geometric, load-independent.

THIS SCRIPT SOLVES (B) AND (C) AND COMPARES THEM WITH (A), AND ASKS
THE QUESTION THAT MATTERS:

    *** DOES THE MOTOR STILL PRODUCE THE PAPER'S 1230 deg? ***

THE FIXED POINT
---------------
The law is coupled: the core sets the bore, the bore sets the gap
(g = 0.536*r_bore), the gap sets the flexure length, the flexure
length sets the core. And the scale is set by the total curl. So this
iterates all of it together, and reports the fixed point.

Run:  python.exe -X utf8 v29_author_mechanism.py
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

E = 85.0                  # TPU 85A
STRENGTH = 35.0
SAFETY = 2.0
MU = 0.12
TAU_M2006 = 0.78          # N*m, usable
TAU_M3508 = 2.50          # N*m, usable (3.00 * 0.86 - 0.08)
SPOOL_R = 15.25
DTHETA = 30.0
N = 42
TIP_DIA = 5.0
BASE_DIA = 120.0
LENGTH = 1000.0
#: the joint's clearance: g = 2*r_bore*tan(dTheta/2)
GAP_FACTOR = 2.0 * math.tan(math.radians(DTHETA) / 2.0)


def the_tensions(n, tau):
    dth = math.radians(DTHETA)
    growth = math.exp(MU * dth * (n - 1))
    t_tip = tau / (SPOOL_R / 1000.0) / growth
    return [t_tip * math.exp(MU * dth * j) for j in range(n)], t_tip, growth


def the_curl_and_stress(lay, radii, tensions, flex="gap"):
    """The total curl and the worst core stress, for a given core."""
    total = 0.0
    worst = 0.0
    rows = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        r = radii[j]
        i = math.pi * r ** 4 / 4.0
        m = tensions[j] * u.cable_hole_r
        if flex == "gap":
            g = u.gap_before if j > 0 else u.length
        else:
            g = u.length
        k = E * i / max(g, 1e-9)
        ang = math.degrees(m / k)
        z = math.pi * r ** 3 / 4.0
        sig = m / z
        total += ang
        worst = max(worst, sig)
        rows.append({"the_unit": j, "the_x_mm": u.x_start,
                     "the_length_mm": u.length, "the_gap_mm": u.gap_before,
                     "the_core_r_mm": r, "the_moment_nmm": m,
                     "the_angle_deg": ang, "the_stress_mpa": sig,
                     "the_bore_r_mm": u.r_bore})
    return total, worst, rows


def solve_the_corrected_law(tau, verbose=False):
    """The fixed point of the CORRECTED law: k = E*I_core/L_GAP.

    The core is sized so that every joint reaches exactly 30 deg, with
    the flexure length being the GAP. And the gap is derived from the
    bore, which is the core plus the print pad.
    """
    import v29_arm

    tensions, t_tip, growth = the_tensions(N, tau)

    def the_shape(lay):
        """r_j ~ (M_j * gap_j)^(1/4), the law's shape."""
        out = []
        for j in range(lay.unit_count):
            u = lay.unit(j)
            g = u.gap_before if j > 0 else u.length
            m = tensions[j] * u.cable_hole_r
            out.append((4.0 * m * max(g, 0.05) / (math.pi * E *
                                                   math.radians(DTHETA)))
                       ** 0.25)
        return out

    scale = 1.0
    lay = None
    radii = None
    for it in range(80):
        if lay is None:
            # the first pass: the layout's own pure cone, to seed it
            lay = v29_arm.solve(verbose=False)

        # *** THE SHAPE IS COMPUTED FROM THE CURRENT LAYOUT, AND THE
        # *** LAW IS A CLOSURE OVER IT -- so the layout must be read
        # *** through a cell, not through a stale local. ***
        current = lay

        def law(lengths, hole_rs=None, _lay=current):
            sh = the_shape(_lay)
            return [sh[j] * scale for j in range(len(sh))]

        lay = v29_arm.solve(verbose=False, core_law=law)
        sh = the_shape(lay)
        radii = [sh[j] * scale for j in range(len(sh))]
        total, worst, rows = the_curl_and_stress(lay, radii, tensions,
                                                 flex="gap")
        # the scale: the curl goes as 1/scale^4
        if total <= 0:
            break
        new_scale = scale * (total / 1230.0) ** 0.25
        if abs(new_scale - scale) < 1e-9:
            scale = new_scale
            break
        scale = new_scale
        if verbose and it % 10 == 0:
            print("     iter %2d: the scale %.6f, the curl %.2f, the worst"
                  " %.2f MPa" % (it, scale, total, worst))
    return lay, radii, tensions, rows, scale


def main() -> int:
    import v29_arm
    import v29_core

    print("=" * 78)
    print("WHERE DOES THE ARM BEND?  THE FLEXURE LENGTH")
    print("=" * 78)
    print()

    lay0 = v29_arm.solve_with_core(verbose=False)
    rows0, _, _ = v29_core.the_report(lay0)
    tensions, t_tip, growth = the_tensions(N, TAU_M2006)
    radii0 = [r["the_core_r_mm"] for r in rows0]

    print("  THE V29 AS IT STANDS: the law uses L_UNIT")
    c_unit, w_unit, _ = the_curl_and_stress(lay0, radii0, tensions,
                                             flex="unit")
    c_gap, w_gap, _ = the_curl_and_stress(lay0, radii0, tensions, flex="gap")
    print("     the core's radius: the tip %.4f mm, the root %.4f mm"
          % (radii0[0], radii0[-1]))
    print("     %-34s %12s %10s"
          % ("the flexure length", "the curl", "the stress"))
    print("     %-34s %12.2f %9.2f M"
          % ("L_UNIT (the V29's law)", c_unit, w_unit))
    print("     %-34s %12.2f %9.2f M"
          % ("L_GAP (the truth)", c_gap, w_gap))
    print()
    print("     *** THE SAME CORE, THE SAME MOTOR: THE CURL CHANGES BY")
    print("     *** %.1fx, PURELY BECAUSE OF WHERE THE FLEXURE IS. ***"
          % (c_gap / c_unit))
    print()

    print("  THE AUTHOR's OWN CORE, IN THE V29's GEOMETRY")
    print("     r_core(x) = 0.1 * r_arm(x)  (the 10 % elastic layer)")
    print()
    ra = [lay0.radius_at(lay0.unit(j).mid) for j in range(N)]
    r_auth = [0.1 * r for r in ra]

    def law_author(lengths, hole_rs=None, _r=r_auth):
        return list(_r)

    lay_a = v29_arm.solve(verbose=False, core_law=law_author)
    ra2 = [lay_a.core_radius_at(lay_a.unit(j).mid) for j in range(N)]
    c_a, w_a, _ = the_curl_and_stress(lay_a, ra2, tensions, flex="gap")
    print("     the core's radius: the tip %.4f mm, the root %.4f mm"
          % (ra2[0], ra2[-1]))
    print("     the total curl        %10.2f deg   (the paper's 1230.00)"
          % c_a)
    print("     the worst stress      %10.2f MPa   (margin %.2fx vs %.0f)"
          % (w_a, STRENGTH / w_a if w_a > 0 else 0, STRENGTH))
    print("     the tip's gap         %10.4f mm" % lay_a.unit(1).gap_before)
    print("     the root's gap        %10.4f mm" % lay_a.unit(N - 1).gap_before)
    print()

    print("  THE CORRECTED LAW, SOLVED (k = E*I_core/L_GAP)")
    print("     with the M2006's 0.78 N*m")
    lay_c, radii_c, tens_c, rows_c, scale = solve_the_corrected_law(
        TAU_M2006)
    tot_c, worst_c, _ = the_curl_and_stress(lay_c, radii_c, tens_c,
                                             flex="gap")
    print("     the core's radius: the tip %.4f mm, the root %.4f mm"
          % (radii_c[0], radii_c[-1]))
    print("     the total curl        %10.2f deg   (the paper's 1230.00)"
          % tot_c)
    print("     the worst stress      %10.2f MPa   (margin %.2fx vs %.0f)"
          % (worst_c, STRENGTH / worst_c if worst_c > 0 else 0, STRENGTH))
    print("     the gaps              %.4f .. %.4f mm"
          % (min(u.gap_before for u in lay_c.units[1:]),
             max(u.gap_before for u in lay_c.units[1:])))
    print()

    print("  *** AND THE SAME, WITH THE M3508's 2.50 N*m ***")
    lay_d, radii_d, tens_d, _, scale_d = solve_the_corrected_law(TAU_M3508)
    tot_d, worst_d, _ = the_curl_and_stress(lay_d, radii_d, tens_d,
                                             flex="gap")
    print("     the core's radius: the tip %.4f mm, the root %.4f mm"
          % (radii_d[0], radii_d[-1]))
    print("     the total curl        %10.2f deg   (the paper's 1230.00)"
          % tot_d)
    print("     the worst stress      %10.2f MPa   (margin %.2fx vs %.0f)"
          % (worst_d, STRENGTH / worst_d if worst_d > 0 else 0, STRENGTH))
    print()

    # ---- the load that the paper's arm needed ---------------------------
    print("  THE AUTHOR's OWN ARM: WHAT TENSION DOES 1230 deg NEED?")
    print("     (his 45 cm, 24-unit arm, TPU 95A, from the STL)")
    print()
    print("     his joint's stiffness = E*I_core/L_gap, with")
    print("     r_core = 0.1*r_arm and L_gap = 0.536*r_core.")
    print()
    print("     %-10s %10s %10s %12s %12s"
          % ("r_arm", "r_core", "L_gap", "k (N*mm/rad)", "M for 30 deg"))
    for r_out in (4.037, 8.402, 16.252):
        r_core = 0.1 * r_out
        gap = GAP_FACTOR * r_core
        k = E * math.pi * r_core ** 4 / 4.0 / gap
        m = k * math.radians(DTHETA)
        print("     %-10.3f %10.4f %10.4f %12.1f %12.1f"
              % (r_out, r_core, gap, k, m))
    print()
    print("     -> with a cable at 0.9*r_arm, the tension for 30 deg is")
    for r_out in (4.037, 8.402, 16.252):
        r_core = 0.1 * r_out
        gap = GAP_FACTOR * r_core
        k = E * math.pi * r_core ** 4 / 4.0 / gap
        m = k * math.radians(DTHETA)
        t = m / (0.9 * r_out)
        print("        r_out %7.3f mm -> the cable's tension %7.2f N"
              % (r_out, t))
    print()
    print("     *** AND THE TENSION AT THE ROOT OF A 41-joint ARM, WITH")
    print("     *** mu = 0.12, IS THAT TIMES e^(0.12*30*pi/180*41): ***")
    growth = math.exp(MU * math.radians(DTHETA) * 41)
    r_out = 16.252
    r_core = 0.1 * r_out
    gap = GAP_FACTOR * r_core
    k = E * math.pi * r_core ** 4 / 4.0 / gap
    t_tip = k * math.radians(DTHETA) / (0.9 * r_out)
    print("        the tip's tension  %7.2f N" % t_tip)
    print("        the growth        %7.3fx" % growth)
    print("        the ROOT's tension %7.2f N" % (t_tip * growth))
    print("        -> the torque      %7.3f N*m"
          % (t_tip * growth * 0.9 * r_out / 1000.0))
    print()
    print("     *** SO: THE M2006's 0.78 N*m IS %s AND THE M3508's"
          % ("ENOUGH" if 0.78 >= t_tip * growth * 0.9 * r_out / 1000.0
             else "NOT ENOUGH"))
    print("     *** 2.50 N*m IS %s. ***"
          % ("ENOUGH" if 2.50 >= t_tip * growth * 0.9 * r_out / 1000.0
             else "NOT ENOUGH"))
    print()

    out = {
        "the_v29_curl_over_the_unit": c_unit,
        "the_v29_curl_in_the_gap": c_gap,
        "the_v29_worst_stress_over_the_unit": w_unit,
        "the_v29_worst_stress_in_the_gap": w_gap,
        "the_author_law_curl": c_a,
        "the_author_law_worst_stress": w_a,
        "the_corrected_m2006_curl": tot_c,
        "the_corrected_m2006_worst_stress": worst_c,
        "the_corrected_m2006_tip_core_r_mm": radii_c[0],
        "the_corrected_m2006_root_core_r_mm": radii_c[-1],
        "the_corrected_m3508_curl": tot_d,
        "the_corrected_m3508_worst_stress": worst_d,
        "the_corrected_m3508_tip_core_r_mm": radii_d[0],
        "the_corrected_m3508_root_core_r_mm": radii_d[-1],
    }
    (HERE / "_v29_author_mechanism.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v29_author_mechanism.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
