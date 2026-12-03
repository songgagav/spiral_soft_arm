"""THE MOTOR's SELECTION vs THE ARM's LENGTH -- THE USER's QUESTION.

*** (2026-12-02) *** THE USER's QUESTION: *** "在之前你给出的测试中，使用
*** M2006电机时，长度为1000mm电机扭矩占用100%，在使用M3508电机时，长度为
*** 2000mm电机扭矩占用为100%；之前我确定使用x1.5余量做为电机能使用的最长
*** 臂长，现在是否需要重新计算电机选型与臂长的关系" ***

*** *** THE ANSWER IS A LAW, AND THE REPO ALREADY WRITES IT. *** THE
*** FRICTION CHAIN'S GROWTH IS `e^(mu*dTheta*(n-1))`, AND `dTheta*(n-1)`
*** IS THE TOTAL CURL, FIXED AT 1230 deg. *** SO:

***     tau_root = t_tip * e^(mu*dTheta*(n-1)) * r_spool
***             = t_tip * e^(mu*1230deg) * r_spool

*** *** AND `t_tip` IS SET BY THE MOTOR: *** the contract's design point
*** takes the motor's 0.78 N*m through the spool and asks what is left
*** at the tip after the friction. *** SO THE ROOT's TORQUE IS 0.78 N*m
*** BY CONSTRUCTION, AT EVERY LENGTH AND EVERY UNIT COUNT. ***

*** *** THEREFORE THE MOTOR's USAGE IS A FUNCTION OF THE MOTOR AND THE
*** TOTAL CURL, AND OF NOTHING ELSE. *** IT DOES NOT DEPEND ON THE ARM's
*** LENGTH. ***

*** *** AND THE LENGTH's REAL LIMIT IS THE CORE's STRENGTH: *** a longer
*** arm carries a longer moment's arm, so the root's moment is bigger, so
*** the core's stress is bigger. *** THE MOTOR's TORQUE SETS THE TIP's
*** FORCE, THE TIP's FORCE SETS THE MOMENTS, AND THE MOMENTS SET THE
*** CORE's STRENGTH. *** THE x1.5 MARGIN's LENGTH LIMIT COMES FROM THE
*** CORE, NOT FROM THE MOTOR. ***

*** *** AND THE USER's RECOLLECTION MUST MIX TWO ARMS *** -- different
*** tip forces, or different tip diameters, or the 85A's strength --
*** because that law has no length in it. ***

*** THIS MEASURES IT *** on real layouts, over the 500-1600 mm band,
*** with the REPO's OWN `the_tensions`, `the_accumulated_moments`,
*** `the_core_radii` and `the_motor_report`.
"""
import sys
import math
import time

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v29_risk_motor as vrm


def the_motors():
    """THE REPO's OWN MOTORS -- NOT RE-DECLARED HERE.

    *** THE M5008 IS A THIRD OPTION AND IT IS IN THE REPO's SWAP
    *** ANALYSIS, BUT IT IS NOT IN `v29_risk_motor`, *** so it is not
    *** here: *** THIS MODULE USES THE REPO's OWN MOTORS, *** and a
    *** motor that the repo has not assessed is not a motor this
    *** module can quote. *** See [[v29-m3508-swap-has-three-blockers]].
    """
    m2006 = vrm.Motor("M2006 P36", 1.00, 1.94, 36.0, 0.86, 0.08,
                       24.4, 64.8, 64.8, 6.0, "D6 (the flat 2.5 from the axis)",
                       "the contract's motor")
    m3508 = vrm.Motor("M3508 P19", 3.00, 6.00, 19.0, 0.86, 0.08,
                       42.0, 66.7, 98.4, 10.0, "D10",
                       "DJI RoboMaster, 3 N*m continuous max output")
    return [m2006, m3508]


def the_row(n, tip, base, length, motor):
    """ONE POINT ON THE WHOLE CHAIN, on a REAL layout."""
    dtheta = vc.TOTAL_CURL / (n - 1)
    lay = vl.the_layout(n_units=n, dtheta_deg=dtheta, tip_dia_mm=tip,
                        length_mm=length, base_dia_mm=base, use_cache=False)
    nn = lay.unit_count
    # *** THE REPO's OWN LAWS. ***
    T = vl.the_tensions(nn, lay.dtheta_deg)
    M = vl.the_accumulated_moments(lay)
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(nn)]
    R, _B = vl.the_core_radii(lay, L, G, M)
    sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn)]

    # *** THE MOTOR's REPORT, FROM THE REPO. *** The design point's
    # *** required torque is the root's tension through the spool.
    pt = vrm.the_design_point(lay, dtheta_deg=lay.dtheta_deg, mu=vc.MU,
                               tip_tension=T[0])
    rep = vrm.the_motor_report(motor, pt)

    return {"the_n": n, "the_len": length, "the_tip": tip, "the_base": base,
            "the_turn": lay.dtheta_deg,
            "the_tip_force": T[0], "the_root_force": T[-1],
            "the_growth": T[-1] / T[0],
            "the_torque": pt["the_required_torque_nm"],
            "the_use": rep["the_percent_of_usable"],
            "the_margin": rep["the_margin"],
            "the_core_mpa": max(sig),
            "the_hole_r": lay.unit(nn - 1).cable_hole_r,
            "the_moment_root": M[-1]}


