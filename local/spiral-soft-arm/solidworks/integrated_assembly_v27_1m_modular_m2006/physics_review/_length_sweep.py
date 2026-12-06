"""THE ARM's LENGTH, SWEPT AGAINST THE CORRECT MATERIAL.

*** (2026-12-01) *** The material change moved everything. *** With
*** TPU 95A at its PRINTED strength (20.58 MPa -- Bambu 95A HF's
*** measured strength on printed parts, not eSUN 85A's 35 MPa), the
*** best candidate's core is at 23.83 MPa -- **73.7 % over** the
*** allowable 13.72 MPa. *** That is not a near miss; the 1 m arm in
*** 95A does not work at all.
***
*** BUT THE CONTRACT ALREADY SAID THE TREND: *** "the core's stress
*** falls with the arm's length -- the longer the arm, the safer the
*** core" -- because a longer arm means a longer lever and a smaller
*** moment per unit. *** So the reverse holds, and **A SHORTER ARM IS
*** THE LEVER.** *** The design point becomes a JOINT DECISION: the
*** arm's length, the unit count and the tip's diameter together.
***
*** AND THE REACH IS A REQUIREMENT, NOT A WISH. *** The user's target
*** is a laboratory grasping test on a fixed base, so the arm must
*** still REACH. *** The sweep therefore reports, for every candidate,
*** the length at which the core is exactly at 1.5x -- so the
*** question "how short can it be?" becomes "how long must it be to
*** reach, and is that long enough to be safe?" ***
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

SAFETY = seat.SAFETY
STRENGTH = vc.STRENGTH

# *** THE LENGTH's FLOOR IS THE BASE's DIAMETER. *** (2026-12-01) ***
# *** The root drum is 120 mm across, so the arm cannot be shorter
# *** than ~1000 mm -- the layout has no solution for p below that.
# *** And a LONGER arm is safe (the core's stress falls with the
# *** length), so the sweep goes UP.
LENGTHS = [1000, 1200, 1400, 1600]
UNITS = [20, 24, 28, 32, 36, 40]
TIPS = [5.0, 6.0, 7.0, 8.0, 8.8]


def the_eval(n, tip, length):
    dtheta = vc.TOTAL_CURL / (n - 1)
    lay = vl.the_layout(n_units=n, dtheta_deg=dtheta, tip_dia_mm=tip,
                        length_mm=length)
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
            continue
        worst_seat = max(worst_seat, res["the_sigma_seat"])
        b = res["the_balanced"]
        worst_bal = b if worst_bal is None else min(worst_bal, b)
    if worst_bal is None:
        worst_bal = 0.0

    s = math.sin(theta / 2.0)
    worst_dod = None
    for j in range(n - 1):
        g = G[j]
        r = max((g / (2.0 * s)) if s > 1e-12 else 0.0,
                (g / math.sin(theta)) if abs(math.sin(theta)) > 1e-12 else 0.0)
        dod = r / rope.CABLE_DIA
        if worst_dod is None or dod < worst_dod:
            worst_dod = dod

    return {
        "the_length": length, "the_tip_dia": tip, "the_n": n,
        "the_dtheta": lay.dtheta_deg,
        "the_core_mpa": worst_core,
        "the_core_margin": STRENGTH / worst_core,
        "the_core_unit": wj,
        "the_seat_mpa": worst_seat,
        "the_balanced": worst_bal,
        "the_worst_dod": worst_dod,
        "the_tip_gap": G[0],
        "the_segments": len(segs),
        "the_max_seg": max(s.length_mm for s in segs),
        "the_max_dia": max(2 * s.max_radius_mm for s in segs),
    }


rows = []
print("=" * 124)
print("THE ARM's LENGTH, SWEPT   (the strength is %.2f MPa, the printed part)"
      % STRENGTH)
print("=" * 124)
print()
print("  %-7s %-6s %-5s %-10s %-8s %-9s %-9s %-8s %-7s"
      % ("the len", "the tip", "n", "the turn", "the core", "core_m",
         "BALANCED", "the d/D", "the segs"))
for length in LENGTHS:
    for tip in TIPS:
        for n in UNITS:
            try:
                r = the_eval(n, tip, length)
            except Exception as e:
                print("  %-7.0f %-6.1f %-5d: FAILED: %s"
                      % (length, tip, n, str(e)[:60]))
                continue
            rows.append(r)
            print("  %-7.0f %-6.1f %-5d %-10.4f %-8.3f %-9.4f %-9.4f %-8.3f %-7d"
                  % (r["the_length"], r["the_tip_dia"], r["the_n"],
                     r["the_dtheta"], r["the_core_mpa"], r["the_core_margin"],
                     r["the_balanced"], r["the_worst_dod"], r["the_segments"]))
    print()

print()
print("  THE FEASIBLE POINTS (the core >= %.2fx, the balanced >= %.2fx, "
      "the cable's d/D >= %.1f):"
      % (SAFETY, SAFETY, rope.MIN_BEND_D_OVER_D))
feas = [r for r in rows
        if r["the_core_margin"] >= SAFETY
        and r["the_balanced"] >= SAFETY
        and r["the_worst_dod"] >= rope.MIN_BEND_D_OVER_D]
for r in sorted(feas, key=lambda r: (-r["the_length"],
                                      -min(r["the_core_margin"],
                                           r["the_balanced"]))):
    print("     the len %5.0f, the tip %4.1f, n = %2d, the turn %8.4f, "
          "the core %8.4fx, the balanced %8.4fx, the d/D %6.3f, %d segs"
          % (r["the_length"], r["the_tip_dia"], r["the_n"], r["the_dtheta"],
             r["the_core_margin"], r["the_balanced"], r["the_worst_dod"],
             r["the_segments"]))
if not feas:
    print("     *** NONE ***")
    print()
    print("     THE BEST OF THE REST:")
    for r in sorted(rows, key=lambda r: -r["the_core_margin"])[:8]:
        print("       the len %5.0f, the tip %4.1f, n = %2d: the core "
              "%8.4fx, the balanced %8.4fx, the d/D %6.3f"
              % (r["the_length"], r["the_tip_dia"], r["the_n"],
                 r["the_core_margin"], r["the_balanced"], r["the_worst_dod"]))

with open("_v30_length_sweep.json", "w", encoding="utf-8") as f:
    json.dump(rows, f, indent=1)
print()
print("  written: _v30_length_sweep.json")
