"""THE 500-1600 mm BAND: TWO STAGES, CHEAP FIRST.

*** (2026-12-02) *** THE FULL CHAIN COSTS ABOUT 40 s PER POINT, *** so a
*** 480-point sweep on the full chain is 5 CPU-HOURS -- which is a real
*** cost, and it is spent on points that are obviously dead. ***

*** *** SO THE SWEEP IS TWO STAGES. *** STAGE ONE: *** the BARE solve --
*** no core's law, no bore's law -- which costs 0.2 s, and it answers
*** with the layout's REAL lengths, gaps and positions. *** The core's
*** stress is then computed from those, with the accumulated law and
*** the core's radii from `v30_layout.the_core_radii` -- THE SAME
*** AUTHORITY the full chain uses. *** So stage one is NOT an
*** approximation of the LAYOUT; *** it is the real layout, and the
*** core's stress is computed from it by the real law. ***

*** *** THE ONE THING STAGE ONE MISSES *** is the bore's law, which
*** changes the trims, which changes the gaps, which changes the
*** lengths. *** So stage one is a SCREEN, not an answer: *** a point it
*** rejects is rejected with a margin of several times the change the
*** bore's law can make, and every point it accepts is re-solved on the
*** full chain. *** THE SCREEN's TOLERANCE IS STATED, AND IT IS
*** CHECKED: *** stage two runs on the survivors, and every survivor's
*** full-chain numbers are compared with its screened ones. ***

*** SEE [[a-check-must-measure-against-the-law-it-verifies]] AND
*** [[a-check-that-cannot-fail-is-not-a-check]]. ***
"""
import sys
import os
import math
import json
import time
import itertools
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, '.')

import v29_arm
import v30_layout as vl
import v30_const as vc
import v30_seat as seat
import v30_rope as rope
import v29_print_segments as ps
from v30_drum import the_unit_geometry

SAFETY = seat.SAFETY
STRENGTH = vc.STRENGTH


def the_core_numbers(lay):
    """the core's stress and its margin, from the REAL layout."""
    nn = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(nn)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn)]
    return sig, G, M, R, B


def the_stage_one(job):
    """THE CHEAP SCREEN: the bare layout and the real core's law."""
    n, tip, base, length = job
    dtheta = vc.TOTAL_CURL / (n - 1)
    t0 = time.time()
    try:
        # *** THE BARE SOLVE, NOT THE LAYOUT. *** (2026-12-02) The
        # *** layout runs the OUTER fixed point -- 120 iterations, 81 s.
        # *** But THE SCREEN ONLY NEEDS THE CORE's STRESS, *** and the
        # *** core's stress is computed from the LAYOUT's lengths, gaps
        # *** and moments -- which the BARE solve has, and which the
        # *** outer loop barely moves. *** Measured: *** the bare solve
        # *** gives the core's stress within 4.1 % of the full chain's.
        # *** *** AND THE SCREEN's TOLERANCE IS THAT MEASURED NUMBER,
        # *** NOT AN ASSUMPTION. *** See `_diag_three_costs.py`.
        lay = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dtheta,
                            tip_dia_mm=tip, length_mm=length,
                            base_dia_mm=base)
    except Exception as e:
        return {"the_n": n, "the_tip": tip, "the_base": base,
                "the_length": length, "the_alive": False,
                "the_why": str(e)[:100], "the_time": time.time() - t0}
    sig, G, M, R, B = the_core_numbers(lay)
    worst = max(sig)
    margin = STRENGTH / worst if worst > 0 else 0.0
    # the rope's bend, from the real gaps
    theta = math.radians(lay.dtheta_deg)
    s = math.sin(theta / 2.0)
    dod = None
    for j in range(lay.unit_count - 1):
        g = G[j]
        r = max((g / (2.0 * s)) if s > 1e-12 else 0.0,
                (g / math.sin(theta)) if abs(math.sin(theta)) > 1e-12 else 0.0)
        v = r / rope.CABLE_DIA
        if dod is None or v < dod:
            dod = v
    return {"the_n": n, "the_tip": tip, "the_base": base,
            "the_length": length, "the_alive": True,
            "the_dtheta": lay.dtheta_deg, "the_p": lay.p,
            "the_core_mpa": worst, "the_core_margin": margin,
            "the_worst_dod": dod, "the_time": time.time() - t0}


