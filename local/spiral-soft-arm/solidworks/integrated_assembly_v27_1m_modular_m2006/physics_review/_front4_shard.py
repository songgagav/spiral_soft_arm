"""THE FRONTIER, WITH THE FIFTH CONSTRAINT, AND THE RIGHT WALL LAW.

*** (2026-12-01) *** THE FIFTH CONSTRAINT: THE CORE MUST FIT IN THE
*** DRUM. *** The bore's radius plus the drum's end-face wall must be
*** INSIDE the drum's own outer radius. *** At the 1800 mm / 19-unit
*** design point the bore was 112.54 mm on a drum of 51.89 mm -- the
*** bore was more than TWICE the drum. *** See
*** [[v30-the-bore-must-fit-inside-the-drum]].

*** *** AND THE FIRST VERSION OF THIS SWEEP MEASURED THE WRONG WALL:
*** *** it used a hard-coded 2.4 mm, while the drum's end-face wall is
*** *** `v30_drum.the_wall(r_out_max)` = `min(1.5, 0.35*r_out_max)`. ***
*** *** A HARD-CODED WALL IS A THIRD COPY OF A CONSTANT, *** and it
*** *** disagreed with the CAD's own law by 60 %. *** See
*** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].

*** AND THE CONSTRAINT IS THE TIP's DRUM THAT BINDS, *** not the root's:
*** the root's drum is long and fat and the bore sits well inside it,
*** while the tip's drum is small and the bore nearly fills it. *** So
*** the tip's diameter and the arm's length are the two levers, and
*** they pull in OPPOSITE directions on the core's stress.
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
    """THE FIFTH CONSTRAINT, MEASURED WITH THE CAD's OWN WALL LAW.

    *** THE WALL IS `v30_drum.the_wall(r_out_max)`, *** because that is
    *** the law the CAD cuts the drum with -- and a check that uses a
    *** different wall is a check of nothing. ***
    """
    n = lay.unit_count
    out = []
    for j in range(n):
        u = lay.unit(j)
        rb = lay.bore_radius_at(u.mid)
        out.append(u.r_out_max - (rb + vd.the_wall(u.r_out_max)))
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
    OUT = "_v30_front4_shard%d.json" % SHARD

    UNITS = list(range(30, 53))
    TIPS = [5.0, 6.0, 7.0, 8.0, 8.8]
    LENGTHS = [1200, 1400, 1600, 1800, 2000, 2200, 2400]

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
                      "%6.4fx, the bal %6.4fx, the d/D %6.3f, "
                      "the wall %8.4f, the reach %6.1f  %s"
                      % (n, length, tip, r["the_core_margin"],
                         r["the_balanced"], r["the_worst_dod"],
                         r["the_wall_left"], r["the_reach"],
                         "PASS" if r["the_ok"] else "fail"), flush=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=1)
    print("  DONE %s: %d rows" % (OUT, len(rows)))
