"""THE LONGER ARM: THE TREND CONTINUES.

*** (2026-12-01) *** The first full sweep showed the core's margin
*** RISING steadily with the arm's length: at 1300 mm with the tip
*** 8.8 mm and 22 units the core's margin is 1.1045x and the cable's
*** bend is d/D 10.06 -- both comfortable. *** What binds is the
*** SEAT's balanced margin (1.475x against 1.5x needed). ***

*** *** AND THE LENGTH IS NOT FREE. *** The arm is a fixed-base
*** laboratory arm: it must REACH, and the reach is set by the base's
*** position on the platform. *** So the question is not "how long can
*** it be" but "what is the shortest arm that closes" -- because a
*** longer arm is a heavier, slower, more droopy arm. ***

*** THIS MODULE SWEEPS LENGTH from 1300 to 2400 *** at the best
*** tip/unit combinations, to find WHERE THE BALANCED MARGIN PEAKS
*** and whether it can clear 1.5x at a REASONABLE length.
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
    worst_core = 0.0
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
        worst_core = max(worst_core, res["the_sigma_core"])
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
        "the_dtheta": lay.dtheta_deg, "the_p": lay.p,
        "the_core_mpa": max(sig), "the_core_margin": STRENGTH / max(sig),
        "the_core_unit": wj, "the_seat_mpa": worst_seat,
        "the_seat_core_mpa": worst_core,
        "the_balanced": worst_bal, "the_worst_dod": worst_dod,
        "the_segments": len(segs),
        "the_max_seg": max(s.length_mm for s in segs),
        "the_max_dia": max(2 * s.max_radius_mm for s in segs),
    }


if __name__ == "__main__":
    import sys as _s
    SHARD = int(_s.argv[1]) if len(_s.argv) > 1 else 0
    NSHARD = int(_s.argv[2]) if len(_s.argv) > 2 else 1

    UNITS = [20, 22, 23, 24, 26, 28]
    TIPS = [7.0, 8.0, 8.8]
    LENGTHS = [1300, 1400, 1500, 1650, 1800, 2000, 2200, 2400]

    rows = []
    for n in UNITS:
        if n % NSHARD != SHARD:
            continue
        for length in LENGTHS:
            for tip in TIPS:
                try:
                    r = the_eval(n, tip, length)
                except Exception as e:
                    print("  n=%2d the len %5.0f the tip %4.1f: FAILED %s"
                          % (n, length, tip, str(e)[:45]), flush=True)
                    continue
                rows.append(r)
                print("  n=%2d the len %5.0f the tip %4.1f: the core "
                      "%8.4f MPa (%7.4fx), the seat %8.4f MPa, the "
                      "balanced %7.4fx, the d/D %6.3f"
                      % (n, length, tip, r["the_core_mpa"],
                         r["the_core_margin"], r["the_seat_mpa"],
                         r["the_balanced"], r["the_worst_dod"]), flush=True)
    out = "_v30_long_shard%d.json" % SHARD
    with open(out, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=1)
    print("SHARD %d/%d DONE: %d rows -> %s" % (SHARD, NSHARD, len(rows), out))