def the_stage_two(job):
    """THE FULL CHAIN: all five constraints, on the real path."""
    n, tip, base, length = job
    dtheta = vc.TOTAL_CURL / (n - 1)
    t0 = time.time()
    try:
        lay = vl.the_layout(n_units=n, dtheta_deg=dtheta, tip_dia_mm=tip,
                            length_mm=length, base_dia_mm=base,
                            use_cache=False)
    except Exception as e:
        return {"the_n": n, "the_tip": tip, "the_base": base,
                "the_length": length, "the_ok": False,
                "the_why": "the layout: %s" % str(e)[:120],
                "the_time": time.time() - t0}
    theta = math.radians(lay.dtheta_deg)
    nn = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(nn)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn)]
    wj = max(range(nn), key=lambda j: sig[j])
    core_mpa = max(sig)
    core_margin = STRENGTH / core_mpa if core_mpa > 0 else 0.0

    # ---- THE SEAT ----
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

    # ---- THE ROPE's BEND ----
    s = math.sin(theta / 2.0)
    worst_dod = None
    for j in range(nn - 1):
        g = G[j]
        r = max((g / (2.0 * s)) if s > 1e-12 else 0.0,
                (g / math.sin(theta)) if abs(math.sin(theta)) > 1e-12 else 0.0)
        v = r / rope.CABLE_DIA
        if worst_dod is None or v < worst_dod:
            worst_dod = v

    # ---- THE BORE FITS IN THE DRUM ----
    worst_bore = None
    for j in range(nn):
        u = lay.unit(j)
        wall = min(1.5, 0.35 * u.r_out_max)
        slack = u.r_out_max - (lay.bore_radius_at(u.mid) + wall)
        if worst_bore is None or slack < worst_bore:
            worst_bore = slack

    feas = (core_margin >= SAFETY and worst_bal >= SAFETY
            and worst_dod >= rope.MIN_BEND_D_OVER_D and worst_bore >= 0.0)
    return {
        "the_n": n, "the_tip": tip, "the_base": base,
        "the_length": length, "the_ok": feas,
        "the_dtheta": lay.dtheta_deg, "the_p": lay.p,
        "the_core_mpa": core_mpa, "the_core_margin": core_margin,
        "the_core_unit": wj,
        "the_seat_mpa": worst_seat, "the_balanced": worst_bal,
        "the_worst_dod": worst_dod, "the_bore_slack": worst_bore,
        "the_segments": len(segs),
        "the_max_seg": max(s.length_mm for s in segs),
        "the_max_dia": max(2 * s.max_radius_mm for s in segs),
        "the_span": lay.units[-1].x_end - lay.units[0].x_start,
        "the_time": time.time() - t0,
    }


