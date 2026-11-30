"""THE REAL DESIGN SPACE, WITH THE BRACKET FIXED.

*** (2026-12-01) *** The bracket fix opened up n = 23, and the
*** picture changed: *** the core-law path's minimum span at n = 23
*** is 1028 mm -- so n = 23 needs a LONGER arm, not a 1000 mm one.
*** And a longer arm is SAFE (the core's stress falls with the
*** length), so the two effects partly cancel.
***
*** THIS MODULE SWEEPS THE REAL SPACE: *** the unit count, the tip's
*** diameter and the arm's length, each layout solved with the CORE
*** LAW (the path the V30 actually takes), with the bracket FOUND
*** rather than asserted.
***
*** *** AND IT USES THE REAL CHECK, NOT AN APPROXIMATION: *** the core's
*** radius is read from `v30_layout.the_core_radii` -- the authority
*** -- and the stress is computed from it, so the number here is the
*** number the CAD and the verify suite will see.
"""
import sys
import math
import json
import itertools

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_seat as seat
import v30_rope as rope
import v29_print_segments as ps
from v30_drum import the_unit_geometry

SAFETY = seat.SAFETY
STRENGTH = vc.STRENGTH


def the_eval(n, tip, length):
    dtheta = vc.TOTAL_CURL / (n - 1)
    lay = vl.the_layout(n_units=n, dtheta_deg=dtheta, tip_dia_mm=tip,
                        length_mm=length)
    theta = math.radians(lay.dtheta_deg)
    nn = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(nn)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn)]
    wj = max(range(nn), key=lambda j: sig[j])

    segs, _bx, _by = ps.the_segments(lay)
    joints = ps.the_joints(lay, segs)
    worst_bal = None
    worst_seat = 0.0
    for jd in joints:
        x = jd["the_x_mm"]
        idx = None
        for k in range(nn):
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
            continue
        worst_seat = max(worst_seat, res["the_sigma_seat"])
        b = res["the_balanced"]
        worst_bal = b if worst_bal is None else min(worst_bal, b)
    if worst_bal is None:
        worst_bal = 0.0

    s = math.sin(theta / 2.0)
    worst_dod = None
    for j in range(nn - 1):
        g = G[j]
        r = max((g / (2.0 * s)) if s > 1e-12 else 0.0,
                (g / math.sin(theta)) if abs(math.sin(theta)) > 1e-12 else 0.0)
        dod = r / rope.CABLE_DIA
        if worst_dod is None or dod < worst_dod:
            worst_dod = dod

    return {
        "the_length": length, "the_tip_dia": tip, "the_n": n,
        "the_dtheta": lay.dtheta_deg,
        "the_p": lay.p,
        "the_core_mpa": max(sig),
        "the_core_margin": STRENGTH / max(sig),
        "the_core_unit": wj,
        "the_seat_mpa": worst_seat,
        "the_balanced": worst_bal,
        "the_worst_dod": worst_dod,
        "the_segments": len(segs),
        "the_max_seg": max(s.length_mm for s in segs),
        "the_max_dia": max(2 * s.max_radius_mm for s in segs),
    }


UNITS = [20, 22, 23, 24, 26, 28, 30]
TIPS = [6.0, 7.0, 8.0, 8.8]
LENGTHS = [1000, 1050, 1100, 1200, 1300]

rows = []
print("=" * 128)
print("THE REAL DESIGN SPACE   (the strength is %.2f MPa -- the printed "
      "part; the safety factor is %.2f)" % (STRENGTH, SAFETY))
print("=" * 128)
print()
print("  %-6s %-6s %-6s %-9s %-8s %-9s %-9s %-8s %-6s"
      % ("the len", "the tip", "n", "the turn", "the core", "core_m",
         "BALANCED", "the d/D", "segs"))
for length, tip, n in itertools.product(LENGTHS, TIPS, UNITS):
    try:
        r = the_eval(n, tip, length)
    except Exception as e:
        continue
    rows.append(r)
    print("  %-6.0f %-6.1f %-6d %-9.4f %-8.3f %-9.4f %-9.4f %-8.3f %-6d"
          % (r["the_length"], r["the_tip_dia"], r["the_n"], r["the_dtheta"],
             r["the_core_mpa"], r["the_core_margin"], r["the_balanced"],
             r["the_worst_dod"], r["the_segments"]))
    print()

print()
print("  THE FEASIBLE POINTS (the core >= %.2fx, the balanced >= %.2fx, "
      "the d/D >= %.1f):"
      % (SAFETY, SAFETY, rope.MIN_BEND_D_OVER_D))
feas = [r for r in rows
        if r["the_core_margin"] >= SAFETY
        and r["the_balanced"] >= SAFETY
        and r["the_worst_dod"] >= rope.MIN_BEND_D_OVER_D]
for r in sorted(feas, key=lambda r: -min(r["the_core_margin"],
                                          r["the_balanced"])):
    print("     the len %5.0f, the tip %4.1f, n = %2d, the turn %8.4f, "
          "the core %8.4fx, the balanced %8.4fx, the d/D %6.3f, %d segs"
          % (r["the_length"], r["the_tip_dia"], r["the_n"], r["the_dtheta"],
             r["the_core_margin"], r["the_balanced"], r["the_worst_dod"],
             r["the_segments"]))
if not feas:
    print("     *** NONE ***")
    print()
    print("     THE BEST OF THE REST, by the core's margin:")
    for r in sorted(rows, key=lambda r: -r["the_core_margin"])[:12]:
        print("       the len %5.0f, the tip %4.1f, n = %2d: the core "
              "%8.4f MPa, the margin %8.4fx, the balanced %8.4fx, the d/D "
              "%6.3f"
              % (r["the_length"], r["the_tip_dia"], r["the_n"],
                 r["the_core_mpa"], r["the_core_margin"], r["the_balanced"],
                 r["the_worst_dod"]))

with open("_v30_space.json", "w", encoding="utf-8") as f:
    json.dump(rows, f, indent=1)
print()
print("  written: _v30_space.json")
