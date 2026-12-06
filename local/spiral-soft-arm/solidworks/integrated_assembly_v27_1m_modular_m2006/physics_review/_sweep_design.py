"""THE DESIGN SPACE, SWEPT -- THE UNIT COUNT IS CHOSEN, NOT GUESSED.

*** (2026-12-01) *** The earlier table of the design space was
*** computed against the OLD module-level turn: the ARC GEOMETRY was
*** solved at 30 deg (the module's `TH`) while the layout was solved at
*** the candidate's turn. *** So the sag -- and the bore -- were the
*** 30-deg ones at every candidate, and the table's "30 units is the
*** best" conclusion was measured on the wrong geometry. *** *** This
*** sweep solves the LAYOUT at each candidate, with the arc geometry
*** built from THAT layout's own turn. ***

*** THE MARGIN THAT MATTERS IS THE WORST OF THE TWO PATHS. *** The
*** core carries the moment over its arc; the seat carries its share
*** through the socket. *** The joint's angle is the sum of their
*** compliances, so the design point is where the two margins are
*** EQUAL. *** See [[the-seat-is-a-parallel-path-not-a-stiffness-match]].

*** AND THE CHECKS ARE REAL CHECKS. *** A sweep that prints a table is
*** not a check. *** Each row must be verified against the law that
*** produced it: the core's stress must come from the core's own
*** section modulus, the seat's from its own, and the total curl must
*** be the contract's 1230 deg.
"""
import sys
import math
import json
import time

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_seat as seat
import v29_print_segments as ps
from v30_drum import the_unit_geometry

STRENGTH = vc.STRENGTH
SAFETY = seat.SAFETY
TARGET = vc.TOTAL_CURL

N_LIST = [14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34, 36, 38, 40]


def the_evaluate(lay):
    """The worst core stress, the worst seat stress, and the balanced
    margin -- all from the layout's OWN geometry."""
    n = lay.unit_count
    theta = math.radians(lay.dtheta_deg)
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)

    # ---- the core, on its own section modulus -------------------------
    worst_core = 0.0
    worst_core_j = -1
    for j in range(n):
        s = 4.0 * m_acc[j] / (math.pi * radii[j] ** 3)
        if s > worst_core:
            worst_core, worst_core_j = s, j

    # ---- the seams ----------------------------------------------------
    segs, _, _ = ps.the_segments(lay)
    joints = ps.the_joints(lay, segs)
    worst_seat = 0.0
    worst_bal = 1e9
    seat_rows = []
    for jd in joints:
        x = jd["the_x_mm"]
        idx = None
        for k in range(n):
            u = lay.unit(k)
            if u.x_start <= x <= u.x_start + u.length:
                idx = k
                break
        if idx is None:
            continue
        R, a1, sag = the_unit_geometry(lengths[idx], gaps[idx], bonds[idx], theta)
        l_free = R * theta
        res = seat.the_seat_design(m_acc[idx], theta, l_free,
                                   lengths[idx] + gaps[idx], vc.E,
                                   jd["the_spigot_length_mm"],
                                   socket_depth=jd["the_socket_depth_mm"])
        if res is None or "the_no_design" in res:
            worst_bal = 0.0
            seat_rows.append({"the_unit": idx, "the_design": None,
                              "the_reason": (res or {}).get("the_no_design",
                                                            "no design")})
            continue
        worst_seat = max(worst_seat, res["the_sigma_seat"])
        worst_bal = min(worst_bal, res["the_balanced"])
        seat_rows.append({
            "the_unit": idx,
            "the_reach_mm": jd["the_spigot_length_mm"],
            "the_l_free_mm": l_free,
            "the_r_seat_mm": res["the_r_seat"],
            "the_r_core_mm": res["the_r_core"],
            "the_sigma_core_mpa": res["the_sigma_core"],
            "the_sigma_seat_mpa": res["the_sigma_seat"],
            "the_balanced": res["the_balanced"],
        })

    # ---- the motor ----------------------------------------------------
    tens = vl.the_tensions(n, lay.dtheta_deg)
    tau = tens[-1] * vc.SPOOL_R / 1000.0

    return {
        "the_n": n,
        "the_dtheta": lay.dtheta_deg,
        "the_total_curl": lay.dtheta_deg * (n - 1),
        "the_span_mm": lay.length_mm,
        "the_worst_core_mpa": worst_core,
        "the_worst_core_unit": worst_core_j,
        "the_core_margin": STRENGTH / worst_core if worst_core > 0 else 0.0,
        "the_worst_seat_mpa": worst_seat,
        "the_seat_margin": STRENGTH / worst_seat if worst_seat > 0 else 0.0,
        "the_balanced": worst_bal,
        "the_tip_tension_n": tens[0],
        "the_root_tension_n": tens[-1],
        "the_motor_torque_nm": tau,
        "the_motor_load": tau / 0.78,
        "the_seams": seat_rows,
    }


