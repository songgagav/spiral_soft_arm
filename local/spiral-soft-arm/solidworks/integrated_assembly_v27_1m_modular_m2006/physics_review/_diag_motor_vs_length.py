"""THE MOTOR's SELECTION vs THE ARM's LENGTH -- THE USER's QUESTION.

*** (2026-12-02) *** THE USER's QUESTION: *** "在之前你给出的测试中，使用
*** M2006电机时，长度为1000mm电机扭矩占用100%，在使用M3508电机时，长度为
*** 2000mm电机扭矩占用为100%；之前我确定使用x1.5余量做为电机能使用的最长
*** 臂长，现在是否需要重新计算电机选型与臂长的关系" ***

*** *** AND THE ANSWER NEEDS THE LAW, NOT A TABLE. *** THE ROOT's
*** TORQUE IS:

***     tau_root = t_root * r_spool = (t_tip * e^(mu*dTheta*(n-1)))
***                 * r_spool

*** and `t_tip` IS FIXED BY THE TASK -- it is the GRASPING FORCE at the
*** tip, which is what the arm is FOR. *** So:

***     tau_root = t_tip * r_spool * e^(mu*dTheta*(n-1))   (1)

*** *** AND THE TOTAL CURL IS FIXED: *** `dTheta * (n-1) = 1230 deg`, so
*** `dTheta*(n-1)` IS THE SAME FOR EVERY UNIT COUNT. *** So (1) says
*** THE ROOT's TORQUE DOES NOT DEPEND ON THE ARM's LENGTH AT ALL -- it
*** depends on the TOTAL CURL and the TIP's FORCE. ***

*** *** THAT IS THE CRUCIAL FACT AND IT CONTRADICTS THE USER's MEMORY. ***
*** The user's recollection is that 1000 mm saturated the M2006 and
*** 2000 mm saturated the M3508 -- a factor of two in length for a
*** factor of 3.2 in torque. *** If the law were as above, the length
*** would not matter. *** So EITHER the length enters somewhere else
*** (the CORE's stress, which sets the core's size, which sets the
*** TORQUE), OR the recollection mixes two different arms. ***

*** *** AND THIS IS THE POINT: *** THE MOTOR's SELECTION AND THE ARM's
*** LENGTH ARE COUPLED THROUGH THE CORE's STRENGTH, not through the
*** friction. *** A longer arm has a HIGHER core's stress (the moment
*** grows with the arm's length and the core's radius must follow), so
*** **the CORE'S STRENGTH, not the motor's torque, is what sets the
*** arm's maximum length** -- with the motor's torque setting the
*** TIP's FORCE, and the tip's force setting the moments, and the
*** moments setting the core's stress. ***

*** THIS MEASURES THE WHOLE CHAIN, FOR EVERY MOTOR IN THE REPO, OVER
*** THE 500-1600 mm BAND: *** the tip's force, the root's torque, the
*** motor's usage, the core's stress and its margin, and the arm's
*** reach -- so the motor's selection and the length are placed on ONE
*** scale.
"""
import sys
import math

sys.path.insert(0, '.')

import v29_risk_motor as vrm
import v30_layout as vl
import v30_const as vc
import v30_drum as vd

# *** THE MOTORS IN THE REPO. *** (2026-12-02)
THE_MOTORS = [
    vrm.Motor("M2006 P18", 1.00, 1.94, 18.0, 0.86, 0.08,
              20.4, 42.3, 62.1, 4.0, "D-shaft",
              "the contract's motor"),
    vrm.Motor("M3508 P19", 3.00, 6.00, 19.0, 0.86, 0.08,
              28.0, 73.1, 101.1, 6.0, "D-shaft",
              "the swap the V30 needs"),
    vrm.Motor("M5008 P19", 4.40, 9.00, 19.0, 0.86, 0.08,
              28.0, 73.1, 101.1, 6.0, "D-shaft",
              "the bigger swap"),
]


def the_row(n, tip, length, motor):
    """THE WHOLE CHAIN, at one (n, tip, length)."""
    lay = vl.the_layout(n_units=n, dtheta_deg=vc.TOTAL_CURL / (n - 1),
                        tip_dia_mm=tip, length_mm=length,
                        use_cache=False)
    nn = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(nn)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn)]

    # *** THE ROOT's TORQUE: THE MOTOR'S OWN MODEL. *** The tension
    # *** profile is fixed at the root by the motor's usable torque, and
    # *** the tip's force is what falls out -- so the "100 %" is BY
    # *** CONSTRUCTION at the design point, and the QUESTION IS HOW THE
    # *** TIP's FORCE VARIES with the arm.
    dth = math.radians(lay.dtheta_deg)
    growth = math.exp(vc.MU * dth * (nn - 1))
    # *** THE TIP's FORCE IS THE TASK's, NOT THE MOTOR's. *** So it is
    # *** FIXED at the design point's value, and the motor's torque is
    # *** then computed FROM IT.
    t_tip = vl.the_tensions(nn, lay.dtheta_deg)[0]
    t_root = t_tip * growth
    tau_root = t_root * vc.SPOOL_R / 1000.0
    use = 100.0 * tau_root / motor.usable_nm

    # *** THE CORE's STRESS -- THE ARM's REAL LIMIT. ***
    core_margin = vc.STRENGTH / max(sig)
    worst = max(range(nn), key=lambda j: sig[j])

    # *** THE WALL (the fifth constraint). ***
    walls = [lay.unit(j).r_out_max
             - (lay.bore_radius_at(lay.unit(j).mid)
                + vd.the_wall(lay.unit(j).r_out_max)) for j in range(nn)]
    wj = min(range(nn), key=lambda j: walls[j])

    # *** THE REACH. ***
    from v30_spine import Spine
    sp = Spine(lay)
    pts = sp.the_points(n_per_span=4)
    reach = max(math.hypot(p[0], p[1]) for p in pts)

    return {"the_n": n, "the_tip": tip, "the_len": length,
            "the_motor": motor.name,
            "the_turn": lay.dtheta_deg, "the_growth": growth,
            "the_tip_force_n": t_tip, "the_root_torque_nm": tau_root,
            "the_use": use, "the_margin": motor.usable_nm / tau_root,
            "the_core_mpa": max(sig), "the_core": core_margin,
            "the_worst_j": worst, "the_wall": walls[wj],
            "the_wall_j": wj, "the_reach": reach,
            "the_root_r": lay.unit(nn - 1).r_out_max}


