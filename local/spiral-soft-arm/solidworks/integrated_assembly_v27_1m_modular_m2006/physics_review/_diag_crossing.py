"""FIND THE CROSSING -- THE UNIT COUNT WHERE THE BORE AND THE CORE BOTH
HOLD.

*** (2026-12-03) *** THE TRADE IS MEASURED: *** AT A FIXED LENGTH, TIP
*** AND BASE, *** THE BORE's SLACK RISES WITH THE UNIT COUNT (THE SAG
*** FALLS) *** AND THE CORE's MARGIN FALLS WITH IT (THE DRUMS GET
*** SHORTER, SO THE CORE's LAW's RADIUS FALLS). ***

*** *** SO THE ANSWER IS A CROSSING, NOT A GRID, *** and this module
*** finds the crossing by BISECTION on the unit count, *** using the
*** FULL CHAIN -- the real layout, the real seat, the real bore. ***

*** *** AND THE BISECTION HAS A PROBLEM THAT MUST BE HANDLED HONESTLY:
*** *** THE TWO CURVES ARE NOT NECESSARILY MONOTONE. *** The core's
*** margin is NOT monotone in `n` -- it goes up and down, because the
*** core's radius depends on the moment AND the drum's length, and
*** those move in opposite directions. *** So the crossing is FOUND BY
*** SCANNING THE UNIT COUNT AND TAKING THE BEST, NOT BY BISECTION. ***

*** SEE [[the-bisection-answers-the-first-unit-not-the-last]] -- the
*** same lesson: *** THE LAW's SHAPE DECIDES THE METHOD. ***
"""
import sys
import os
import math
import json
import time
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_seat as seat
import v30_rope as rope
import v29_print_segments as ps
from v30_drum import the_unit_geometry

SAFETY = seat.SAFETY
STRENGTH = vc.STRENGTH


def the_judge(n, tip, base, length):
    """THE FIVE CONSTRAINTS ON A REAL LAYOUT."""
    dtheta = vc.TOTAL_CURL / (n - 1)
    t0 = time.time()
    try:
        lay = vl.the_layout(n_units=n, dtheta_deg=dtheta, tip_dia_mm=tip,
                            length_mm=length, base_dia_mm=base,
                            use_cache=False)
    except Exception as e:
        return {"the_n": n, "the_ok": False, "the_why": str(e)[:90],
                "the_time": time.time() - t0}
    nn = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(nn)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn)]
    core_margin = STRENGTH / max(sig) if max(sig) > 0 else 0.0

    theta = math.radians(lay.dtheta_deg)
    segs, _bx, _by = ps.the_segments(lay)
    joints = ps.the_joints(lay, segs)
    worst_bal = None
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
                                   r_seat_max=jd.get("the_spigot_r_root_mm"),
                                   socket_depth=jd["the_socket_depth_mm"])
        if not res or "the_no_design" in res:
            continue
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
        v = r / rope.CABLE_DIA
        if worst_dod is None or v < worst_dod:
            worst_dod = v

    worst_bore = None
    for j in range(nn):
        u = lay.unit(j)
        wall = min(1.5, 0.35 * u.r_out_max)
        slack = u.r_out_max - (lay.bore_radius_at(u.mid) + wall)
        if worst_bore is None or slack < worst_bore:
            worst_bore = slack

    feas = (core_margin >= SAFETY and worst_bal >= SAFETY
            and worst_dod >= rope.MIN_BEND_D_OVER_D and worst_bore >= 0.0)
    return {"the_n": n, "the_ok": feas, "the_core_margin": core_margin,
            "the_balanced": worst_bal, "the_worst_dod": worst_dod,
            "the_bore_slack": worst_bore,
            "the_segments": len(segs),
            "the_max_seg": max(x.length_mm for x in segs),
            "the_max_dia": max(2 * x.max_radius_mm for x in segs),
            "the_span": lay.units[-1].x_end - lay.units[0].x_start,
            "the_turn": lay.dtheta_deg, "the_time": time.time() - t0}


def the_job(a):
    n, tip, base, length = a
    return the_judge(n, tip, base, length)


