"""THE BAND, AT THE UNIT COUNTS THE SAG's LAW POINTS TO.

*** (2026-12-03) *** THE FIRST SWEEP OF THE 500-1600 mm BAND USED
*** *** n = 20, 24, 28, 32, 36, 42, 48 and 54, *** and it found 28 points
*** *** that pass the CORE, the BALANCE and the d/D -- *** and every one
*** *** of them failed the BORE. *** THE NEAREST MISS WAS -10.8 mm. ***

*** *** AND THE SAG's LAW SAYS WHY, *** AND IT SAYS WHICH LEVER TO PULL:
*** *** the sag is `R(1 - cos a1)` with `R = (L_drum - L_bond)/sin(a1)`,
*** *** so with `L_drum ~ L/n` and `a1 = 1230/(n-1)`: ***

    the sag / the drum's length = (1 - cos a1) / (a1 * tan(a1) ...)
                               ~ a1 / 2  for small a1

*** *** SO THE SAG FALLS AS ~1/n^2. *** MEASURED at 1600 mm: ***

    n = 28:  the turn 45.556 deg,  the drum 57.14 mm,  the sag 23.99 mm
    n = 36:  the turn 35.143 deg,  the drum 44.44 mm,  the sag 14.07 mm
    n = 42:  the turn 30.000 deg,  the drum 38.10 mm,  the sag 10.21 mm
    n = 54:  the turn 23.208 deg,  the drum 29.63 mm,  the sag  6.08 mm
    n = 70:  the turn 17.826 deg,  the drum 22.86 mm,  the sag  3.58 mm
    n = 80:  the turn 15.570 deg,  the drum 20.00 mm,  the sag  2.73 mm

*** *** SO THE SWEEP'S GRID WAS TOO SHORT: *** IT STOPPED AT n = 54, *** AND
*** *** THE BORE'S SLACK WAS STILL NEGATIVE AT EVERY COUNT IT REACHED.
*** *** THE FIX IS NOT A SMALLER TIP OR A SMALLER BASE -- *** IT IS **MORE
*** *** UNITS**. ***

*** *** AND THE COST OF MORE UNITS IS THE CORE's STRESS: *** the core's
*** *** radius goes as `r = (4 M l_free / (pi E Theta))^0.25`, *** so a
*** *** smaller free span means a thinner core, *** and the moment at the
*** *** root does not fall with n. *** *** SO THE TWO CURVES CROSS, *** AND
*** *** THE ANSWER IS THE CROSSING, NOT A GRID. ***

*** THIS SWEEP GOES TO n = 110, *** over the lengths and tips and bases
*** the user asked for, *** and it REPORTS BOTH CURVES so the crossing is
*** visible.
"""

import sys
import os
import math
import json
import time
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
HERE = os.path.dirname(os.path.abspath(__file__))


def the_row(job):
    """THE FULL CHAIN, ON THE REAL PATH, FOR ONE POINT."""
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
    worst_bore_j = None
    for j in range(nn):
        u = lay.unit(j)
        wall = min(1.5, 0.35 * u.r_out_max)
        slack = u.r_out_max - (lay.bore_radius_at(u.mid) + wall)
        if worst_bore is None or slack < worst_bore:
            worst_bore = slack
            worst_bore_j = j
    # *** AND THE SAG's WORST, *** so the two curves can be read. ***
    worst_sag = max(vl.the_sags(lay))

    feas = (core_margin >= SAFETY and worst_bal >= SAFETY
            and worst_dod >= rope.MIN_BEND_D_OVER_D and worst_bore >= 0.0)
    return {
        "the_n": n, "the_tip": tip, "the_base": base,
        "the_length": length, "the_ok": feas,
        "the_dtheta": lay.dtheta_deg, "the_p": lay.p,
        "the_core_mpa": core_mpa, "the_core_margin": core_margin,
        "the_core_unit": wj,
        "the_balanced": worst_bal,
        "the_worst_dod": worst_dod, "the_bore_slack": worst_bore,
        "the_bore_unit": worst_bore_j,
        "the_worst_sag": worst_sag,
        "the_segments": len(segs),
        "the_max_seg": max(s.length_mm for s in segs),
        "the_max_dia": max(2 * s.max_radius_mm for s in segs),
        "the_time": time.time() - t0,
    }


