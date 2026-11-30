"""THE REAL DESIGN SPACE, IN PARALLEL SHARDS.

*** (2026-12-01) *** The serial sweep was solving one layout every
*** ~2.5 minutes -- 140 layouts would take six hours. *** Each layout
*** is an INDEPENDENT numeric solve, so they parallelise perfectly.
*** The machine has 15.4 GB and the solve is single-threaded, so the
*** shards go wide.

*** THE SHARDS SPLIT THE (length, tip, n) GRID BY `n` *** -- so each
*** shard writes its own cache files and no two shards write the
*** same one. *** The results are then MERGED and ranked.
"""
import sys
import math
import json
import os

sys.path.insert(0, '.')

SHARD = int(sys.argv[1]) if len(sys.argv) > 1 else 0
NSHARD = int(sys.argv[2]) if len(sys.argv) > 2 else 1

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
        "the_dtheta": lay.dtheta_deg, "the_p": lay.p,
        "the_core_mpa": max(sig), "the_core_margin": STRENGTH / max(sig),
        "the_core_unit": wj, "the_seat_mpa": worst_seat,
        "the_balanced": worst_bal, "the_worst_dod": worst_dod,
        "the_segments": len(segs),
        "the_max_seg": max(s.length_mm for s in segs),
        "the_max_dia": max(2 * s.max_radius_mm for s in segs),
    }


UNITS = [20, 22, 23, 24, 26, 28, 30]
TIPS = [6.0, 7.0, 8.0, 8.8]
LENGTHS = [1000, 1050, 1100, 1200, 1300]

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
                      % (n, length, tip, str(e)[:50]), flush=True)
                continue
            rows.append(r)
            print("  n=%2d the len %5.0f the tip %4.1f: the core %8.4f "
                  "MPa, the margin %7.4fx, the balanced %7.4fx, the d/D "
                  "%6.3f" % (n, length, tip, r["the_core_mpa"],
                             r["the_core_margin"], r["the_balanced"],
                             r["the_worst_dod"]), flush=True)

out = "_v30_space_shard%d.json" % SHARD
with open(out, "w", encoding="utf-8") as f:
    json.dump(rows, f, indent=1)
print("SHARD %d/%d DONE: %d rows -> %s" % (SHARD, NSHARD, len(rows), out))
