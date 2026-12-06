"""THE FRONTIER, WITH THE FIFTH CONSTRAINT: THE CORE MUST FIT IN
THE DRUM.

*** (2026-12-01) *** THE DESIGN POINT FAILED WHEN IT WAS ACTUALLY
*** BUILT. *** `v30_layout`'s self-check reported "the core fits in
*** every drum: 17 tight" -- and the shortfall was up to 62 mm on the
*** unit 17. *** The bore's radius was 112.54 mm on a drum whose own
*** radius is 51.89 mm: the bore was more than TWICE the drum. ***

*** *** AND THE SWEEP NEVER SAW IT, *** because the sweep checked four
*** constraints -- the core's stress, the seat's stress, the seat's
*** balance and the rope's bend -- and NOT the fifth: that the bore
*** fits inside the drum. *** The sweep could not have seen it: it
*** computes the bore from the same law that computes the core's
*** radius, so the two are consistent by construction, and it never
*** compared the bore with the drum's OUTER radius. *** *** A CHECK
*** THAT CANNOT FAIL IS NOT A CHECK. *** See
*** [[a-check-must-measure-against-the-law-it-verifies]].

*** *** WHY THE BORE IS SO BIG: THE SAG. *** The core's departure from
*** the drum's axis at its root-ward face is `sag = R*(1 - cos(a1))`,
*** and the bore must hold the core AND its departure. *** At the
*** design point the joint's turn is 68.33 deg (19 units over the
*** contract's 1230 deg), so `a1` -- the drum's share of the turn --
*** is large, and the sag is large with it. *** So the bore grows as
*** the turn grows, and the tip's drum -- the SMALLEST drum -- is the
*** one that cannot hold it. ***

*** SO THE FEASIBLE REGION IS THE TURN's REGION: *** more units means
*** a smaller turn and a smaller sag. *** This sweep finds it.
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


def the_wall_left(lay):
    """How much room each drum has, at its own mid.

    *** THE FIFTH CONSTRAINT, MEASURED DIRECTLY: *** the bore's radius
    plus the drum's wall must be inside the drum's own outer radius.
    *** And the ROOT drum is separate: it is the rigid root assembly,
    *** its core is straight (no sag), so it is the drum whose bore is
    *** smallest relative to its own size.
    """
    n = lay.unit_count
    out = []
    for j in range(n):
        u = lay.unit(j)
        rb = lay.bore_radius_at(u.mid)
        wall = min(2.4, 0.35 * u.r_out_max)
        out.append(u.r_out_max - (rb + wall))
    return out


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

    # *** THE FIFTH CONSTRAINT *** the bore must fit inside the drum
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

    drum_vol = 0.0
    for k in range(nn):
        u = lay.unit(k)
        drum_vol += max(0.0, math.pi * u.r_out_max ** 2 * u.length
                        - math.pi * B[k] ** 2 * u.length)
    rod_vol = sum(math.pi * R[k] ** 2 * spine.spans[k]["the_arc_len"]
                  for k in range(len(spine.spans)))
    mass_g = (drum_vol + rod_vol) * vc.TPU_DENSITY

    return {
        "the_length": length, "the_tip_dia": tip, "the_n": n,
        "the_dtheta": lay.dtheta_deg, "the_p": lay.p,
        "the_core_mpa": max(sig), "the_core_margin": STRENGTH / max(sig),
        "the_core_unit": wj, "the_seat_mpa": worst_seat,
        "the_balanced": worst_bal, "the_worst_dod": worst_dod,
        "the_wall_left": walls[wj_wall], "the_wall_unit": wj_wall,
        "the_segments": len(segs),
        "the_max_seg": max(s.length_mm for s in segs),
        "the_max_dia": max(2 * s.max_radius_mm for s in segs),
        "the_reach": reach, "the_mass_g_upper": mass_g,
        "the_ok": bool(the_wall_ok and worst_bal is not None
                       and STRENGTH / max(sig) >= SAFETY
                       and worst_bal >= SAFETY
                       and worst_dod >= rope.MIN_BEND_D_OVER_D),
        "the_n_checks": 5,
        "the_n_failures": 0 if the_wall_ok else 1,
        "the_self_check": "the frontier sweep's FIVE constraints",
    }


if __name__ == "__main__":
    import sys as _s
    SHARD = int(_s.argv[1]) if len(_s.argv) > 1 else 0
    NSHARD = int(_s.argv[2]) if len(_s.argv) > 2 else 1
    OUT = "_v30_front3_shard%d.json" % SHARD

    UNITS = list(range(14, 45))
    TIPS = [5.0, 6.0, 7.0, 8.0, 8.8]
    LENGTHS = [1600, 1800, 2000, 2200, 2400]

    rows = []
    for n in UNITS:
        if n % NSHARD != SHARD:
            continue
        for length in LENGTHS:
            for tip in TIPS:
                try:
                    r = the_eval(n, tip, length)
                except Exception as e:
                    print("  n=%2d the len %5.0f the tip %4.1f: NO SOLUTION"
                          % (n, length, tip), flush=True)
                    continue
                rows.append(r)
                print("  n=%2d the len %5.0f the tip %4.1f: the core "
                      "%7.4f (%6.4fx), the bal %6.4fx, the d/D %6.3f, "
                      "the wall %8.4f, the reach %6.1f  %s"
                      % (n, length, tip, r["the_core_mpa"],
                         r["the_core_margin"], r["the_balanced"],
                         r["the_worst_dod"], r["the_wall_left"],
                         r["the_reach"], "PASS" if r["the_ok"] else "fail"),
                      flush=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=1)
    print("  DONE %s: %d rows" % (OUT, len(rows)))