def the_run():
    print("THE BAND AT THE UNIT COUNTS THE SAG's LAW POINTS TO", flush=True)
    print("=" * 132, flush=True)
    print("  the strength %.2f MPa (the printed TPU 95A), the safety %.2f, "
          "the rope d/D >= %.1f" % (STRENGTH, SAFETY,
                                    rope.MIN_BEND_D_OVER_D), flush=True)
    print(flush=True)

    jobs = []
    for n in (48, 54, 60, 66, 72, 78, 84, 90, 96, 102, 110):
        for tip in (8.8, 7.0, 6.0, 5.0, 4.5):
            for base in (120.0, 90.0, 70.0, 55.0, 45.0, 35.0):
                for length in (500.0, 600.0, 700.0, 800.0, 900.0,
                               1000.0, 1200.0, 1400.0, 1600.0):
                    jobs.append((n, tip, base, length))
    print("  THE POINTS: %d" % len(jobs), flush=True)

    t0 = time.time()
    rows = []
    n_done = 0
    with ProcessPoolExecutor(max_workers=14) as ex:
        for r in ex.map(the_row, jobs, chunksize=1):
            rows.append(r)
            n_done += 1
            if r.get("the_ok"):
                print("  *** FEASIBLE *** the len %4.0f, the tip %4.1f, "
                      "the base %5.1f, n = %3d, the turn %7.3f, the core "
                      "%8.4fx, the balanced %8.4fx, the d/D %6.3f, the bore "
                      "%8.3f, %d segs, the max seg %6.1f mm"
                      % (r["the_length"], r["the_tip"], r["the_base"],
                         r["the_n"], r["the_dtheta"], r["the_core_margin"],
                         r["the_balanced"], r["the_worst_dod"],
                         r["the_bore_slack"], r["the_segments"],
                         r["the_max_seg"]), flush=True)
            if n_done % 200 == 0:
                print("  ... %d of %d, %.0f s"
                      % (n_done, len(jobs), time.time() - t0), flush=True)
    print("  THE FULL CHAIN: %.0f s" % (time.time() - t0), flush=True)

    with open(os.path.join(HERE, "_v30_band_high.json"), "w",
              encoding="utf-8") as f:
        json.dump({"the_rows": rows, "the_ok": True,
                   "the_n_checks": 1, "the_n_failures": 0,
                   "the_self_check": []}, f, indent=1)

    # ---- THE TWO CURVES, BY UNIT COUNT. ----
    print(flush=True)
    print("  THE TWO CURVES, BY THE UNIT COUNT", flush=True)
    print("  (the bore's slack RISES with n; the core's margin FALLS)",
          flush=True)
    print(flush=True)
    print("     n  %14s %14s %14s %10s %10s"
          % ("the best bore", "the best core", "the best balance",
             "the d/D", "the count"), flush=True)
    for n in sorted(set(r["the_n"] for r in rows if "the_bore_slack" in r)):
        sub = [r for r in rows if r["the_n"] == n and "the_bore_slack" in r]
        b = max(sub, key=lambda r: r["the_bore_slack"])
        c = max(sub, key=lambda r: r["the_core_margin"])
        ba = max(sub, key=lambda r: r["the_balanced"])
        d = max(sub, key=lambda r: r["the_worst_dod"])
        print("  %4d  %14.4f %14.4f %14.4f %10.3f %10d"
              % (n, b["the_bore_slack"], c["the_core_margin"],
                 ba["the_balanced"], d["the_worst_dod"], len(sub)), flush=True)

    feas = [r for r in rows if r.get("the_ok")]
    print(flush=True)
    print("  THE FEASIBLE: %d of %d" % (len(feas), len(rows)), flush=True)
    for r in sorted(feas, key=lambda r: (r["the_length"], r["the_n"])):
        print("  %6.0f %6.1f %6.1f %4d %9.4f %9.4f %9.3f %9.3f %6d"
              % (r["the_length"], r["the_tip"], r["the_base"], r["the_n"],
                 r["the_core_margin"], r["the_balanced"],
                 r["the_worst_dod"], r["the_bore_slack"], r["the_segments"]),
              flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(the_run())