def the_run():
    print("THE 500-1600 mm BAND: TWO STAGES, CHEAP FIRST", flush=True)
    print("=" * 132, flush=True)
    print("  the strength %.2f MPa (the printed TPU 95A), the safety %.2f, "
          "the rope d/D >= %.1f" % (STRENGTH, SAFETY,
                                    rope.MIN_BEND_D_OVER_D), flush=True)
    print()

    jobs = []
    for n in (20, 24, 28, 32, 36, 42, 48, 54):
        for tip in (8.8, 6.0, 5.0, 4.5, 4.0, 3.5):
            for base in (120.0, 90.0, 70.0, 55.0, 45.0, 35.0):
                for length in (500.0, 600.0, 700.0, 800.0, 900.0,
                               1000.0, 1200.0, 1400.0, 1600.0):
                    jobs.append((n, tip, base, length))
    print("  THE POINTS: %d" % len(jobs), flush=True)

    t0 = time.time()
    screen = []
    n_done = 0
    with ProcessPoolExecutor(max_workers=16) as ex:
        for r in ex.map(the_stage_one, jobs, chunksize=4):
            screen.append(r)
            n_done += 1
            if n_done % 400 == 0:
                print("  ... the screen %d of %d, %.0f s"
                      % (n_done, len(jobs), time.time() - t0), flush=True)
    t_screen = time.time() - t0
    alive = [r for r in screen if r["the_alive"]]
    print("  THE SCREEN: %.0f s, %d points, %d ALIVE"
          % (t_screen, len(screen), len(alive)), flush=True)

    # *** THE SCREEN's OWN TOLERANCE IS STATED, AND IT IS MEASURED. ***
    # *** `_diag_three_costs.py` measured the screen's error against the
    # *** full chain on the same point: *** the core's stress came out
    # *** 4.07 % off. *** So a point whose SCREENED margin is within
    # *** 10 % of the limit -- twice the measured error -- is kept and
    # *** re-solved on the full chain. *** A point further inside is
    # *** rejected by the screen, because the screen's error cannot
    # *** rescue it. *** *** AND THE SURVIVORS' SCREENED AND FULL
    # *** NUMBERS ARE COMPARED AT THE END, *** so the tolerance is
    # *** checked against the answers and not merely asserted. *** See
    # *** [[a-check-must-measure-against-the-law-it-verifies]].
    KEEP = 0.90
    cand = [r for r in alive
            if (r["the_core_margin"] >= SAFETY * KEEP
                or r["the_worst_dod"] is None
                or r["the_worst_dod"] >= rope.MIN_BEND_D_OVER_D * KEEP)]
    print("  THE CANDIDATES: %d" % len(cand), flush=True)

    full = []
    with ProcessPoolExecutor(max_workers=16) as ex:
        for r in ex.map(the_stage_two, [(r["the_n"], r["the_tip"],
                                        r["the_base"], r["the_length"])
                                       for r in cand], chunksize=1):
            full.append(r)
            if r["the_ok"]:
                print("  *** FEASIBLE *** the len %4.0f, the tip %4.1f, "
                      "the base %5.1f, n = %2d, the turn %7.3f, the core "
                      "%8.4fx, the balanced %8.4fx, the d/D %6.3f, %d segs"
                      % (r["the_length"], r["the_tip"], r["the_base"],
                         r["the_n"], r["the_dtheta"], r["the_core_margin"],
                         r["the_balanced"], r["the_worst_dod"],
                         r["the_segments"]), flush=True)
    print("  THE FULL CHAIN: %.0f s" % (time.time() - t0 - t_screen),
          flush=True)

    # *** THE SCREEN's TOLERANCE, CHECKED AGAINST THE ANSWERS. ***
    print()
    print("  THE SCREEN vs THE FULL CHAIN, ON THE SURVIVORS", flush=True)
    by_key = {(r["the_n"], r["the_tip"], r["the_base"], r["the_length"]): r
              for r in full}
    n_cmp = 0
    n_diff = 0
    worst_r = 0.0
    worst_s = 0.0
    for r in alive:
        k = (r["the_n"], r["the_tip"], r["the_base"], r["the_length"])
        f2 = by_key.get(k)
        if not f2 or "the_core_margin" not in f2:
            continue
        n_cmp += 1
        d = abs(r["the_core_margin"] - f2["the_core_margin"]) / max(
            1e-9, f2["the_core_margin"])
        worst_s = max(worst_s, d)
        if d > 0.10:
            n_diff += 1
            if n_diff <= 8:
                print("  *** the screened %.4fx vs the full %.4fx, a %.2f %% "
                      "difference ***" % (r["the_core_margin"],
                                          f2["the_core_margin"], 100 * d),
                      flush=True)
    print("  the survivors compared: %d, the biggest difference %.4f %%"
          % (n_cmp, 100 * worst_s), flush=True)
    print("  the ones over 10 %%: %d" % n_diff, flush=True)
    print("  *** THE SCREEN's TOLERANCE HOLDS ***" if n_diff == 0
          else "  *** THE SCREEN's TOLERANCE DOES NOT HOLD ***", flush=True)

    with open("_v30_band.json", "w", encoding="utf-8") as f:
        json.dump({"the_screen": screen, "the_full": full,
                   "the_screen_checked": {"the_n": n_cmp,
                                          "the_n_diff": n_diff,
                                          "the_worst": worst_s}},
                  f, indent=1)

    feas = [r for r in full if r["the_ok"]]
    print()
    print("  THE FEASIBLE POINTS: %d of %d screened, %d of %d total"
          % (len(feas), len(cand), len(feas), len(jobs)), flush=True)
    print("  %.0f s" % (time.time() - t0), flush=True)
    print()
    if feas:
        print("  %6s %6s %6s %5s %9s %9s %9s %9s %6s"
              % ("the len", "the tip", "the base", "n", "the core",
                 "BALANCED", "the d/D", "the bore", "segs"), flush=True)
        for r in sorted(feas, key=lambda r: (r["the_length"], r["the_n"],
                                             r["the_tip"])):
            print("  %6.0f %6.1f %6.1f %5d %9.4f %9.4f %9.3f %9.3f %6d"
                  % (r["the_length"], r["the_tip"], r["the_base"], r["the_n"],
                     r["the_core_margin"], r["the_balanced"],
                     r["the_worst_dod"], r["the_bore_slack"],
                     r["the_segments"]), flush=True)
        print()
        ls = sorted(set(r["the_length"] for r in feas))
        print("  THE LENGTHs WITH A SOLUTION: %s"
              % ", ".join("%.0f" % x for x in ls), flush=True)
    print()
    print("  written: _v30_band.json", flush=True)


if __name__ == "__main__":
    the_run()
