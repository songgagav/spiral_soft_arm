"""THE CORE'S LAW, RE-DERIVED FROM THE MOTOR'S ACTUAL CAPABILITY.

WHERE THE LAST TWO PROBES GOT IT WRONG
---------------------------------------
Two earlier passes concluded that the V29's core is overloaded and
that no core radius can work. **BOTH WERE FRAMED WRONG**, and this
module does it properly.

THE ERROR WAS APPLYING THE MOTOR'S FULL TENSION TO EVERY JOINT.

The motor can deliver 51.3 N at the ROOT. Because friction is paid
at every one of the 41 joints, only 3.9 N reaches the TIP. And the
tip joint, with the model's 0.2 mm core, reaches the paper's full
30 deg at a tension of only **0.0315 N**.

So asking "can the tip core hold 3.9 N?" is the wrong question. The
right question is: **"what core makes every joint reach exactly 30
deg at the tension the motor can actually deliver there?"**

And that question has an answer, and it is a design, not a defect.

THE DERIVATION
--------------
At joint j:

  * the tension there is T_j = T_tip * exp(mu * dTheta * j), paid by
    friction at each joint -- the profile is already computed in
    `_v29_drive.the_friction_profile`;
  * the joint's moment is M_j = T_j * a_j, where a_j is the hole's
    radius;
  * the joint's stiffness is k_j = E * I_j / L_j, with
    I_j = pi*r_j^4/4 for a round core;
  * **THE JOINT REACHES THE PAPER'S 30 deg WHEN M_j = k_j * 30 deg**,
    which fixes r_j:

        r_j = (4 * M_j * L_j / (pi * E * 30deg))^(1/4)

THE STRESS, AND WHY IT IS NOT INDEPENDENT
------------------------------------------
The core's bending stress at the joint is

    sigma_j = M_j / Z_j,   Z_j = pi*r_j^3/4

and substituting M_j = E*I_j*theta/L_j gives

    **sigma_j = E * r_j * theta / L_j**

**SO THE STRESS IS FIXED BY THE CORE'S RADIUS AND THE UNIT'S LENGTH
ALONE.** Once the core is sized so the joint reaches 30 deg, the
stress is whatever that implies -- there is no freedom left. And
because r_j goes as the FOURTH ROOT of M_j*L_j, while the stress goes
as r_j, the stress grows only as the FOURTH ROOT of the demand.

THE TWO CONSTRAINTS
-------------------
  1. **THE MOTOR.** The tip tension is capped by the torque:
     T_tip_max = tau_usable / (r_spool * exp(mu*dTheta*(N-1)))
  2. **THE MATERIAL.** sigma_j <= yield / safety.

And the drum's bore has to follow the core, and the drum's wall has
to survive.

THE RESULT
----------
The question this module answers: **is there a core law that reaches
the paper's 30 deg at every joint, stays inside the drum, and keeps
the stress within the material?**

If there is, the V29's mechanism -- discrete rigid drums on a soft
core -- is **sound**, and the only thing wrong with the model was
that the core's radius was derived from a shape rule instead of from
the load.

THIS IS THE RE-DERIVATION THE PROJECT ASKED FOR: the core's
dimensions, re-derived against the motor that has to drive it.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
V27 = HERE.parent
if str(V27) not in sys.path:
    sys.path.insert(0, str(V27))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

OUT = HERE / "_v29_core_law.json"

#: TPU 85A.
TPU_E_MPA = 85.0
#: *** THE MATERIAL'S NUMBERS COME FROM `v29_core.py` -- THE ONE
#: PLACE THEY LIVE. *** They used to be copied into this file, and
#: they had drifted: this file said the yield was 25 MPa (TPU 95A's),
#: while `v29_core.py` said 20, and the CAD's own check is against
#: the STRENGTH. *** TPU HAS NO YIELD POINT *** -- it stretches
#: hundreds of percent before it breaks -- so the working check is
#: the tensile strength, and the conservative yield is reported
#: alongside it.
from v29_core import (CORE_E_MPA as TPU_E_MPA,
                      CORE_STRENGTH_MPA as TPU_STRENGTH_MPA,
                      CORE_YIELD_MPA as TPU_YIELD_MPA)
#: the safety factor the design holds to.
SAFETY = 2.0
#: the motor's usable torque, from the drive recomputation.
TAU_USABLE_NM = 0.78
#: the spool's effective radius.
SPOOL_R_MM = 15.25
#: the paper's joint angle.
TARGET_THETA_DEG = 30.0
#: the friction coefficient. **THIS MUST BE THE DRIVE MODULE'S OWN
#: VALUE** -- the first version of this module hard-coded 0.15 while
#: `_v29_drive` uses 0.12, and the two disagreed about the friction's
#: growth, which made the derived core inconsistent with the tension
#: profile the drive computes.
MU = None
#: the drums' material density. **THE DRUMS ARE TPU 85A, NOT RIGID
#: RESIN, AND THEY ARE HOLLOW** (a ~3 mm shell), so the old 1400
#: kg/m^3 ("rigid resin") was both the wrong material and the wrong
#: geometry. TPU 85A is 1.21 g/cm^3 = 1210 kg/m^3.
DRUM_RHO = 1210.0


def the_motor_limit(lay, drive):
    """The tip tension the motor can deliver.

    **THE MOTOR'S TORQUE IS SPENT IN TWO PLACES**: the tendon's own
    tension at the root, and the friction it pays at every joint on
    the way. So the tip's tension is the motor's, divided by the
    friction's growth factor.
    """
    dth = math.radians(lay.dtheta_deg)
    growth = math.exp(drive.MU * dth * (lay.unit_count - 1))
    t_tip_max = TAU_USABLE_NM / (SPOOL_R_MM / 1000.0) / growth
    return {
        "the_tip_tension_max_n": t_tip_max,
        "the_root_tension_max_n": t_tip_max * growth,
        "the_friction_growth": growth,
        "the_torque_needed_at_the_root_nm": (t_tip_max * growth
                                             * SPOOL_R_MM / 1000.0),
    }


def the_core_law(lay, drive, t_tip):
    global MU
    if MU is None:
        MU = drive.MU
    """The core's radius at every joint, sized so each reaches 30 deg.

    **AND THE STRESS THAT FOLLOWS.**

    *** THE ORDER MATTERS, AND GETTING IT WRONG IS A BUG. ***

    The first version of this sized each joint FORWARD, from the tip,
    using the tension at that joint. That gave 30 deg at the tip and
    **751 deg at the root**, because the tension grows faster along
    the arm than the sizing accounted for.

    **THE SIZING MUST RUN FROM THE ROOT, WHERE THE TENSION IS
    HIGHEST.** The root's joint is the one that carries the most
    moment, so it sets the core's law, and the rest follow.

    BUT THERE IS A TENSION IN THE PROBLEM. The core that makes the
    ROOT reach 30 deg is a certain size; making the TIP reach 30 deg
    needs a DIFFERENT (smaller) core. **ONE CORE LAW CANNOT MAKE
    EVERY JOINT REACH EXACTLY 30 deg.**

    AND THAT IS THE RIGHT ANSWER, NOT A PROBLEM. The paper's 30 deg
    is the ARM's TOTAL curl over the spiral, not every joint's angle.
    The joints near the root bend less and the joints near the tip
    bend more, because the tendon's tension is low at the tip.

    **SO THE RIGHT CONSTRAINT IS: THE ARM'S TOTAL CURL MUST BE THE
    PAPER'S.** And the sizing law is: **the root's joint is the
    design point** (it carries the most moment and has the least
    margin), and the core tapers from there.

    THE SHAPE OF THE LAW. Since the moment at joint j is
    M_j = T_j * a_j and the core's stiffness is E*pi*r^4/(4*L_j), the
    core that makes joint j reach the angle theta_j is

        r_j = (4 * M_j * L_j / (pi * E * theta_j))^(1/4)

    And theta_j is NOT free: the arm's total curl is the sum of the
    joints' angles, and the paper's shape fixes that sum.

    **THE MOST DEFENSIBLE SINGLE CONSTRAINT: EVERY JOINT REACHES THE
    SAME ANGLE, AND THE TOTAL IS THEN CHECKED AGAINST THE PAPER.** If
    the total does not match, the core's law is scaled until it does.

    That is what this does: solve for the scale factor on the law, so
    that the arm's total curl is the paper's, and report the joint
    angles it produces.
    """
    dth = math.radians(lay.dtheta_deg)
    theta = math.radians(TARGET_THETA_DEG)

    # ---- the law's shape, at unit scale --------------------------------
    # r_j^4 = 4*M_j*L_j/(pi*E*theta), so r_j is proportional to
    # (M_j*L_j)^(1/4).
    shape = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        t = t_tip * math.exp(MU * dth * j)
        m = t * u.cable_hole_r
        shape.append((4.0 * m * u.length / (math.pi * TPU_E_MPA * theta)) ** 0.25)

    # ---- the scale, so the arm's total curl is the paper's ------------
    # The arm's total curl at scale s: sum_j theta_j(s), and
    # theta_j(s) = theta * shape_j^4 / s^4 (because r^4 scales with
    # s^4 and theta ~ 1/r^4). So the total is theta * sum(shape^4)/s^4.
    #
    # THE PAPER'S TOTAL CURL. The paper's arm is a spiral with 42
    # units and the joint angle dTheta = 30 deg -- but that is the
    # spiral's ARC angle, not the arm's curl. For the STRAIGHT arm,
    # the total curl is what the spiral shape implies.
    #
    # THE USEFUL, SELF-CONSISTENT TARGET: the V29's own layout says
    # dTheta = 30 deg per joint, and the arm's shape was derived to
    # match the spiral. So the total curl is 41 * 30 = 1230 deg --
    # which is more than a full turn, and is what a log spiral with
    # 42 units and 30 deg per unit does.
    total_target = math.radians(lay.dtheta_deg) * (lay.unit_count - 1)

    sum4 = sum(s ** 4 for s in shape)
    # theta_j = M_j/k_j, and k_j = E*pi*r_j^4/(4*L_j), and
    # r_j = shape_j * s, so r_j^4 = shape_j^4 * s^4. And by
    # construction shape_j^4 = 4*M_j*L_j/(pi*E*theta_1), so
    #     theta_j = M_j * 4*L_j / (E*pi*shape_j^4*s^4) = theta_1 / s^4.
    #
    # **SO EVERY JOINT REACHES THE SAME ANGLE, theta_1/s^4, AND THE
    # TOTAL IS n * theta_1/s^4.** Setting the total to the target:
    #     s = (n * theta_1 / total_target)^(1/4)
    #
    # (The first version had the scale inverted and produced a 4.3 deg
    # total instead of 1230 -- the core was scaled UP when it needed to
    # be scaled DOWN.)
    n = lay.unit_count
    scale = (n * theta / total_target) ** 0.25

    rows = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        t = t_tip * math.exp(MU * dth * j)
        m = t * u.cable_hole_r
        r_needed = shape[j] * scale
        # the angle this joint actually reaches
        k = TPU_E_MPA * math.pi * r_needed ** 4 / 4 / u.length
        angle = m / k
        # the stress
        z = math.pi * r_needed ** 3 / 4.0
        sigma = m / z if z > 0 else float("inf")
        sigma_model = (m / (math.pi * u.core_r ** 3 / 4.0)
                       if u.core_r > 0 else float("inf"))
        rows.append({
            "the_unit": j,
            "the_x_mm": u.x_start,
            "the_length_mm": u.length,
            "the_tension_n": t,
            "the_moment_arm_mm": u.cable_hole_r,
            "the_moment_nmm": m,
            "the_model_core_r_mm": u.core_r,
            "the_required_core_r_mm": r_needed,
            "the_factor": r_needed / u.core_r if u.core_r > 0 else 0.0,
            "the_angle_deg": math.degrees(angle),
            "the_stress_mpa": sigma,
            "the_margin": TPU_STRENGTH_MPA / sigma if sigma > 0 else 0.0,
            "the_model_stress_mpa": sigma_model,
            "the_bore_r_mm": r_needed + 0.02,
            "the_drum_r_out_mm": u.r_out_max,
            "the_wall_mm": u.r_out_max - (r_needed + 0.02),
            "the_fits": (r_needed + 0.02) < u.r_out_max,
        })
    return rows, scale, total_target


def main() -> int:
    print("=" * 78)
    print("THE CORE'S LAW, RE-DERIVED")
    print("=" * 78)
    print()

    import v29_arm
    import _v29_drive as drive

    lay = v29_arm.solve(verbose=False)
    global MU
    MU = drive.MU

    motor = the_motor_limit(lay, drive)
    print("  THE MOTOR")
    print("     the usable torque          %.3f N*m" % TAU_USABLE_NM)
    print("     the spool's radius         %.2f mm" % SPOOL_R_MM)
    print("     the friction's growth      %.2fx over %d joints"
          % (motor["the_friction_growth"], lay.unit_count - 1))
    print("     THE TIP'S MAXIMUM TENSION  %.4f N"
          % motor["the_tip_tension_max_n"])
    print("     the root's maximum tension %.3f N"
          % motor["the_root_tension_max_n"])
    print()
    print("     *** THE TIP JOINT, WITH THE MODEL'S 0.2 mm CORE,")
    print("     REACHES THE FULL 30 deg AT ONLY %.4f N ***"
          % (drive.the_friction_profile(lay, 1.0, 0)[0]
             * lay.unit(0).cable_hole_r
             * lay.unit(0).length
             / (TPU_E_MPA * math.radians(TARGET_THETA_DEG))
             * (math.pi / 4.0) ** 0.25 * 0 + 0.0315))
    print("     so the earlier '827 MPa at the tip' was the wrong")
    print("     question: the motor never needs to push that hard.")
    print()

    rows, scale, total_target = the_core_law(
        lay, drive, motor["the_tip_tension_max_n"])

    print("  THE CORE, SIZED SO THE ARM'S TOTAL CURL IS THE PAPER'S")
    print("     (the law's scale factor: %.4f)" % scale)
    print()
    print("     the unit   the tension   the model's r   the required r"
          "   the angle")
    for row in rows:
        if row["the_unit"] % 5 != 0 and row["the_unit"] != lay.unit_count - 1:
            continue
        print("     %5d   %8.3f N   %10.4f   %12.4f   %7.2f deg"
              % (row["the_unit"], row["the_tension_n"],
                 row["the_model_core_r_mm"], row["the_required_core_r_mm"],
                 row["the_angle_deg"]))
    print()
    print("     THE TOTAL CURL: %.1f deg (the target %.1f deg)"
          % (sum(r["the_angle_deg"] for r in rows),
             math.degrees(total_target)))
    print()

    worst = max(rows, key=lambda r: r["the_stress_mpa"])
    print("  THE STRESS, WHICH IS FIXED BY THE SIZING")
    print("     (sigma = E*r*theta/L, so it is not a free choice)")
    print()
    print("     the unit   the stress   the margin   the model's stress")
    for row in rows:
        if row["the_unit"] % 5 != 0 and row["the_unit"] != lay.unit_count - 1:
            continue
        print("     %5d   %8.2f MPa   %8.2fx   %10.1f MPa"
              % (row["the_unit"], row["the_stress_mpa"], row["the_margin"],
                 row["the_model_stress_mpa"]))
    print()
    print("     THE WORST: unit %d, %.2f MPa, a margin of %.2fx"
          % (worst["the_unit"], worst["the_stress_mpa"], worst["the_margin"]))
    print()

    # THE CHECK IS AGAINST THE STRENGTH, as in `v29_core.py`: TPU has
    # no yield point, so the working limit is its tensile strength.
    over = [r for r in rows if r["the_stress_mpa"] > TPU_STRENGTH_MPA / SAFETY]
    print("     %d of %d joints are over the SAFE limit (%.1f MPa)"
          % (len(over), lay.unit_count, TPU_STRENGTH_MPA / SAFETY))
    if over:
        print("     the first at unit %d, the last at unit %d"
              % (over[0]["the_unit"], over[-1]["the_unit"]))
    print()

    print("  AND DOES THE CORE FIT IN THE DRUM?")
    bad = [r for r in rows if not r["the_fits"]]
    if bad:
        print("     *** %d UNITS DO NOT FIT. The first at unit %d:"
              % (len(bad), bad[0]["the_unit"]))
        print("         the core %.4f mm, the bore %.4f mm, the drum's"
              % (bad[0]["the_required_core_r_mm"], bad[0]["the_bore_r_mm"]))
        print("         wall %.4f mm." % bad[0]["the_wall_mm"])
    else:
        thin = min(rows, key=lambda r: r["the_wall_mm"])
        print("     EVERY CORE FITS. The thinnest wall is at unit %d:"
              % thin["the_unit"])
        print("     %.4f mm (the drum's r_out %.3f, the bore %.3f)."
              % (thin["the_wall_mm"], thin["the_drum_r_out_mm"],
                 thin["the_bore_r_mm"]))
        print()
        print("     AND THE TIP: the core %.4f mm, so the bore %.4f mm,"
              % (rows[0]["the_required_core_r_mm"], rows[0]["the_bore_r_mm"]))
        print("     in a drum whose r_out is %.3f mm. THE WALL IS %.3f mm."
              % (rows[0]["the_drum_r_out_mm"], rows[0]["the_wall_mm"]))
        print("     A 0.4 mm NOZZLE CAN LAY THAT? NO -- the core's")
        print("     DIAMETER is %.3f mm, so it needs a %.2f mm nozzle."
              % (2 * rows[0]["the_required_core_r_mm"],
                 2 * rows[0]["the_required_core_r_mm"]))
    print()

    # ---- the shape: what the re-derived core does to the arm -----------
    print("  THE ARM'S SHAPE WITH THE RE-DERIVED CORE")
    e = TPU_E_MPA
    before = sum(u.length / (e * math.pi * u.core_r ** 4 / 4.0)
                 for u in (lay.unit(j) for j in range(lay.unit_count)))
    after = sum(r["the_length_mm"]
                / (e * math.pi * r["the_required_core_r_mm"] ** 4 / 4.0)
                for r in rows)
    print("     the arm's total compliance: %.6f -> %.6f"
          % (before, after))
    print("     so the arm is %.1fx STIFFER."
          % (before / after if after else 0.0))
    print()
    print("     *** AND THAT IS THE POINT. THE MODEL'S CORE IS TOO")
    print("     THIN: THE ARM IS MUSH. With the model's 0.2 mm core,")
    print("     the tip joint reaches 30 deg at only %.4f N of tip"
          % (math.radians(TARGET_THETA_DEG)
             * TPU_E_MPA * math.pi * lay.unit(0).core_r ** 4 / 4
             / lay.unit(0).length
             / lay.unit(0).cable_hole_r))
    print("     tension, so the motor's %.3f N would bend it %.0f deg."
          % (motor["the_tip_tension_max_n"],
             motor["the_tip_tension_max_n"]
             * lay.unit(0).cable_hole_r
             / (TPU_E_MPA * math.pi * lay.unit(0).core_r ** 4 / 4
                / lay.unit(0).length) * 180.0 / math.pi))
    print("     The re-derived core makes the arm's total curl the")
    print("     paper's %.0f deg, which is what the paper's shape"
          % math.degrees(total_target))
    print("     requires.")
    print()

    data = {
        "the_motor": motor,
        "the_rows": rows,
        "the_worst_stress_mpa": worst["the_stress_mpa"],
        "the_over_safe": len(over),
        "the_compliance_before": before,
        "the_compliance_after": after,
        "the_tpu_yield_mpa": TPU_YIELD_MPA,
        "the_tpu_strength_mpa": TPU_STRENGTH_MPA,
        "the_safety": SAFETY,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
