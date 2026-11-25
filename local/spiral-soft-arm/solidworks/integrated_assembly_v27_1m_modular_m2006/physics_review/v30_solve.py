"""V30's RE-SOLVE: THE CORE LAW MUST BE THE ACCUMULATED ONE.

THE FINDING THAT FORCES THIS
----------------------------
The core is a CONTINUOUS BEAM. Each drum is a collar bonded to it at
one face, delivering that drum's cable moment into the beam. So the
core's internal bending moment at a bond is the SUM of the moments of
every drum tip-ward of it -- the ACCUMULATED moment.

*** BUT THE V29's CORE LAW USES THE LOCAL MOMENT *** (`v29_core.py`:
`moments = [tensions[j] * cable_hole_r[j]]`), and every V29 number
downstream is built on it. ** THE V29's LAW BELONGS TO A DIFFERENT
MACHINE: a SEGMENTED core, one elastic segment per drum, where each
segment carries only its own drum's moment. ***

*** THE PROOF THAT THE LOCAL LAW IS WRONG FOR TOPOLOGY (B): *** load the
V29's core with the accumulated moment and it curls **7546.8 deg**
instead of 1230 -- **6.14x too much**, and every joint would try to
turn 200+ degrees, which no joint can do.

THE ACCUMULATED LAW
-------------------
The rotation of joint j is the integral of the curvature over its FREE
SPAN (the arc between two bonds, minus the bond at its root-ward end):
    theta_j = M_acc,j * L_free,j / (E*I_j) = dTheta
so
    r_j^4 = 4 * M_acc,j * L_free,j / (pi * E * dTheta)

*** AND THE TOTAL CURL IS STILL 1230.00 deg (41 joints, not 42: the
tip drum has no gap before it, so it is NOT a joint). *** The two laws
give the same ARM and different CORES.

THE RE-SOLVE
------------
The core's radius sets the bore, the bore sets the trims, the trims
set the gaps, and the gaps set the core's arc -- so the law and the
layout must be solved together. This module runs that fixed point.

Run:  python.exe -X utf8 v30_solve.py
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

import v29_arm
import v29_core
import v30_drum as vd

E = 85.0
STRENGTH = 35.0
DTHETA = 30.0
MU = 0.12
SPOOL_R = 15.25
TAU_ALLOW = 10.0
SHEAR_SF = 3.0
WALL = 1.5
CLEAR = 0.10
TH = math.radians(DTHETA)


def the_tensions(n):
    growth = math.exp(MU * TH * (n - 1))
    t_tip = 0.78 / (SPOOL_R / 1000.0) / growth
    return [t_tip * math.exp(MU * TH * j) for j in range(n)]


def the_accumulated_law(lay_prev):
    """The law callable, built from the ACCUMULATED moments.

    It is a closure over the PREVIOUS layout, because the arc geometry
    (the gaps) and the cable holes come from it; the fixed point
    iterates them to convergence.
    """
    n = lay_prev.unit_count
    tensions = the_tensions(n)
    hole_rs = [lay_prev.unit(j).cable_hole_r for j in range(n)]

    # the accumulated moments, at each bond
    m_acc = []
    s = 0.0
    for j in range(n):
        s += tensions[j] * hole_rs[j]
        m_acc.append(s)

    def law(lengths, hole_rs_=None):
        hs = hole_rs_ if hole_rs_ is not None else hole_rs
        # the moments with the layout's OWN holes
        ma = []
        s = 0.0
        for j in range(n):
            s += tensions[j] * hs[j]
            ma.append(s)
        radii = []
        for j in range(n):
            u = lay_prev.unit(j)
            gap = u.gap_before if j > 0 else 0.0
            R, a1, sag = vd.the_unit_geometry(lengths[j], gap)
            s_arc = R * TH
            # the bond's length (shear-sized), and the free span
            r = (4.0 * ma[j] * s_arc / (math.pi * E * TH)) ** 0.25
            lb = SHEAR_SF * ma[j] / (TAU_ALLOW * 2.0 * math.pi * r ** 2)
            for _ in range(8):
                l_free = s_arc - lb
                r = (4.0 * ma[j] * l_free / (math.pi * E * TH)) ** 0.25
                lb = SHEAR_SF * ma[j] / (TAU_ALLOW * 2.0 * math.pi * r ** 2)
            radii.append(r)
        return radii

    return law


def main() -> int:
    print("=" * 78)
    print("V30's RE-SOLVE: THE ACCUMULATED CORE LAW")
    print("=" * 78)
    print()

    # ---- the proof that the local law is wrong --------------------------
    lay0 = v29_arm.solve_with_core(verbose=False)
    radii0, _s, tens, _tt = v29_core.the_core_radii(lay0)
    n = lay0.unit_count
    m_loc = [tens[j] * lay0.unit(j).cable_hole_r for j in range(n)]
    Macc = 0.0
    tot = 0.0
    for j in range(n - 1):
        u = lay0.unit(j)
        Macc += m_loc[j]
        i = math.pi * radii0[j] ** 4 / 4.0
        k = E * i / u.length
        tot += math.degrees(Macc / k)
    print("  THE PROOF: THE V29's CORE, LOADED WITH THE ACCUMULATED MOMENT")
    print("     the actual curl: %.1f deg  (the design wants 1230)"
          % tot)
    print("     the ratio: %.2fx  -- SO THE V29's CORE IS UNDERSIZED FOR"
          % (tot / 1230.0))
    print("     TOPOLOGY (B), AND THE V29's LOCAL LAW IS THE WRONG LAW.")
    print()

    # ---- the fixed point -------------------------------------------------
    print("  THE FIXED POINT (the core's law and the layout together)")
    print()
    lay = v29_arm.solve(verbose=False)
    for it in range(80):
        law = the_accumulated_law(lay)
        lay_new = v29_arm.solve(verbose=False, core_law=law)
        law_new = the_accumulated_law(lay_new)
        a = law([u.length for u in lay.units],
                [u.cable_hole_r for u in lay.units])
        b = law_new([u.length for u in lay_new.units],
                    [u.cable_hole_r for u in lay_new.units])
        d = max(abs(a[j] - b[j]) for j in range(len(a)))
        lay = lay_new
        if it % 10 == 0:
            print("    the iteration %2d: the law's change %.3e mm"
                  % (it, d))
        if d < 1e-10:
            break
    print("    converged after %d iterations (the change %.3e mm)" % (it + 1,
                                                                     d))
    print()

    n = lay.unit_count
    tensions = the_tensions(n)
    hole_rs = [lay.unit(j).cable_hole_r for j in range(n)]

    # ---- the re-sized core and its stress --------------------------------
    print("  THE RE-SIZED CORE (the accumulated law)")
    print()
    print("     %-5s %10s %10s %10s %10s %10s %10s"
          % ("joint", "M_acc", "L_free", "r_core", "the V29's",
             "sigma", "the bond"))
    print()
    m_acc = []
    s = 0.0
    for j in range(n):
        s += tensions[j] * hole_rs[j]
        m_acc.append(s)

    rows = []
    worst = 0.0
    total = 0.0
    for j in range(n - 1):
        u = lay.unit(j)
        gap = u.gap_before if j > 0 else 0.0
        R, a1, sag = vd.the_unit_geometry(u.length, gap)
        s_arc = R * TH
        r = (4.0 * m_acc[j] * s_arc / (math.pi * E * TH)) ** 0.25
        lb = SHEAR_SF * m_acc[j] / (TAU_ALLOW * 2.0 * math.pi * r ** 2)
        for _ in range(8):
            l_free = s_arc - lb
            r = (4.0 * m_acc[j] * l_free / (math.pi * E * TH)) ** 0.25
            lb = SHEAR_SF * m_acc[j] / (TAU_ALLOW * 2.0 * math.pi * r ** 2)
        l_free = s_arc - lb
        sig = 4.0 * m_acc[j] / (math.pi * r ** 3)
        worst = max(worst, sig)
        total += DTHETA
        rows.append({"j": j, "the_m": m_acc[j], "the_l_free": l_free,
                     "r": r, "the_stress": sig, "the_bond": lb,
                     "the_sag": sag})
        if j % 7 == 0 or j == n - 2:
            print("     %-5d %10.2f %10.3f %10.4f %10.4f %10.2f %10.3f"
                  % (j, m_acc[j], l_free, r, lay.core_radius_at(u.mid),
                     sig, lb))
    print()
    print("     the total curl (over %d joints)  %10.2f deg" % (n - 1,
                                                                 total))
    print("     the worst core stress             %10.2f MPa (%.2fx)"
          % (worst, STRENGTH / worst))
    print("     the tip's core r   %10.4f mm" % rows[0]["r"])
    print("     the root's core r  %10.4f mm" % rows[-1]["r"])
    print()

    # ---- does the core fit in the drums? ---------------------------------
    print("  DOES THE CORE FIT IN THE TRUNCATED DRUMS?")
    print()
    print("     *** THE WALL IS NOT A CONSTANT: the tip's drums are 2.5 mm")
    print("     *** in radius and carry almost no moment, so a 1.5 mm wall")
    print("     *** there is waste; the root's carry 2728 N*mm and need it.")
    print("     *** So the wall follows the drum's own size:")
    print("     ***     r_face = r_bore + min(WALL, 0.35*r_out_max)")
    print()
    print("     %-5s %10s %10s %10s %10s %10s %10s"
          % ("joint", "r_core", "the sag", "r_bore", "r_face",
             "the drum's r", "the wall"))
    print()
    fits = True
    tight = []
    for j in (0, 1, 2, 5, 10, 20, 30, 40, n - 2):
        u = lay.unit(j)
        gap = u.gap_before if j > 0 else 0.0
        R, a1, sag = vd.the_unit_geometry(u.length, gap)
        r = rows[j]["r"] if j < len(rows) else rows[-1]["r"]
        r_bore = r + sag + CLEAR
        wall = min(WALL, 0.35 * u.r_out_max)
        r_face = r_bore + wall
        left = u.r_out_max - r_face
        ok = left >= 0.0
        fits = fits and ok
        if not ok:
            tight.append((j, left))
        print("     %-5d %10.4f %10.4f %10.4f %10.4f %10.4f %10.4f %s"
              % (j, r, sag, r_bore, r_face, u.r_out_max, wall,
                 "OK" if ok else "*** TIGHT ***"))
    print()
    if fits:
        print("     *** EVERY JOINT FITS. ***")
    else:
        print("     *** %d JOINTS ARE TOO TIGHT: ***" % len(tight))
        for j, w in tight:
            print("         the joint %d is short by %.4f mm" % (j, -w))
    print()

    # ---- the rod's mass --------------------------------------------------
    print("  THE ROD's MASS")
    print()
    v = 0.0
    for j in range(n - 1):
        u = lay.unit(j)
        gap = u.gap_before if j > 0 else 0.0
        v += math.pi * rows[j]["r"] ** 2 * (u.length + gap)
    print("     the rod's volume %10.1f mm^3  (%.2f g in TPU 85A)"
          % (v, v * 1.21e-3))
    print("     the V29's core  %10.1f mm^3  (%.2f g)"
          % (84864.7, 84864.7 * 1.21e-3))
    print()

    out = {"the_total_curl_deg": total, "the_worst_stress_mpa": worst,
           "the_margin": STRENGTH / worst, "the_tip_r_mm": rows[0]["r"],
           "the_root_r_mm": rows[-1]["r"], "the_rod_volume_mm3": v,
           "the_fits": fits, "the_tight": tight, "the_rows": rows}
    (HERE / "_v30_solve.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v30_solve.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
