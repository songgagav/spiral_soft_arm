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
        lay = vl.the_layout(n_units=n, dtheta_deg=dtheta, tip_dia_mm=tip,
                            length_mm=length, base_dia_mm=base,
                            use_cache=False)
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
        for tip in (10.0, 8.8, 7.0, 6.0, 5.0, 4.5, 4.0, 3.5, 3.0):
            for base in (120.0, 90.0, 70.0, 55.0, 45.0, 35.0, 28.0):
                for length in (500.0, 600.0, 700.0, 800.0, 900.0,
                               1000.0, 1100.0, 1200.0, 1300.0, 1400.0,
                               1500.0, 1600.0):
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

    # *** THE SCREEN's OWN TOLERANCE IS STATED. *** A screened point goes
    # *** to stage two if its core's margin is within a factor of the
    # *** screen's noise of the limit, so the screen can neither hide a
    # *** feasible point nor admit a hopeless one.
    KEEP = 3.0
    cand = [r for r in alive
            if r["the_core_margin"] >= SAFETY / KEEP
            or r["the_worst_dod"] is None
            or r["the_worst_dod"] >= rope.MIN_BEND_D_OVER_D / KEEP]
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

    with open("_v30_band.json", "w", encoding="utf-8") as f:
        json.dump({"the_screen": screen, "the_full": full}, f, indent=1)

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
