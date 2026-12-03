"""THE SHORTEST ARM THAT CLOSES, AND WHAT IT COSTS.

*** (2026-12-01) *** The sweep showed the design closes at ~2000 mm.
*** But the LONGER the arm, the heavier and the slower -- so the
*** question is: *** what is the SHORTEST arm that clears all three
*** constraints? *** And then: *** what does it cost? *** (the mass,
*** the print segments, the bed, the reach)

*** AND THE REACH IS THE GOOD NEWS: *** the 1230 deg of curl folds the
*** arm into a log spiral, so the MATERIAL LENGTH is not the reach --
*** but the reach still GROWS with the material length:
***
*** | the material | the reach |
*** |---|---|
*** | 1000 mm | 198 mm |
*** | 1300 mm | 295 mm |
*** | 2000 mm | 450 mm |
*** | 2400 mm | 527 mm |
***
*** *** SO THE LONGER ARM REACHES FURTHER *** -- the design change that
*** the material forced is ALSO a gain in working space. *** That is
*** not obvious from the stress numbers alone, and it is the answer
*** to "does the 95A material ruin the project".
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

    spine = v30_spine.Spine(lay)
    pts = []
    for sp in spine.spans:
        for k in range(21):
            t = sp["a1"] + sp["a2"] * k / 20.0
            p = spine.the_arc_point(sp["j"], t)
            pts.append(p)
    pts.append(spine.tip[:2])
    reach = max(math.hypot(p[0], p[1]) for p in pts)
    bbox = (max(p[0] for p in pts) - min(p[0] for p in pts),
            max(p[1] for p in pts) - min(p[1] for p in pts))

    # *** THE ARM's MASS, AS AN UPPER BOUND. *** The drums' section
    # *** is a CONCAVE TREFOIL, not a circle (see
    # *** [[spirobs-section-is-a-concave-triangle-not-a-hexagon]]), so
    # *** a cylinder over-counts. *** The REAL mass comes from the
    # *** CAD's solids (the volume in the segment report), and this
    # *** number is only a bound -- so it is labelled as one.
    drum_vol = 0.0
    for k in range(nn):
        u = lay.unit(k)
        v_out = math.pi * u.r_out_max ** 2 * u.length
        v_bore = math.pi * B[k] ** 2 * u.length
        drum_vol += max(0.0, v_out - v_bore)
    rod_vol = sum(math.pi * R[k] ** 2 * (spine.spans[k]["the_arc_len"]
                                         if k < len(spine.spans) else 0.0)
                   for k in range(nn))
    mass_g = (drum_vol + rod_vol) * vc.TPU_DENSITY

    return {
        "the_length": length, "the_tip_dia": tip, "the_n": n,
        "the_dtheta": lay.dtheta_deg, "the_p": lay.p,
        "the_core_mpa": max(sig), "the_core_margin": STRENGTH / max(sig),
        "the_core_unit": wj, "the_seat_mpa": worst_seat,
        "the_balanced": worst_bal, "the_worst_dod": worst_dod,
        "the_segments": len(segs),
        "the_max_seg": max(s.length_mm for s in segs),
        "the_max_dia": max(2 * s.max_radius_mm for s in segs),
        "the_reach": reach, "the_bbox": bbox,
        "the_mass_g_upper": mass_g,
        "the_ax_dia": max(2 * s.max_radius_mm for s in segs),
    }


if __name__ == "__main__":
    import sys as _s
    SHARD = int(_s.argv[1]) if len(_s.argv) > 1 else 0
    NSHARD = int(_s.argv[2]) if len(_s.argv) > 2 else 1

    UNITS = [18, 19, 20, 21, 22]
    TIPS = [6.0, 7.0, 8.0, 8.8]
    LENGTHS = [1750, 1800, 1850, 1900, 1950, 2000, 2100, 2200]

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
                          % (n, length, tip, str(e)[:40]), flush=True)
                    continue
                rows.append(r)
                ok = (r["the_core_margin"] >= SAFETY
                      and r["the_balanced"] >= SAFETY
                      and r["the_worst_dod"] >= rope.MIN_BEND_D_OVER_D)
                print("  n=%2d the len %5.0f the tip %4.1f: the core "
                      "%7.4f (%6.4fx), the balanced %6.4fx, the d/D %6.3f, "
                      "the reach %6.1f, %d segs, <=%5.1f g  %s"
                      % (n, length, tip, r["the_core_mpa"],
                         r["the_core_margin"], r["the_balanced"],
                         r["the_worst_dod"], r["the_reach"], r["the_segments"],
                         r["the_mass_g_upper"], "*** PASSES ***" if ok else ""),
                      flush=True)
    out = "_v30_final_shard%d.json" % SHARD
    with open(out, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=1)
    print("SHARD %d/%d DONE: %d rows -> %s" % (SHARD, NSHARD, len(rows), out))