def main():
    print("=" * 108)
    print("THE DESIGN SPACE, SWEPT -- each row's LAYOUT solved at its own turn")
    print("=" * 108)
    print()
    rows = []
    for n in N_LIST:
        dtheta = TARGET / (n - 1)
        t0 = time.time()
        try:
            lay = vl.the_layout(n_units=n, dtheta_deg=dtheta, use_cache=True)
        except Exception as e:
            print("  n = %2d: the layout FAILED: %s" % (n, e))
            continue
        r = the_evaluate(lay)
        r["the_seconds"] = time.time() - t0
        # *** THE ROW MUST MEASURE ITSELF, NOT THE DESIGN. *** (2026-12-01)
        # *** The first sweep's rows n=22..38 ALL reported the design's
        # *** turn (42.4138 deg) and the design's curl, because the
        # *** cache rebuild took the turn from `v30_const` and not from
        # *** the override. *** So every row was the design's geometry
        # *** under a different label, and the sweep's "ranking" was
        # *** measured on the design repeated nine times. *** *** So
        # *** THE ROW CHECKS ITS OWN TURN AND ITS OWN CURL. *** A sweep
        # *** that cannot tell the design from a candidate is not a
        # *** sweep. *** See [[a-check-must-measure-against-the-law-it-verifies]].
        if abs(r["the_dtheta"] - dtheta) > 1e-6:
            raise AssertionError(
                "n = %d asked for the turn %.4f deg but the layout came "
                "back with %.4f deg -- the row is measuring something "
                "else" % (n, dtheta, r["the_dtheta"]))
        if abs(r["the_total_curl"] - TARGET) > 1e-6:
            raise AssertionError(
                "n = %d's curl is %.4f deg, not the contract's %.4f deg"
                % (n, r["the_total_curl"], TARGET))
        rows.append(r)
        print("  n = %2d, the turn %8.4f deg, the curl %8.3f deg: "
              "the core %7.3f MPa (%.4fx), the seat %7.3f MPa (%.4fx), "
              "the BALANCED %.4fx, the motor %5.1f %%  [%.0f s]"
              % (r["the_n"], r["the_dtheta"], r["the_total_curl"],
                 r["the_worst_core_mpa"], r["the_core_margin"],
                 r["the_worst_seat_mpa"], r["the_seat_margin"],
                 r["the_balanced"], 100.0 * r["the_motor_load"],
                 r["the_seconds"]))
        with open("_v30_sweep.json", "w", encoding="utf-8") as f:
            json.dump(rows, f, indent=1)

    print()
    print("  THE FEASIBLE ROWS (the balanced margin >= %.2fx):"
          % SAFETY)
    print()
    print("  %-5s %-11s %-11s %-11s %-11s %-11s %-9s %-9s"
          % ("n", "the turn", "the core", "the core m", "the seat",
             "the seat m", "BALANCED", "the motor"))
    for r in rows:
        if r["the_balanced"] >= SAFETY:
            print("  %-5d %-11.4f %-11.3f %-11.4f %-11.3f %-11.4f "
                  "%-9.4f %-9.1f%%"
                  % (r["the_n"], r["the_dtheta"], r["the_worst_core_mpa"],
                     r["the_core_margin"], r["the_worst_seat_mpa"],
                     r["the_seat_margin"], r["the_balanced"],
                     100.0 * r["the_motor_load"]))
    print()
    feas = [r for r in rows if r["the_balanced"] >= SAFETY]
    if feas:
        best = max(feas, key=lambda r: r["the_balanced"])
        print("  *** THE BEST FEASIBLE: n = %d, the turn %.4f deg, "
              "the balanced margin %.4fx ***"
              % (best["the_n"], best["the_dtheta"], best["the_balanced"]))
        # *** the closest to the author's 30 deg, among the feasible ***
        near = min(feas, key=lambda r: abs(r["the_dtheta"] - 30.0))
        print("  *** THE CLOSEST TO THE AUTHOR's 30 deg, among the feasible: "
              "n = %d, the turn %.4f deg, the balanced margin %.4fx ***"
              % (near["the_n"], near["the_dtheta"], near["the_balanced"]))
    else:
        print("  *** NO ROW IS FEASIBLE ***")


if __name__ == "__main__":
    main()
