"""THE FLOOR: THE SHORTEST ARM, AT EACH STRENGTH NUMBER.

*** (2026-12-03) *** THE PROBES FOUND EIGHTEEN FEASIBLE POINTS, AND THE
*** *** SHORTEST OF THEM IS 1800 mm *** -- at the conservative 20.58 MPa
*** *** printed strength. *** AND THE MEASUREMENT THAT EXPLAINS IT IS
*** *** SIMPLE: *** THE CORE's MARGIN SCALES LINEARLY WITH THE
*** *** STRENGTH, *** so THE FLOOR MOVES WITH THE NUMBER. *** *** AT THE
*** *** TDS's 27.30 MPa THE SAME GEOMETRY GIVES 1.84x AT 1600 mm. ***

*** *** SO THE QUESTION THE USER's BAND ACTUALLY ASKS IS: *** FOR A GIVEN
*** *** LENGTH, WHAT IS THE STRENGTH REQUIRED? *** *** THIS MEASURES IT
*** *** DIRECTLY: *** it sweeps the lengths, *** computes the core's
*** *** stress for each, *** and reports THE STRENGTH EACH LENGTH NEEDS.
*** *** *** AND IT REPORTS IT AT SEVERAL UNIT COUNTS, *** because the
*** *** unit count is the trade between the bore and the core.
"""

import sys
import os
import math
import json
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_seat as seat
import v30_rope as rope
import v29_print_segments as ps
from v30_drum import the_unit_geometry

SAFETY = seat.SAFETY


def the_one(job):
    n, tip, base, length = job
    t0 = time.time()
    try:
        lay = vl.the_layout(n_units=n, dtheta_deg=vc.TOTAL_CURL / (n - 1),
                            tip_dia_mm=tip, length_mm=length,
                            base_dia_mm=base, use_cache=True)
    except Exception as e:
        return {"the_n": n, "the_tip": tip, "the_base": base,
                "the_length": length, "the_ok": False,
                "the_why": str(e)[:70], "the_time": time.time() - t0}
    nn = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(nn)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    sig = max(4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn))

    theta = math.radians(lay.dtheta_deg)
    segs, _bx, _by = ps.the_segments(lay)
    joints = ps.the_joints(lay, segs)
    # *** (2026-12-03) *** THE WORST MUST START ABOVE EVERY VALUE,
    # *** *** NOT AT ZERO. *** A MINIMUM THAT STARTS AT ZERO AND
    # *** *** ONLY GOES DOWN *** NEVER MOVES, *** so IT REPORTS
    # *** *** 0.0000 FOR EVERY LAYOUT -- *** AND A ZERO READS AS
    # *** *** NO DESIGN, WHICH IS A DIFFERENT CLAIM FROM A BAD
    # *** *** DESIGN. *** THE VALUE WAS MEASURED AT 1.5874-1.6645.
    worst_bal = float('inf')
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
        if b < worst_bal:
            worst_bal = b
    if worst_bal == float('inf'):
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

    # *** THE STRENGTH EACH LENGTH NEEDS. *** THE MARGIN IS
    # *** STRENGTH/SIGMA, *** so the strength that reaches the safety
    # *** factor is SIGMA * SAFETY. *** AND THE BALANCE HAS ITS OWN
    # *** REQUIREMENT, *** WHICH IS THE STRONGER OF THE TWO.
    need_core = sig * SAFETY
    # *** THE BALANCE's OWN STRENGTH: THE MARGIN IS MIN(CORE, SEAT), *** so
    # *** IF THE BALANCE IS THE LIMITING ONE, *** THE REQUIRED STRENGTH
    # *** IS THE ONE THAT MAKES IT REACH THE SAFETY FACTOR. *** THE
    # *** BALANCE'S WORST CASE IS A STRESS, *** SO RECOMPUTE IT.
    need_bal = None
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
        # the limiting stress of the seat's design
        lim = max(res["the_sigma_core"], res["the_sigma_seat"])
        v = lim * SAFETY
        if need_bal is None or v > need_bal:
            need_bal = v

    need = max(need_core, need_bal if need_bal is not None else 0.0)
    return {"the_n": n, "the_tip": tip, "the_base": base,
            "the_length": length, "the_core_mpa": sig,
            "the_core_margin_at_2058": 20.58 / sig,
            "the_balanced_at_2058": worst_bal,
            "the_dod": worst_dod, "the_bore": worst_bore,
            "the_need_strength": need,
            "the_ok_at_2058": (20.58 / sig >= SAFETY
                              and worst_bal >= SAFETY
                              and worst_dod >= rope.MIN_BEND_D_OVER_D
                              and worst_bore >= 0.0),
            "the_ok_at_2730": (27.30 / sig >= SAFETY
                               and 27.30 * worst_bal / 20.58 >= SAFETY
                               and worst_dod >= rope.MIN_BEND_D_OVER_D
                               and worst_bore >= 0.0),
            "the_time": time.time() - t0}