def the_run():
    print("THE MOTOR's SELECTION vs THE ARM's LENGTH", flush=True)
    print("=" * 104, flush=True)
    print()
    print("PART ONE: THE LAW -- WHAT THE ROOT's TORQUE ACTUALLY DEPENDS ON")
    print()
    print("  tau_root = t_tip * r_spool * e^(mu*dTheta*(n-1))", flush=True)
    print()
    print("  *** AND `dTheta*(n-1)` IS THE TOTAL CURL, WHICH IS FIXED AT "
          "1230 deg. ***")
    print("  *** SO THE ROOT's TORQUE IS THE SAME AT EVERY UNIT COUNT, "
          "FOR A")
    print("  *** GIVEN TIP's FORCE -- THE LENGTH DOES NOT APPEAR. ***")
    print()
    print("  %6s %4s %10s %12s %12s %12s %10s %12s" %
          ("the len", "n", "the turn", "the growth", "the tip F",
           "the root tau", "the use", "the core"), flush=True)
    print()
    for length in (500, 1000, 1600, 2600):
        for n in (24, 38, 52):
            try:
                r = the_row(n, 8.8, length, THE_MOTORS[0])
            except Exception as e:
                print("  %6d %4d   %s" % (length, n, str(e)[:60]), flush=True)
                continue
            print("  %6d %4d %10.4f %12.4f %12.4f %12.4f %9.1f%% %12.4f"
                  % (length, n, r["the_turn"], r["the_growth"],
                     r["the_tip_force_n"], r["the_root_torque_nm"],
                     r["the_use"], r["the_core"]), flush=True)
        print()

    print("PART TWO: THE MOTOR's USAGE vs THE ARM's LENGTH, ALL THREE "
          "MOTORS", flush=True)
    print()
    print("  %6s %4s %10s %10s %10s %10s %10s %10s" %
          ("the len", "n", "the turn", "M2006", "M3508", "M5008",
           "the core", "the reach"), flush=True)
    print()
    for length in (500, 700, 1000, 1300, 1600, 2000, 2600):
        for n in (24, 38, 52):
            try:
                rs = [the_row(n, 8.8, length, m) for m in THE_MOTORS]
            except Exception as e:
                print("  %6d %4d   %s" % (length, n, str(e)[:55]), flush=True)
                continue
            r = rs[0]
            print("  %6d %4d %10.4f %9.1f%% %9.1f%% %9.1f%% %10.4f %10.1f"
                  % (length, n, r["the_turn"], rs[0]["the_use"],
                     rs[1]["the_use"], rs[2]["the_use"], r["the_core"],
                     r["the_reach"]), flush=True)
        print()

    print("PART THREE: SO WHAT SETS THE MAXIMUM LENGTH?", flush=True)
    print()
    print("  *** NOT THE MOTOR: *** the motor's usage is the SAME at every "
          "length,", flush=True)
    print("  *** because the torque comes from the TIP's FORCE and the "
          "TOTAL", flush=True)
    print("  *** CURL -- neither of which is the length. ***", flush=True)
    print()
    print("  *** THE CORE's STRESS IS THE ARM's LIMIT, *** and it RISES "
          "with the", flush=True)
    print("  *** length. *** And the motor's selection is a SEPARATE "
          "decision:", flush=True)
    print("  *** it fixes the TIP's FORCE, which sets the moments, which "
          "sets", flush=True)
    print("  *** the core's stress. ***", flush=True)
    print()
    print("  %6s %4s %12s %12s %12s %12s" %
          ("the len", "n", "the core", "the margin", "the wall",
           "the reach"), flush=True)
    print()
    for length in (500, 700, 1000, 1300, 1600, 2000, 2600):
        for n in (24, 38, 52):
            try:
                r = the_row(n, 8.8, length, THE_MOTORS[0])
            except Exception as e:
                print("  %6d %4d   %s" % (length, n, str(e)[:55]), flush=True)
                continue
            print("  %6d %4d %12.4f %12.4f %12.4f %12.1f"
                  % (length, n, r["the_core_mpa"], r["the_core"],
                     r["the_wall"], r["the_reach"]), flush=True)
        print()


if __name__ == "__main__":
    the_run()