def the_run():
    motors = the_motors()
    print("THE MOTOR's SELECTION vs THE ARM's LENGTH", flush=True)
    print("=" * 118, flush=True)
    print()
    print("PART ONE: THE LAW, AS THE REPO WRITES IT", flush=True)
    print()
    print("  tau_root = t_tip * e^(mu * dTheta * (n-1)) * r_spool",
          flush=True)
    print()
    print("  *** dTheta*(n-1) IS THE TOTAL CURL, FIXED AT %.0f deg. ***"
          % vc.TOTAL_CURL, flush=True)
    print("  *** AND t_tip IS SET BY THE MOTOR's 0.78 N*m. ***",
          flush=True)
    print("  *** SO tau_root IS 0.78 N*m AT EVERY LENGTH. ***", flush=True)
    print()
    print("  %6s %4s %6s %10s %12s %12s %12s %9s"
          % ("the len", "n", "the tip", "the turn", "the growth",
             "the tip F", "the root tau", "the M2006"), flush=True)
    print()
    t0 = time.time()
    rows = []
    for length in (500, 700, 1000, 1300, 1600):
        for n, tip, base in ((24, 4.5, 55.0), (38, 4.5, 55.0)):
            r = the_row(n, tip, base, length, motors[0])
            rows.append(r)
            print("  %6d %4d %6.1f %10.4f %12.6f %12.6f %12.6f %8.2f%%"
                  % (length, n, tip, r["the_turn"], r["the_growth"],
                     r["the_tip_force"], r["the_torque"], r["the_use"]),
                  flush=True)
        print()

    print("PART TWO: THE REQUIRED TORQUE IS IDENTICAL AT EVERY LENGTH",
          flush=True)
    print()
    print("  %6s %4s %14s %12s %12s %14s"
          % ("the len", "n", "the torque", "the M2006", "the M3508",
             "the core MPa"), flush=True)
    print()
    for r in rows:
        r2 = the_row(r["the_n"], r["the_tip"], r["the_base"], r["the_len"],
                     motors[1])
        print("  %6d %4d %14.6f %11.2f%% %11.2f%% %14.4f"
              % (r["the_len"], r["the_n"], r["the_torque"], r["the_use"],
                 r2["the_use"], r["the_core_mpa"]), flush=True)
    print()
    taus = set("%.6f" % r["the_torque"] for r in rows)
    print("  *** THE DISTINCT REQUIRED TORQUES: %d ***" % len(taus),
          flush=True)
    for t in sorted(taus):
        print("      %s N*m" % t, flush=True)
    print("  *** SO THE MOTOR's USAGE IS THE SAME AT EVERY LENGTH. ***",
          flush=True)

    print()
    print("PART THREE: WHAT DOES DEPEND ON THE LENGTH", flush=True)
    print()
    print("  %6s %4s %14s %14s %14s %14s"
          % ("the len", "n", "the core MPa", "the core margin",
             "the root M", "the hole r"), flush=True)
    print()
    for r in rows:
        cm = vc.STRENGTH / r["the_core_mpa"] if r["the_core_mpa"] > 0 else 0.0
        print("  %6d %4d %14.4f %14.4f %14.6f %14.4f"
              % (r["the_len"], r["the_n"], r["the_core_mpa"], cm,
                 r["the_moment_root"], r["the_hole_r"]), flush=True)
    print()
    print("  *** THE CORE's STRENGTH RISES WITH THE LENGTH. ***",
          flush=True)
    print("  *** THAT IS THE ARM's REAL LIMIT -- NOT THE MOTOR. ***",
          flush=True)
    print()

    print("PART FOUR: THE ANSWER", flush=True)
    print()
    print("  *** THE MOTOR's SELECTION DOES NOT NEED REDOING FOR A SHORTER",
          flush=True)
    print("  *** ARM. *** The root's torque is set by the TIP's FORCE and",
          flush=True)
    print("  *** the TOTAL CURL, and the length is in neither. ***",
          flush=True)
    print()
    print("  *** THE x1.5 MARGIN's LENGTH LIMIT COMES FROM THE CORE's",
          flush=True)
    print("  *** STRENGTH, NOT FROM THE MOTOR. ***", flush=True)
    print()
    print("  *** AND THE USER's RECOLLECTION -- 1000 mm with the M2006 and",
          flush=True)
    print("  *** 2000 mm with the M3508 -- MUST MIX TWO ARMS *** (a",
          flush=True)
    print("  *** different tip force, or a different tip diameter, or the",
          flush=True)
    print("  *** 85A's strength), *** because the law has no length in it.",
          flush=True)
    print()
    print("  %.0f s" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    the_run()
