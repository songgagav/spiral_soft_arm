"""THE FOCUSED SWEEP, AT THE CEILING.

*** (2026-12-01) *** The full sweep found the shape of the design
*** space, and it found a HARD CEILING: the tip's diameter cannot pass
*** about 8.8 mm, because the layout's `p` (the length fraction) has no
*** solution past that. *** And the best point at the ceiling is short:
*** at the tip 8.5 mm and n = 24, the core's margin is 1.4574x against
*** the 1.50x requirement -- **2.9 % short**, and the core's radius
*** there needs to grow by only 0.72 %. ***

*** SO THIS SWEEP IS THE LAST MILE: *** the tip's diameter within its
*** last 0.5 mm, and the unit count around 24. *** The unit count
*** matters because FEWER units gives a BIGGER core's margin (at the
*** tip 5, n = 22 is 1.2770x against n = 24's 1.2478x) -- but n = 22
*** has its own problems (the tip's ball will not fit its socket at
*** the tip 5, and the layout fails at the tip 7).
***
*** AND EVERY ROW IS JUDGED ON ALL THREE CONSTRAINTS AT ONCE:
***   the core's margin (>= 1.50x),
***   the seat's balanced margin (>= 1.50x), and
***   the CABLE's bend (d/D >= 6.0 at every joint).
*** A row that passes two of the three is NOT a candidate.
"""
import sys
import math
import json

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_seat as seat
import v30_rope as rope
import v29_print_segments as ps
from v30_drum import the_unit_geometry

STRENGTH = vc.STRENGTH
SAFETY = seat.SAFETY

TIPS = [8.5, 8.7, 8.8]
UNITS = [22, 23, 24, 25, 26, 28]


def the_eval(n, tip):
    dtheta = vc.TOTAL_CURL / (n - 1)
    lay = vl.the_layout(n_units=n, dtheta_deg=dtheta, tip_dia_mm=tip)
    theta = math.radians(lay.dtheta_deg)
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(n)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)

    worst_core = max(4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(n))
    wj = max(range(n), key=lambda j: 4.0 * M[j] / (math.pi * R[j] ** 3))

    segs, _bx, _by = ps.the_segments(lay)
    joints = ps.the_joints(lay, segs)
    worst_bal = None
    worst_seat = 0.0
    no_design = None
    for jd in joints:
        x = jd["the_x_mm"]
        idx = None
        for k in range(n):
            u = lay.unit(k)
            if u.x_start <= x <= u.x_start + u.length:
                idx = k
                break
        if idx is None:
            continue
        Rg, _a1, _sag = the_unit_geometry(L[idx], G[idx], B[idx], theta)
        res = seat.the_seat_design(M[idx], theta, Rg * theta,
                                   L[idx] + G[idx], vc.E,
                                   jd["the_spigot_length_mm"],
                                   socket_depth=jd["the_socket_depth_mm"])
        if not res or "the_no_design" in res:
            no_design = (idx, res.get("the_no_design") if res else "no design")
            continue
        worst_seat = max(worst_seat, res["the_sigma_seat"])
        b = res["the_balanced"]
        worst_bal = b if worst_bal is None else min(worst_bal, b)
    if worst_bal is None:
        worst_bal = 0.0

    s = math.sin(theta / 2.0)
    worst_dod = None
    worst_j = None
    for j in range(n - 1):
        g = G[j]
        r = max((g / (2.0 * s)) if s > 1e-12 else 0.0,
                (g / math.sin(theta)) if abs(math.sin(theta)) > 1e-12 else 0.0)
        dod = r / rope.CABLE_DIA
        if worst_dod is None or dod < worst_dod:
            worst_dod = dod
            worst_j = j

    return {
        "the_tip_dia": tip, "the_n": n, "the_dtheta": lay.dtheta_deg,
        "the_core_mpa": worst_core,
        "the_core_margin": STRENGTH / worst_core,
        "the_core_unit": wj,
        "the_seat_mpa": worst_seat,
        "the_seat_margin": STRENGTH / worst_seat if worst_seat else 0.0,
        "the_balanced": worst_bal,
        "the_worst_dod": worst_dod, "the_worst_joint": worst_j,
        "the_tip_gap": G[0],
        "the_segments": len(segs),
        "the_max_seg": max(s.length_mm for s in segs),
        "the_no_design": no_design,
    }


rows = []
print("=" * 126)
print("THE FOCUSED SWEEP, AT THE CEILING")
print("=" * 126)
print()
print("  %-6s %-5s %-10s %-8s %-9s %-9s %-8s %-9s %-7s"
      % ("the tip", "n", "the turn", "the core", "core_m",
         "BALANCED", "the d/D", "the gap", "the seat"))
for tip in TIPS:
    for n in UNITS:
        try:
            r = the_eval(n, tip)
        except Exception as e:
            print("  the tip %.1f, n = %2d: FAILED: %s" % (tip, n, e))
            continue
        rows.append(r)
        print("  %-6.1f %-5d %-10.4f %-8.3f %-9.4f %-9.4f %-8.3f %-9.4f %-7s"
              % (r["the_tip_dia"], r["the_n"], r["the_dtheta"],
                 r["the_core_mpa"], r["the_core_margin"], r["the_balanced"],
                 r["the_worst_dod"], r["the_tip_gap"],
                 "no design" if r["the_no_design"] else "ok"))
    print()

print()
print("  THE CANDIDATES THAT PASS ALL THREE:")
feas = [r for r in rows
        if r["the_core_margin"] >= SAFETY
        and r["the_balanced"] >= SAFETY
        and r["the_worst_dod"] >= rope.MIN_BEND_D_OVER_D
        and not r["the_no_design"]]
for r in sorted(feas, key=lambda r: -min(r["the_core_margin"],
                                         r["the_balanced"])):
    print("     the tip %4.1f, n = %2d, the turn %8.4f, the core %8.4fx, "
          "the balanced %8.4fx, the cable's d/D %6.3f, %d segments"
          % (r["the_tip_dia"], r["the_n"], r["the_dtheta"],
             r["the_core_margin"], r["the_balanced"], r["the_worst_dod"],
             r["the_segments"]))
if not feas:
    print("     *** NONE ***")
    print()
    print("     THE NEAR MISSES (by the core's margin):")
    for r in sorted(rows, key=lambda r: -r["the_core_margin"])[:6]:
        why = []
        if r["the_core_margin"] < SAFETY:
            why.append("the core %.4fx" % r["the_core_margin"])
        if r["the_balanced"] < SAFETY:
            why.append("the seat %.4fx" % r["the_balanced"])
        if r["the_worst_dod"] < rope.MIN_BEND_D_OVER_D:
            why.append("the cable d/D %.3f" % r["the_worst_dod"])
        if r["the_no_design"]:
            why.append("the seat: %s" % (r["the_no_design"][1],))
        print("       the tip %4.1f, n = %2d: %s"
              % (r["the_tip_dia"], r["the_n"], ", ".join(why)))

with open("_v30_focus.json", "w", encoding="utf-8") as f:
    json.dump(rows, f, indent=1)
print()
print("  written: _v30_focus.json")
