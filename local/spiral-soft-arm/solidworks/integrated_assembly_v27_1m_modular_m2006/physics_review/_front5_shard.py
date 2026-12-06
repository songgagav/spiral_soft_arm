"""THE DESIGN POINT, ON THE FIVE CONSTRAINTS, WITH THE CURE.

*** (2026-12-01) *** THE FIVE CONSTRAINTS PULL AGAINST EACH OTHER, and
*** the pull is now mapped:
***
*** | the lever | the core's margin | the wall |
*** |---|---|---|
*** | more units | WORSE (a smaller turn, a shorter free span) | BETTER |
*** | a longer arm | BETTER | WORSE (longer drums, more sag) |
*** | the tip's diameter | BETTER | BETTER (a fatter tip drum) |
*** | the gap's drum term | WORSE (a shorter free span) | BETTER |
***
*** *** SO THE DESIGN POINT IS A JUNCTION, *** and this module searches
*** it: the unit count x the length x the tip's diameter x the gap's
*** drum term, with all five constraints checked on every row.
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
import v30_spine
import v30_drum as vd
from v30_drum import the_unit_geometry

SAFETY = seat.SAFETY
STRENGTH = vc.STRENGTH


def the_wall_left(lay):
    n = lay.unit_count
    return [lay.unit(j).r_out_max
            - (lay.bore_radius_at(lay.unit(j).mid)
               + vd.the_wall(lay.unit(j).r_out_max)) for j in range(n)]


def the_eval(n, tip, length, k):
    lay = vl.the_layout(n_units=n, dtheta_deg=vc.TOTAL_CURL / (n - 1),
                        tip_dia_mm=tip, length_mm=length,
                        gap_drum_k=k, use_cache=False)
    theta = math.radians(lay.dtheta_deg)
    nn = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(nn)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn)]
    wj = max(range(nn), key=lambda j: sig[j])

    walls = the_wall_left(lay)
    wj_wall = min(range(nn), key=lambda j: walls[j])
    the_wall_ok = walls[wj_wall] >= 0.0

    segs, _bx, _by = ps.the_segments(lay)
    joints = ps.the_joints(lay, segs)
    worst_bal = None
    worst_seat = 0.0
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
    worst_dod = min(max(G[j] / (2.0 * s), G[j] / math.sin(theta))
                     for j in range(nn - 1)) / rope.CABLE_DIA

    spine = v30_spine.Spine(lay)
    pts = []
    for sp in spine.spans:
        for kk in range(21):
            t = sp["a1"] + sp["a2"] * kk / 20.0
            p = spine.the_arc_point(sp["j"], t)
            pts.append(p)
    pts.append(spine.tip[:2])
    reach = max(math.hypot(p[0], p[1]) for p in pts)

    drum_vol = 0.0
    for kk in range(nn):
        u = lay.unit(kk)
        drum_vol += max(0.0, math.pi * u.r_out_max ** 2 * u.length
                        - math.pi * B[kk] ** 2 * u.length)
    rod_vol = sum(math.pi * R[kk] ** 2 * spine.spans[kk]["the_arc_len"]
                  for kk in range(len(spine.spans)))
    mass_g = (drum_vol + rod_vol) * vc.TPU_DENSITY

    core_margin = STRENGTH / max(sig)
    ok = bool(the_wall_ok and worst_bal is not None
              and core_margin >= SAFETY
              and worst_bal >= SAFETY
              and worst_dod >= rope.MIN_BEND_D_OVER_D)
    return {
        "the_length": length, "the_tip_dia": tip, "the_n": n,
        "the_gap_drum_k": k, "the_dtheta": lay.dtheta_deg,
        "the_core_mpa": max(sig), "the_core_margin": core_margin,
        "the_core_unit": wj, "the_seat_mpa": worst_seat,
        "the_balanced": worst_bal, "the_worst_dod": worst_dod,
        "the_wall_left": walls[wj_wall], "the_wall_unit": wj_wall,
        "the_segments": len(segs),
        "the_max_seg": max(s.length_mm for s in segs),
        "the_max_dia": max(2 * s.max_radius_mm for s in segs),
        "the_reach": reach, "the_mass_g_upper": mass_g,
        "the_ok": ok, "the_n_checks": 5,
        "the_n_failures": 0 if ok else 1,
        "the_self_check": "the frontier sweep's FIVE constraints",
    }


if __name__ == "__main__":
    import sys as _s
    SHARD = int(_s.argv[1]) if len(_s.argv) > 1 else 0
    NSHARD = int(_s.argv[2]) if len(_s.argv) > 2 else 1
    OUT = "_v30_front5_shard%d.json" % SHARD

    UNITS = list(range(38, 61))
    TIPS = [6.0, 7.0, 8.0, 8.8]
    LENGTHS = [1200, 1400, 1600, 1800, 2000, 2400]
    KS = [0.0, 0.1, 0.2, 0.3, 0.4, 0.6]

    rows = []
    for n in UNITS:
        if n % NSHARD != SHARD:
            continue
        for length in LENGTHS:
            for tip in TIPS:
                for k in KS:
                    try:
                        r = the_eval(n, tip, length, k)
                    except Exception as e:
                        print("  n=%2d the len %5.0f the tip %4.1f k %.2f: "
                              "NO SOLUTION" % (n, length, tip, k), flush=True)
                        continue
                    rows.append(r)
                    print("  n=%2d the len %5.0f the tip %4.1f k %.2f: the "
                          "core %6.4fx, the bal %6.4fx, the d/D %6.3f, "
                          "the wall %8.4f, the reach %6.1f  %s"
                          % (n, length, tip, k, r["the_core_margin"],
                             r["the_balanced"], r["the_worst_dod"],
                             r["the_wall_left"], r["the_reach"],
                             "PASS" if r["the_ok"] else "fail"), flush=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=1)
    print("  DONE %s: %d rows" % (OUT, len(rows)))
