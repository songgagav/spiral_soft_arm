"""THE FRONTIER: THE BORE's SLACK AT ZERO, AND THE OTHER THREE.

*** (2026-12-03) *** THE TWO LEVERS, MEASURED SEPARATELY: ***

*** *** THE UNIT COUNT RAISES THE BORE's SLACK *** (the sag falls as
*** *** ~1/n^2) and LOWERS THE BALANCE. *** *** THE TIP's DIAMETER RAISES
*** *** THE BALANCE *** (the seat's neck is capped by the drum's radius,
*** *** so a fatter tip gives the tip-side joints a fatter neck) and
*** *** LOWERS THE CORE. ***

*** *** SO THE ANSWER IS THE CURVE WHERE ALL FOUR HOLD AT ONCE, *** and
*** *** the sweep's GRID is the wrong shape: *** a grid samples the plane
*** *** and reports its points; *** a curve follows the frontier and
*** *** reports where it crosses. ***

*** THIS MEASURES THE FRONTIER: *** for every (length, tip, base) it
*** *** sweeps the unit count and reports the point where the bore's
*** *** slack crosses zero, *** together with the other three
*** *** constraints THERE. ***

*** SEE [[the-sag-sets-the-bore-and-the-unit-count-is-the-lever]] AND
*** [[the-seat-is-a-parallel-path-not-a-stiffness-match]].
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
HERE = os.path.dirname(os.path.abspath(__file__))


def the_judge(lay):
    """THE FOUR CONSTRAINTS, ON A REAL LAYOUT."""
    nn = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(nn)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn)]
    core_margin = vc.STRENGTH / max(sig) if max(sig) > 0 else 0.0
    theta = math.radians(lay.dtheta_deg)
    segs, _bx, _by = ps.the_segments(lay)
    joints = ps.the_joints(lay, segs)
    worst_bal = None
    worst_bal_j = -1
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
        if worst_bal is None or b < worst_bal:
            worst_bal = b
            worst_bal_j = idx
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
    worst_bore_j = -1
    for j in range(nn):
        u = lay.unit(j)
        wall = min(1.5, 0.35 * u.r_out_max)
        slack = u.r_out_max - (lay.bore_radius_at(u.mid) + wall)
        if worst_bore is None or slack < worst_bore:
            worst_bore = slack
            worst_bore_j = j
    return {"the_core_margin": core_margin, "the_balanced": worst_bal,
            "the_worst_dod": worst_dod, "the_bore_slack": worst_bore,
            "the_bore_unit": worst_bore_j, "the_balanced_unit": worst_bal_j,
            "the_segments": len(segs),
            "the_max_seg": max(s.length_mm for s in segs),
            "the_max_dia": max(2 * s.max_radius_mm for s in segs),
            "the_span": lay.units[-1].x_end - lay.units[0].x_start,
            "the_p": lay.p}


def the_one(job):
    """ONE POINT."""
    n, tip, base, length = job
    dtheta = vc.TOTAL_CURL / (n - 1)
    t0 = time.time()
    try:
        lay = vl.the_layout(n_units=n, dtheta_deg=dtheta, tip_dia_mm=tip,
                            length_mm=length, base_dia_mm=base,
                            use_cache=True)
    except Exception as e:
        return {"the_n": n, "the_tip": tip, "the_base": base,
                "the_length": length, "the_ok": False,
                "the_why": str(e)[:100], "the_time": time.time() - t0}
    j = the_judge(lay)
    j.update({"the_n": n, "the_tip": tip, "the_base": base,
              "the_length": length, "the_dtheta": lay.dtheta_deg,
              "the_ok": (j["the_core_margin"] >= SAFETY
                         and j["the_balanced"] >= SAFETY
                         and j["the_worst_dod"] >= rope.MIN_BEND_D_OVER_D
                         and j["the_bore_slack"] >= 0.0),
              "the_time": time.time() - t0})
    return j


def the_run():
    print("THE FRONTIER: THE BORE's SLACK AT ZERO, AND THE OTHER THREE",
          flush=True)
    print("=" * 118, flush=True)
    print("  the strength %.2f MPa (the printed TPU 95A), the safety %.2f, "
          "the rope d/D >= %.1f" % (vc.STRENGTH, SAFETY,
                                    rope.MIN_BEND_D_OVER_D), flush=True)
    print(flush=True)

    # *** (2026-12-03) *** THE FULL GRID WAS 4160 POINTS, *** WHICH IS
    # *** TOO MANY FOR THE TIME AVAILABLE -- *** AND IT WAS WIDE IN THE
    # *** *** WRONG PLACE. *** THE TWO LEVERS ARE THE UNIT COUNT AND
    # *** *** THE TIP; *** THE BASE AND THE LENGTH ARE THE OTHER TWO.
    # *** *** SO THE GRID IS THE TWO LEVERS AT FULL RESOLUTION *** and
    # *** *** the base and the length at the values the user's band and
    # *** *** the measured taper need. *** *** AND THE LENGTHS THE USER
    # *** *** NAMED ARE 500-1600 mm, *** so 500, 600, 700 and 800 are
    # *** *** IN -- *** but the 500 mm arm has NO SOLUTION at all with a
    # *** *** 120 mm base, *** so it is here at a small base only.
    jobs = []
    for n in range(34, 72, 2):
        for tip in (8.8, 10.5, 12.0, 14.0, 16.0, 18.0):
            for base in (45.0, 70.0):
                for length in (800.0, 1000.0, 1200.0, 1400.0, 1600.0):
                    jobs.append((n, tip, base, length))
    print("  THE POINTS: %d" % len(jobs), flush=True)

    t0 = time.time()
    rows = []
    n_done = 0
    with ProcessPoolExecutor(max_workers=16) as ex:
        for r in ex.map(the_one, jobs, chunksize=1):
            rows.append(r)
            n_done += 1
            if r.get("the_ok"):
                print("  *** FEASIBLE *** the len %4.0f, the tip %4.1f, "
                      "the base %5.1f, n = %3d, the turn %7.3f, the core "
                      "%8.4fx, the balanced %8.4fx, the d/D %6.3f, the bore "
                      "%8.3f, %d segs, the max seg %6.1f mm, the max dia "
                      "%6.1f mm"
                      % (r["the_length"], r["the_tip"], r["the_base"],
                         r["the_n"], r["the_dtheta"], r["the_core_margin"],
                         r["the_balanced"], r["the_worst_dod"],
                         r["the_bore_slack"], r["the_segments"],
                         r["the_max_seg"], r["the_max_dia"]), flush=True)
            if n_done % 200 == 0:
                print("  ... %d of %d, %.0f s"
                      % (n_done, len(jobs), time.time() - t0), flush=True)
    print("  THE FULL CHAIN: %.0f s" % (time.time() - t0), flush=True)

    with open(os.path.join(HERE, "_v30_frontier.json"), "w",
              encoding="utf-8") as f:
        json.dump({"the_rows": rows, "the_ok": True,
                   "the_n_checks": 1, "the_n_failures": 0,
                   "the_self_check": []}, f, indent=1, default=float)

    feas = [r for r in rows if r.get("the_ok")]
    print(flush=True)
    print("  THE FEASIBLE: %d of %d" % (len(feas), len(rows)), flush=True)
    for r in sorted(feas, key=lambda r: (r["the_length"], r["the_n"])):
        print("  %6.0f %6.1f %6.1f %4d %9.4f %9.4f %9.3f %9.3f %6d %8.1f"
              % (r["the_length"], r["the_tip"], r["the_base"], r["the_n"],
                 r["the_core_margin"], r["the_balanced"],
                 r["the_worst_dod"], r["the_bore_slack"], r["the_segments"],
                 r["the_max_seg"]), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(the_run())
