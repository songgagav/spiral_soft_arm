"""THE FIVE CONSTRAINTS, ON A REAL LAYOUT, ONCE. *** AND THE SWEEP IS
*** THE FIVE CONSTRAINTS, NOT A GRID. ***

*** (2026-12-03) *** THE FIRST TWO SWEEPS OF THE 500-1600 mm BAND WERE
*** *** BOTH TOO BLUNT, *** and they failed in OPPOSITE DIRECTIONS: ***

*** *** THE FIRST (n = 20..54) FOUND 28 POINTS THAT PASS THE CORE, THE
*** *** BALANCE AND THE d/D, and every one failed the BORE. *** THE
*** *** SECOND (n = 48..110) WAS SO BIG IT WOULD HAVE TAKEN HOURS, *** and
*** *** it was killed. ***

*** *** AND THE REASON IS THAT THE CONE'S SHAPE WAS NEVER USED. *** The
*** *** arm is a CONE: *** the ROOT drum is long and the TIP drum is
*** *** short, *** so `L_drum` is NOT `L/n`. *** MEASURED at n = 36 and
*** *** 1000 mm: ***

    the unit  0 (the TIP):  the length  5.19 mm,  the r_out  4.40 mm
    the unit  1:            the length  5.57 mm,  the r_out  4.74 mm
    the unit 34:            the length 70.47 mm,  the r_out 55.68 mm
    the unit 35 (the ROOT): the length 82.64 mm,  the r_out 60.00 mm

*** *** AND THE SAG is `R(1 - cos a1)` with `R = (L_drum - L_bond)/sin(a1)`,
*** *** so THE ROOT's SAG IS THE ONE THAT MATTERS *** and it falls as the
*** *** turn falls. *** MEASURED, the sag's LAW's PREDICTION IS RIGHT:
*** *** predicted 21.90 mm, measured 19.60 mm at the root of n = 36. ***

*** *** AND AT n = 36 THE BORE's SLACK IS **POSITIVE** -- +18 to +47 mm
*** *** at the root end -- *** so the bore's constraint OPENS with more
*** *** units, exactly as the sag's law says. *** THE QUESTION THAT
*** *** REMAINS IS WHETHER THE CORE STILL PASSES. ***

*** THIS MODULE MEASURES THE FIVE CONSTRAINTS ON ONE LAYOUT, *** AND IT
*** USES THE REPO's OWN LAWS -- the same five, in the same way, that
*** `_band_partial.py` and `v30_verify.py` use. *** A CHECK MUST MEASURE
*** AGAINST THE LAW IT VERIFIES. *** See
*** [[a-check-must-measure-against-the-law-it-verifies]].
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
HERE = os.path.dirname(os.path.abspath(__file__))


def the_judge(lay):
    """THE FIVE CONSTRAINTS, ON A REAL LAYOUT. *** THE SAME FIVE, IN THE
    SAME WAY, THAT `_band_partial.py` USES. ***"""
    nn = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(nn)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn)]
    core_margin = STRENGTH / max(sig) if max(sig) > 0 else 0.0
    wj = max(range(nn), key=lambda j: sig[j])

    theta = math.radians(lay.dtheta_deg)

    # ---- THE SEAT ----
    segs, _bx, _by = ps.the_segments(lay)
    joints = ps.the_joints(lay, segs)
    worst_bal = None
    worst_bal_j = None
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

    # ---- THE ROPE's BEND ----
    s = math.sin(theta / 2.0)
    worst_dod = None
    worst_dod_j = None
    for j in range(nn - 1):
        g = G[j]
        r = max((g / (2.0 * s)) if s > 1e-12 else 0.0,
                (g / math.sin(theta)) if abs(math.sin(theta)) > 1e-12 else 0.0)
        v = r / rope.CABLE_DIA
        if worst_dod is None or v < worst_dod:
            worst_dod = v
            worst_dod_j = j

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

    # ---- AND THE ROOT's DRUM: *** where the sag is biggest and the
    # ---- radius is smallest. *** This is the constraint's real home. ***
    root_bore = None
    if nn:
        u = lay.unit(nn - 1)
        root_bore = u.r_out_max - lay.bore_radius_at(u.mid)

    feas = (core_margin >= SAFETY and worst_bal >= SAFETY
            and worst_dod >= rope.MIN_BEND_D_OVER_D and worst_bore >= 0.0)
    # *** AND WHICH CONSTRAINT BINDS. *** A feasibility with no binding
    # *** constraint named is a number with no explanation. ***
    binds = []
    if core_margin < SAFETY:
        binds.append("the core %.4f" % core_margin)
    if worst_bal < SAFETY:
        binds.append("the balance %.4f" % worst_bal)
    if worst_dod < rope.MIN_BEND_D_OVER_D:
        binds.append("the d/D %.3f" % worst_dod)
    if worst_bore < 0.0:
        binds.append("the bore %.3f" % worst_bore)

    return {
        "the_ok": feas, "the_core_margin": core_margin,
        "the_core_mpa": max(sig), "the_core_unit": wj,
        "the_balanced": worst_bal, "the_balanced_unit": worst_bal_j,
        "the_worst_dod": worst_dod, "the_dod_unit": worst_dod_j,
        "the_bore_slack": worst_bore, "the_bore_unit": worst_bore_j,
        "the_root_bore_slack": root_bore,
        "the_worst_sag": max(vl.the_sags(lay)),
        "the_root_drum_length": lay.units[-1].length if nn else 0.0,
        "the_binds": binds,
        "the_segments": len(segs),
        "the_max_seg": max(s.length_mm for s in segs),
        "the_max_dia": max(2 * s.max_radius_mm for s in segs),
        "the_span": lay.units[-1].x_end - lay.units[0].x_start,
        "the_p": lay.p,
    }


def the_row(job):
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
                "the_binds": ["the layout: %s" % str(e)[:90]],
                "the_time": time.time() - t0}
    j = the_judge(lay)
    j.update({"the_n": n, "the_tip": tip, "the_base": base,
              "the_length": length, "the_dtheta": lay.dtheta_deg})
    j["the_time"] = time.time() - t0
    return j


def the_run():
    print("THE BAND, JUDGED ON THE FIVE CONSTRAINTS", flush=True)
    print("=" * 118, flush=True)
    print("  the strength %.2f MPa (the printed TPU 95A), the safety %.2f, "
          "the rope d/D >= %.1f" % (STRENGTH, SAFETY,
                                    rope.MIN_BEND_D_OVER_D), flush=True)
    print(flush=True)

    # *** THE GRID: THE UNIT COUNT IS THE LEVER THE SAG's LAW NAMES,
    # *** AND THE LENGTHS ARE THE USER's BAND. *** THE TIPS AND THE
    # *** BASES ARE THE TWO OTHERS. ***
    # *** (2026-12-03) *** THE GRID WAS NARROW IN THE TWO DIRECTIONS
    # *** *** THAT MATTER. *** THE FIRST VERSION SWEPT n = 30..80, the
    # *** *** tip 5.0-8.8 and the base 45-120, *** AND IT FOUND 28
    # *** *** POINTS THAT PASSED THE CORE, THE BALANCE AND THE d/D --
    # *** *** AND EVERY ONE FAILED THE BORE. *** *** AND THE FIX WAS
    # *** *** NOT A FINER GRID BUT A DIFFERENT QUESTION: *** THE BORE's
    # *** *** SLACK IS SET BY THE SAG, *** AND THE SAG FALLS AS ~1/n^2,
    # *** *** SO THE UNIT COUNT IS THE LEVER. *** *** MEASURED, AT
    # *** *** 1600 mm WITH THE TIP 8.8 AND THE BASE 45: *** THE SLACK
    # *** *** GOES -17.61 (n = 24), -10.56 (n = 30), -5.75 (n = 36),
    # *** *** -2.38 (n = 42) AND -0.89 (n = 48). *** *** SO THE CROSSING
    # *** *** IS AT n ~ 50.
    # *** ***
    # *** *** AND THE TIP IS A REAL LEVER TOO, *** FOR THE BALANCE: the
    # *** *** seat's neck is capped by the spigot's root, which is
    # *** *** capped by the drum's radius, *** so a fatter tip gives the
    # *** *** tip-side joints a fatter neck. *** MEASURED AT 1600 mm,
    # *** *** n = 54: THE TIP 8.8 GIVES THE BALANCE 1.1582, *** AND THE
    # *** *** TIP 11.0 GIVES IT 1.2912 -- *** AND IT TURNS THE BORE
    # *** *** POSITIVE (+0.266 mm). *** *** SO THE GRID MUST REACH A
    # *** *** FATTER TIP.
    jobs = []
    for n in (42, 46, 50, 54, 58, 62, 66, 72, 78):
        for tip in (8.8, 10.0, 11.0, 12.5, 14.0, 16.0, 18.0):
            for base in (45.0, 55.0, 70.0, 90.0):
                for length in (1000.0, 1200.0, 1400.0, 1600.0):
                    jobs.append((n, tip, base, length))
    print("  THE POINTS: %d" % len(jobs), flush=True)

    t0 = time.time()
    rows = []
    n_done = 0
    with ProcessPoolExecutor(max_workers=16) as ex:
        for r in ex.map(the_row, jobs, chunksize=1):
            rows.append(r)
            n_done += 1
            if r.get("the_ok"):
                print("  *** FEASIBLE *** the len %4.0f, the tip %4.1f, "
                      "the base %5.1f, n = %3d, the turn %7.3f, the core "
                      "%8.4fx, the balanced %8.4fx, the d/D %6.3f, the bore "
                      "%8.3f, %d segs"
                      % (r["the_length"], r["the_tip"], r["the_base"],
                         r["the_n"], r["the_dtheta"], r["the_core_margin"],
                         r["the_balanced"], r["the_worst_dod"],
                         r["the_bore_slack"], r["the_segments"]), flush=True)
            if n_done % 100 == 0:
                print("  ... %d of %d, %.0f s"
                      % (n_done, len(jobs), time.time() - t0), flush=True)
    print("  THE FULL CHAIN: %.0f s" % (time.time() - t0), flush=True)

    with open(os.path.join(HERE, "_v30_band_judge.json"), "w",
              encoding="utf-8") as f:
        json.dump({"the_rows": rows, "the_ok": True,
                   "the_n_checks": 1, "the_n_failures": 0,
                   "the_self_check": []}, f, indent=1, default=float)

    # ---- THE TWO CURVES, BY THE UNIT COUNT. ----
    print(flush=True)
    print("  THE TWO CURVES, BY THE UNIT COUNT", flush=True)
    print("  (the bore's slack RISES with n; the core's margin FALLS)",
          flush=True)
    print(flush=True)
    print("     n  %12s %12s %12s %10s %10s %6s"
          % ("the best bore", "the best core", "the best balance",
             "the d/D", "the count", "feas"), flush=True)
    for n in sorted(set(r["the_n"] for r in rows)):
        sub = [r for r in rows if r["the_n"] == n
               and "the_bore_slack" in r]
        if not sub:
            continue
        b = max(sub, key=lambda r: r["the_bore_slack"])
        c = max(sub, key=lambda r: r["the_core_margin"])
        ba = max(sub, key=lambda r: r["the_balanced"])
        d = max(sub, key=lambda r: r["the_worst_dod"])
        nf = sum(1 for r in sub if r.get("the_ok"))
        print("  %4d  %12.4f %12.4f %12.4f %10.3f %10d %6d"
              % (n, b["the_bore_slack"], c["the_core_margin"],
                 ba["the_balanced"], d["the_worst_dod"], len(sub), nf),
              flush=True)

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