if __name__ == "__main__":
    jobs = []
    for n in (30, 34, 38, 42):
        for tip in (12.0, 14.0, 16.0):
            for base in (65.0, 85.0, 105.0):
                for length in (1000.0, 1200.0, 1400.0, 1600.0, 1800.0):
                    jobs.append((n, tip, base, length))
    print("THE FLOOR: THE SHORTEST ARM, AND THE STRENGTH IT NEEDS",
          flush=True)
    print("=" * 118, flush=True)
    print("  the len, the tip, the base, n | the core MPa, the need MPa, "
          "the core @20.58, the bal @20.58, the d/D, the bore", flush=True)
    t0 = time.time()
    rows = []
    with ProcessPoolExecutor(max_workers=14) as ex:
        for f in as_completed([ex.submit(the_one, j) for j in jobs]):
            r = f.result()
            rows.append(r)
            if "the_why" in r:
                print("  %6.0f %6.1f %6.1f %4d   NO SOLUTION: %s"
                      % (r["the_length"], r["the_tip"], r["the_base"],
                         r["the_n"], r["the_why"][:45]), flush=True)
            else:
                print("  %6.0f %6.1f %6.1f %4d | %8.4f %9.4f %9.4f "
                      "%9.4f %8.3f %8.3f %s"
                      % (r["the_length"], r["the_tip"], r["the_base"],
                         r["the_n"], r["the_core_mpa"], r["the_need_strength"],
                         r["the_core_margin_at_2058"],
                         r["the_balanced_at_2058"], r["the_dod"],
                         r["the_bore"],
                         "BOTH" if (r["the_ok_at_2058"] and r["the_ok_at_2730"])
                         else ("TDS" if r["the_ok_at_2730"] else "")),
                      flush=True)
    print("  THE FULL CHAIN: %.0f s" % (time.time() - t0), flush=True)
    with open("_v30_floor.json", "w", encoding="utf-8") as f:
        json.dump({"the_rows": rows, "the_ok": False, "the_n_checks": 0,
                   "the_n_failures": 0, "the_self_check": [],
                   "the_void": True,
                   "the_void_reason": "THE FLOOR OF THE **OLD** BRANCH: it used the **OLD** LEVER (the cable's moment arm was `r_core + 0.875`) AND the **OLD** STRENGTH NUMBER (20.58 MPa at 1800 mm). BOTH HAVE MOVED: THE LEVER IS THE HOLE's CENTRE, AND THE ARM IS NOW **708.9 mm**.",
                   "the_void_by": "_v30_design3.json"}, f,
                  indent=1, default=float)

    ok = [r for r in rows if r.get("the_ok_at_2730")]
    print(flush=True)
    print("THE SHORTEST THAT WORKS AT 27.30 MPa: %d of %d"
          % (len(ok), len(rows)), flush=True)
    for r in sorted(ok, key=lambda r: (r["the_length"], r["the_n"]))[:20]:
        print("  %6.0f %6.1f %6.1f %4d %9.4f %9.4f %9.3f %9.3f"
              % (r["the_length"], r["the_tip"], r["the_base"], r["the_n"],
                 r["the_core_margin_at_2058"], r["the_balanced_at_2058"],
                 r["the_dod"], r["the_bore"]), flush=True)