def the_run():
    # *** THE POINTS THE SCREEN SAID WERE BEST, *** AND A FINE SCAN OF
    # *** THE UNIT COUNT AT EACH. ***
    targets = []
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "_v30_band_partial.json"), encoding="utf-8") as f:
        d = json.load(f)
    rows = d["the_rows"]
    # *** THE BEST AT EACH LENGTH, BY THE BORE's SLACK. ***
    by_len = {}
    for r in rows:
        by_len.setdefault(r["the_length"], []).append(r)
    for L in sorted(by_len):
        best = sorted(by_len[L], key=lambda r: -r["the_bore_slack"])[:3]
        for b in best:
            targets.append((b["the_length"], b["the_tip"], b["the_base"]))
    # *** AND THE UNIT COUNTS AROUND EACH TARGET's BEST. ***
    jobs = []
    for (L, tip, base) in targets:
        for n in range(30, 61, 2):
            jobs.append((n, tip, base, L))
    print("THE CROSSING SEARCH", flush=True)
    print("=" * 120, flush=True)
    print()
    print("  the targets: %d, the points: %d" % (len(targets), len(jobs)),
          flush=True)
    print()
    t0 = time.time()
    out = []
    with ProcessPoolExecutor(max_workers=14) as ex:
        for i, r in enumerate(ex.map(the_job, jobs, chunksize=1)):
            r["the_len"], r["the_tip"], r["the_base"] = \
                jobs[i][3], jobs[i][1], jobs[i][2]
            out.append(r)
            if r["the_ok"]:
                print("  *** FEASIBLE *** the len %6.0f, the tip %4.1f, "
                      "the base %5.1f, n = %2d, the turn %7.3f, the core "
                      "%7.4fx, the balanced %7.4fx, the d/D %6.3f, "
                      "the bore %8.4f, %d segs"
                      % (r["the_len"], r["the_tip"], r["the_base"], r["the_n"],
                         r["the_turn"], r["the_core_margin"], r["the_balanced"],
                         r["the_worst_dod"], r["the_bore_slack"],
                         r["the_segments"]), flush=True)
    print("  %.0f s" % (time.time() - t0), flush=True)
    print()

    feas = [r for r in out if r["the_ok"]]
    print("  THE FEASIBLE: %d of %d" % (len(feas), len(out)), flush=True)
    print()
    if feas:
        print("  %6s %6s %6s %4s %9s %9s %9s %10s %6s %9s"
              % ("the len", "the tip", "the base", "n", "the core",
                 "BALANCED", "the d/D", "the bore", "segs", "the max seg"),
              flush=True)
        for r in sorted(feas, key=lambda r: (r["the_len"], r["the_n"])):
            print("  %6.0f %6.1f %6.1f %4d %9.4f %9.4f %9.3f %10.4f %6d "
                  "%9.1f"
                  % (r["the_len"], r["the_tip"], r["the_base"], r["the_n"],
                     r["the_core_margin"], r["the_balanced"],
                     r["the_worst_dod"], r["the_bore_slack"],
                     r["the_segments"], r["the_max_seg"]), flush=True)
        print()
        print("  THE LENGTHs WITH A SOLUTION: %s"
              % ", ".join("%.0f" % x for x in
                          sorted(set(r["the_len"] for r in feas))), flush=True)

    # *** THE NEAREST MISSES, *** so the answer is not just a yes/no. ***
    print()
    print("  THE NEAREST MISSES", flush=True)
    print()
    near = sorted(out, key=lambda r: -min(r["the_core_margin"],
                                          r["the_balanced"]))[:15]
    for r in near:
        why = []
        if r["the_core_margin"] < SAFETY:
            why.append("the core %.4f" % r["the_core_margin"])
        if r["the_balanced"] < SAFETY:
            why.append("the balance %.4f" % r["the_balanced"])
        if (r["the_worst_dod"] or 0) < 6.0:
            why.append("the d/D %.3f" % r["the_worst_dod"])
        if r["the_bore_slack"] < 0:
            why.append("the bore %.4f" % r["the_bore_slack"])
        print("  %6.0f %6.1f %6.1f %4d  %s"
              % (r["the_len"], r["the_tip"], r["the_base"], r["the_n"],
                 ", ".join(why)), flush=True)

    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "_v30_crossing.json"), "w", encoding="utf-8") as f:
        json.dump({"the_rows": out, "the_n": len(out)}, f, indent=1,
                  default=float)
    print()
    print("  written: _v30_crossing.json", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(the_run())
