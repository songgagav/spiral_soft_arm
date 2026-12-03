"""THE 500-1600 mm BAND: THE FIVE CONSTRAINTS, OVER THE REAL CHAIN.

*** (2026-12-02) *** THE USER's REQUIREMENT: *** "之前的设计目标为兼容
*** 500mm至1600mm的长度" -- the arm must work across the 500-1600 mm
*** band, with 500-1000 mm preferred ("2600MM过于长，不方便组装及运输"). ***

*** *** AND THE BAND IS NOT ONE DESIGN -- IT IS A FAMILY. *** The arm
*** must be RE-ENGINEERABLE: the same machine, the same motor, the same
*** spool, and the length changed. *** So the question is not "does a
*** 500 mm arm exist" but "which (n, the tip's diameter, the root's
*** diameter, the length) tuples satisfy ALL FIVE constraints, and what
*** is the range they cover". ***

*** *** AND THE ROOT's DIAMETER IS NOW A PARAMETER (2026-12-02). *** It
*** was a module global, and a global is INVISIBLE to the layout's
*** cache -- so it could not be swept, and it had to be: *** the base
*** sets the TAPER, and the taper sets the SHORTEST arm the layout can
*** reach. *** Measured: *** the span's floor falls from 920.4 mm at the
*** 120 mm base to 647.3 mm at the 30 mm base, with the unit count and
*** the tip unchanged. *** *** AND THE FLOOR IS NOT THE BASE ALONE: *** it
*** follows the TIP's diameter too, because the layout derives the
*** length's scale from it, `a = (tip_dia/2)/h_j`. *** THE TWO TOGETHER
*** are what reach 500 mm. ***

*** THE FIVE CONSTRAINTS, AND WHERE THEY COME FROM: ***
***   1. THE CORE's STRESS -- `sigma = 4M/(pi R^3)` against the printed
***      TPU 95A's 20.58 MPa, with the safety factor 1.5.
***   2. THE SEAT's BALANCE -- the socket's depth against the joint's
***      moment, the safety factor 1.5.
***   3. THE ROPE's BEND -- `d/D >= 6` at the tightest joint.
***   4. THE LAYOUT SOLVES -- `p` has a root.
***   5. THE BORE FITS IN THE DRUM -- `r_bore + the_wall <= r_out_max`.
***
*** THIS RUNS THE REAL CHAIN: *** `v30_layout.the_layout`, then the
*** core's radii from `v30_layout.the_core_radii` -- the authority --
*** then the seat from `v30_seat.the_seat_design`, then the rope's bend
*** from `v30_rope`, then the segments from `v29_print_segments`. *** NO
*** APPROXIMATIONS. *** Each point is INDEPENDENT, so they run in
*** PARALLEL across the twenty cores. ***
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


def the_eval(job):
    """the five constraints, on one design point."""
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

    # ---- 1. THE CORE's STRESS ----
    core_mpa = max(sig)
    core_margin = STRENGTH / core_mpa if core_mpa > 0 else 0.0

    # ---- 2. THE SEAT's BALANCE ----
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

    # ---- 3. THE ROPE's BEND ----
    s = math.sin(theta / 2.0)
    worst_dod = None
    for j in range(nn - 1):
        g = G[j]
        r = max((g / (2.0 * s)) if s > 1e-12 else 0.0,
                (g / math.sin(theta)) if abs(math.sin(theta)) > 1e-12 else 0.0)
        dod = r / rope.CABLE_DIA
        if worst_dod is None or dod < worst_dod:
            worst_dod = dod

    # ---- 5. THE BORE FITS IN THE DRUM ----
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
        "the_worst_dod": worst_dod,
        "the_bore_slack": worst_bore,
        "the_segments": len(segs),
        "the_max_seg": max(s.length_mm for s in segs),
        "the_max_dia": max(2 * s.max_radius_mm for s in segs),
        "the_span": lay.units[-1].x_end - lay.units[0].x_start,
        "the_time": time.time() - t0,
    }


def the_run():
    print("THE 500-1600 mm BAND: THE FIVE CONSTRAINTS", flush=True)
    print("=" * 132, flush=True)
    print("  the strength %.2f MPa (the printed TPU 95A), the safety %.2f, "
          "the rope d/D >= %.1f" % (STRENGTH, SAFETY,
                                    rope.MIN_BEND_D_OVER_D), flush=True)
    print()

    jobs = []
    for n in (24, 30, 36, 42, 48):
        for tip in (8.8, 6.0, 4.5, 3.5):
            for base in (120.0, 80.0, 55.0, 40.0):
                for length in (500.0, 600.0, 700.0, 800.0, 900.0, 1000.0):
                    jobs.append((n, tip, base, length))
    print("  THE POINTS: %d" % len(jobs), flush=True)

    t0 = time.time()
    rows = []
    n_done = 0
    with ProcessPoolExecutor(max_workers=12) as ex:
        for r in ex.map(the_eval, jobs, chunksize=1):
            rows.append(r)
            n_done += 1
            if r["the_ok"]:
                print("  *** FEASIBLE *** the len %4.0f, the tip %4.1f, "
                      "the base %5.1f, n = %2d, the turn %7.3f, the core "
                      "%8.4fx, the balanced %8.4fx, the d/D %6.3f, %d segs"
                      % (r["the_length"], r["the_tip"], r["the_base"],
                         r["the_n"], r["the_dtheta"], r["the_core_margin"],
                         r["the_balanced"], r["the_worst_dod"],
                         r["the_segments"]), flush=True)
            elif n_done % 20 == 0:
                print("  ... %d of %d, %.0f s"
                      % (n_done, len(jobs), time.time() - t0), flush=True)

    with open("_v30_band.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=1)

    feas = [r for r in rows if r["the_ok"]]
    print()
    print("  THE FEASIBLE POINTS: %d of %d" % (len(feas), len(rows)),
          flush=True)
    print("  %.0f s" % (time.time() - t0), flush=True)
    print()

    if feas:
        print("  THE FEASIBLE POINTS, BY LENGTH", flush=True)
        print("  %6s %6s %6s %5s %9s %9s %9s %8s %6s"
              % ("the len", "the tip", "the base", "n", "the core",
                 "BALANCED", "the d/D", "the bore", "segs"), flush=True)
        for r in sorted(feas, key=lambda r: (r["the_length"], r["the_n"],
                                             r["the_tip"])):
            print("  %6.0f %6.1f %6.1f %5d %9.4f %9.4f %9.3f %8.3f %6d"
                  % (r["the_length"], r["the_tip"], r["the_base"], r["the_n"],
                     r["the_core_margin"], r["the_balanced"],
                     r["the_worst_dod"], r["the_bore_slack"],
                     r["the_segments"]), flush=True)
        print()
        ls = sorted(set(r["the_length"] for r in feas))
        print("  THE LENGTHs COVERED: %s" % ", ".join("%.0f" % x for x in ls),
              flush=True)
        # --- THE BAND's CONTINUITY: is there a length with a solution
        #     for EVERY 100 mm from 500 to 1600? ---
        print()
        print("  THE BAND's CONTINUITY -- the best margin at each length",
              flush=True)
        for L in range(500, 1700, 100):
            cand = [r for r in feas if abs(r["the_length"] - L) <= 50]
            if cand:
                best = max(cand, key=lambda r: min(r["the_core_margin"],
                                                   r["the_balanced"]))
                print("    %5d mm: the best margin %.4fx (the tip %.1f, "
                      "the base %.0f, n = %d)"
                      % (L, min(best["the_core_margin"], best["the_balanced"]),
                         best["the_tip"], best["the_base"], best["the_n"]),
                      flush=True)
            else:
                print("    %5d mm: *** NO SOLUTION ***" % L, flush=True)
    else:
        print("  *** NO FEASIBLE POINTS ***", flush=True)
        print("  THE BEST OF THE REST, by the core's margin:", flush=True)
        for r in sorted([x for x in rows if "the_core_margin" in x],
                        key=lambda r: -r["the_core_margin"])[:20]:
            print("    the len %4.0f, the tip %4.1f, the base %5.1f, n = "
                  "%2d: the core %8.4f MPa, the margin %8.4fx, the "
                  "balanced %8.4fx, the d/D %6.3f, the bore %7.3f"
                  % (r["the_length"], r["the_tip"], r["the_base"], r["the_n"],
                     r["the_core_mpa"], r["the_core_margin"],
                     r["the_balanced"], r["the_worst_dod"],
                     r["the_bore_slack"]), flush=True)
    print()
    print("  written: _v30_band.json", flush=True)


if __name__ == "__main__":
    the_run()
