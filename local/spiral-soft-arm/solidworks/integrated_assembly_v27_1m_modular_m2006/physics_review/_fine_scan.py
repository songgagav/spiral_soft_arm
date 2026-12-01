"""THE DESIGN POINT, FINE SCAN AROUND THE BOUNDARY.

*** (2026-12-01) *** THE BISECTION FOUND THE CROSSING: at the tip
*** Ø8.8 and the length 2400 mm, the unit count 50 gives the wall
*** +0.0188 mm and the core 1.4566x -- **3 % short of the 1.5x safety
*** factor.** *** And the unit count 48 gives the core 1.4765x with the
*** wall +0.0130 mm. *** So the boundary is a narrow ridge and the
*** question is whether ANY point on it clears both.

*** THE FIVE CONSTRAINTS: *** the core >= 1.5x, the seat's balance
*** >= 1.5x, the rope's d/D >= 6, the wall >= 0, and the layout
*** solving at all. *** This module scans the ridge finely, over the
*** length (which improves the core and hurts the wall) and the unit
*** count (which is the other side of the same trade).
"""
import sys
import math
import json

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_drum as vd
import v30_seat as seat
import v30_rope as rope
import v29_print_segments as ps
import v30_spine
from v30_drum import the_unit_geometry

SAFETY = seat.SAFETY


def the_row(n, tip, length, k):
    lay = vl.the_layout(n_units=n, dtheta_deg=vc.TOTAL_CURL / (n - 1),
                        tip_dia_mm=tip, length_mm=length,
                        gap_drum_k=k, use_cache=False)
    nn = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(nn)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn)]
    th = math.radians(lay.dtheta_deg)

    walls = [lay.unit(j).r_out_max
             - (lay.bore_radius_at(lay.unit(j).mid)
                + vd.the_wall(lay.unit(j).r_out_max)) for j in range(nn)]
    wj = min(range(nn), key=lambda j: walls[j])

    segs, _bx, _by = ps.the_segments(lay)
    joints = ps.the_joints(lay, segs)
    worst_bal = None
    for jd in joints:
        x = jd["the_x_mm"]
        idx = None
        for kk in range(nn):
            u = lay.unit(kk)
            if u.x_start <= x <= u.x_start + u.length:
                idx = kk
                break
        if idx is None:
            continue
        Rg, _a1, _sag = the_unit_geometry(L[idx], G[idx], B[idx], th)
        res = seat.the_seat_design(M[idx], th, Rg * th, L[idx] + G[idx],
                                   vc.E, jd["the_spigot_length_mm"],
                                   socket_depth=jd["the_socket_depth_mm"])
        if not res or "the_no_design" in res:
            continue
        b = res["the_balanced"]
        worst_bal = b if worst_bal is None else min(worst_bal, b)
    if worst_bal is None:
        worst_bal = 0.0

    s = math.sin(th / 2.0)
    dod = min(max(G[j] / (2.0 * s), G[j] / math.sin(th))
              for j in range(nn - 1)) / rope.CABLE_DIA

    core = vc.STRENGTH / max(sig)
    return {"the_n": n, "the_tip": tip, "the_len": length, "the_k": k,
            "the_wall": walls[wj], "the_core": core, "the_bal": worst_bal,
            "the_dod": dod, "the_ok": bool(walls[wj] >= 0.0
                                           and core >= SAFETY
                                           and worst_bal >= SAFETY
                                           and dod >= rope.MIN_BEND_D_OVER_D)}


if __name__ == "__main__":
    import sys as _s
    SHARD = int(_s.argv[1]) if len(_s.argv) > 1 else 0
    NSHARD = int(_s.argv[2]) if len(_s.argv) > 2 else 1
    CASES = []
    for L in (2200, 2400, 2600, 2800, 3000):
        for n in (46, 47, 48, 49, 50, 51, 52):
            CASES.append((n, 8.8, L, 0.0))
    for L in (1800, 2000, 2200):
        for n in (50, 52, 54, 56):
            CASES.append((n, 8.8, L, 0.1))
    rows = []
    for idx, (n, tip, L, k) in enumerate(CASES):
        if idx % NSHARD != SHARD:
            continue
        try:
            r = the_row(n, tip, L, k)
        except Exception as e:
            print("  n=%2d the len %5.0f the k %.2f: NO SOLUTION %s"
                  % (n, L, k, str(e)[:30]), flush=True)
            continue
        rows.append(r)
        print("  n=%2d the len %5.0f the tip %4.1f the k %.2f: the wall "
              "%8.4f the core %6.4fx the bal %6.4fx the d/D %6.3f  %s"
              % (n, L, tip, k, r["the_wall"], r["the_core"], r["the_bal"],
                 r["the_dod"], "PASS" if r["the_ok"] else "fail"), flush=True)
    with open("_v30_fine%d.json" % SHARD, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=1)
    print("  DONE _v30_fine%d.json: %d rows" % (SHARD, len(rows)))
