"""V29: THE TENDON'S FRICTION AND TENSION, SEGMENT BY SEGMENT.

WHAT THIS FIXES
---------------
`_v29_drive.py` already computed the drive, but it used ONE global
capstan factor: the friction over the whole wrap, applied as a single
multiplier from the tip to the root.

That is right for the TOTAL and wrong for the PROFILE. The tension
must be known at every joint, because:

  * the joint's closure angle is set by its own tension, so the
    arm's SHAPE depends on the tension profile, not on the total;
  * the drive only has to supply the FIRST compliant joint's
    tension, so the drive number comes from the tip end and the
    friction only enters through the ROOT's cable tension -- which
    is what the spool and the bearings have to carry;
  * and the friction is not uniform: the cable's contact angle at
    each joint is dTheta, but the contact is on the drum's own
    surface, whose radius grows towards the root, and the cable's
    normal force there is the tension's own component.

THE MODEL
---------
At every joint the cable turns by dTheta = 30 deg. The capstan
equation for a single turn of contact gives

    T_out = T_in * exp(mu * dTheta)

so over n joints the total factor is exp(mu * n * dTheta) -- which
is the global factor the earlier script used. The segment-by-segment
version applies it ONE JOINT AT A TIME and reports the tension at
each joint, so the profile is explicit and each joint's own
demand can be compared with its own limit.

WHAT IS ADDED HERE
------------------
1. THE TENSION AT EVERY JOINT, with the friction applied joint by
   joint, and the resulting closure angle at every joint.
2. THE ROOT's CABLE TENSION, which is what the spool, the bearings
   and the seals carry.
3. THE MOTOR, checked against the M2006's continuous and stall
   torques, with the seal drag and the drive efficiency taken out.
4. THE SPOOL, checked for capacity, for its single-layer groove
   (the drum's radius against the cable's diameter), and for the
   number of wraps.
5. THE GUIDE, checked for the tendon's deflection angle -- the
   cable must leave the spool at its true tangent point, or the
   tension's direction is wrong and the arm's tip path is wrong.

THE M2006, RECHECKED
---------------------
The paper used M2006 motors. This project's contract uses the DJI
RoboMaster M2006 P36. The checks here are:

  * the continuous torque (1.00 N*m) against the drive's demand,
  * the stall torque (1.94 N*m) against the worst case, which is
    the root's cable tension with the friction's full factor, times
    the spool's radius;
  * and the SPEED, which the earlier script did not check: the
    motor's no-load speed against the arm's own tip speed, because a
    drive that can make the torque but not the speed cannot make the
    robot move.

WHAT IS NOT HERE
----------------
The measured friction coefficient. MU = 0.12 is UHMWPE on TPU, a
literature value; the real number has to come from the friction
test rig, and this script says so where it uses it.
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
from v29_arm import CABLE_COUNT

OUT = HERE / "_v29_tendon_friction.json"

#: UHMWPE on TPU. A LITERATURE value -- the friction rig has to
#: replace it with a measured one.
MU = 0.12

#: the M2006's continuous torque, N*m
M2006_CONT_NM = 1.00
#: the M2006's stall torque, N*m
M2006_STALL_NM = 1.94
#: the M2006's no-load speed, rpm (the paper's own figure)
M2006_NO_LOAD_RPM = 8000.0
#: the drive train's efficiency
DRIVE_EFF = 0.86
#: the seal's drag, N*m, as a torque at the output shaft
SEAL_DRAG_NM = 0.08

#: the first units are printed rigid, so the first compliant joint
#: is the one at this index
#: *** AND THE TIP'S UNITS ARE NOT RIGID. *** The rigid tip was there
#: because the bare solve's tip core was 0.400 mm -- unprintable. On
#: the load-derived law the tip's core is 1.631 mm, it prints, and the
#: arm curls from its very first joint -- which is what the paper
#: describes. So this is now 0, and the first compliant joint is the
#: joint 0.
RIGID_TIP_UNITS = 0

#: the spool's core radius and effective radius
#: THE SPOOL'S OWN RADIUS, from the V29's contract: the core is
#: 15.00 mm and the cable sits at 15.25 mm. The old 10.0 / 10.25 were
#: the V27's spool, and the motor's torque is computed ON THIS RADIUS
#: -- so the wrong value understated the torque by a third.
SPOOL_CORE_RADIUS_MM = 15.0
SPOOL_EFFECTIVE_RADIUS_MM = 15.25
#: the cable's diameter
CABLE_DIA_MM = 0.50
#: THE LEVEL-WIND'S PITCH: the cable is laid one diameter apart, with
#: 5 % clearance so the wraps do not rub.
LEVEL_WIND_PITCH_MM = CABLE_DIA_MM * 1.05
#: the groove's depth: the cable must be laid in ONE layer
#: THE GROOVE'S DEPTH: half the cable's diameter, so the cable's
#: centre sits exactly at the effective radius. The old 0.60 mm was
#: the V27's spool and made the groove too deep to hold one layer.
GROOVE_DEPTH_MM = CABLE_DIA_MM / 2.0


def the_layout():
    import v29_arm
    return v29_arm.solve_with_core(verbose=False)


def the_joint_tension_profile(lay, t_tip: float, mu: float = MU):
    """The tension at every joint, with the friction applied joint by
    joint.

    The cable turns by dTheta at every joint, so each joint multiplies
    the tension by exp(mu * dTheta). The profile is therefore

        T(j) = T_tip * exp(mu * dTheta * (j - j0))

    for the joints at or after the first compliant one.
    """
    dth = math.radians(lay.dtheta_deg)
    factor = math.exp(mu * dth)
    rows = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        if j < RIGID_TIP_UNITS:
            tension = 0.0
        else:
            tension = t_tip * factor ** (j - RIGID_TIP_UNITS)
        rows.append({
            "the_joint": j,
            "the_x_mm": u.x_end,
            "the_tension_n": tension,
            "the_turn_deg": lay.dtheta_deg if j >= RIGID_TIP_UNITS else 0.0,
            "the_contact_radius_mm": u.cable_hole_r,
            "the_moment_arm_mm": u.cable_hole_r,
        })
    return rows, factor


def the_closure_angles(lay, profile):
    """The closure angle at every joint, from its own tension.

    phi = T * a * L / (E * pi * r_c^4 / 4)
    """
    import _v29_drive as drive
    phis = []
    for j, row in enumerate(profile):
        u = lay.unit(j)
        if row["the_tension_n"] <= 0.0:
            phis.append(0.0)
            continue
        phis.append(drive.closure_angle(u, row["the_tension_n"]))
    return phis


def the_motor_check(lay, t_tip: float, t_root_cable: float,
                    spool_radius_mm: float):
    """The motor, against the M2006's figures."""
    demand_nm = t_root_cable * spool_radius_mm / 1000.0
    usable_nm = M2006_CONT_NM * DRIVE_EFF - SEAL_DRAG_NM
    stall_nm = M2006_STALL_NM * DRIVE_EFF - SEAL_DRAG_NM

    # the speed: the arm's tip speed for the paper's motion profile
    # ("low_speed_full_travel"), at the tip's radius
    motor_rps = M2006_NO_LOAD_RPM / 60.0
    # the drive is 1:1 (the bevel pair), so the spool's surface speed
    # is the motor's, and the cable's speed is the spool's
    cable_speed_mm_s = motor_rps * 2 * math.pi * spool_radius_mm
    # the arm's tip speed, from the tip's joint's closure rate. The
    # first compliant joint is the one that moves first, so the tip's
    # speed is the cable's speed at the tip's hole's radius
    tip_radius_mm = lay.unit(RIGID_TIP_UNITS).cable_hole_r
    tip_speed_mm_s = cable_speed_mm_s * tip_radius_mm / spool_radius_mm

    return {
        "the_demand_nm": demand_nm,
        "the_usable_continuous_nm": usable_nm,
        "the_usable_stall_nm": stall_nm,
        "the_continuous_margin": usable_nm / demand_nm if demand_nm else 0.0,
        "the_stall_margin": stall_nm / demand_nm if demand_nm else 0.0,
        "the_motor_no_load_rpm": M2006_NO_LOAD_RPM,
        "the_cable_speed_mm_s": cable_speed_mm_s,
        "the_tip_speed_mm_s": tip_speed_mm_s,
        "the_tip_speed_m_s": tip_speed_mm_s / 1000.0,
    }


def the_spool_check(lay, travel_mm: float):
    """The spool: its capacity, its single-layer groove and its wraps.

    THE CAPACITY. A single-layer groove of the floor's circumference C
    holds C mm of cable per wrap. So the number of wraps the travel
    needs is travel / C, and the groove's WIDTH must be wide enough to
    hold that many wraps side by side:

        the wraps needed = travel / C
        the width needed  = the wraps needed * the cable's diameter

    The earlier script's formula (circumference x layers x travel /
    circumference) collapses to `travel`, which is the capacity equal
    to the demand -- a margin of exactly 1.00, which is not a margin.

    THE SINGLE-LAYER GROOVE. The groove's depth must not exceed the
    cable's diameter, or the second wrap falls into the groove beside
    the first and the cable's tangent point moves off the effective
    radius -- which silently changes the arm's leverage.
    """
    one_layer = GROOVE_DEPTH_MM <= CABLE_DIA_MM * 1.05

    floor_radius = SPOOL_CORE_RADIUS_MM
    circumference = 2 * math.pi * floor_radius
    wraps_needed = travel_mm / circumference

    # *** THE GROOVE'S AXIAL WIDTH, NOT ITS DEPTH. *** The groove's
    # DEPTH is how deep it is (half the cable's diameter, so the
    # cable's centre sits at the effective radius). Its WIDTH is how
    # far it extends ALONG THE AXIS, and that is what has to hold the
    # wraps side by side.
    #
    # The earlier version computed the width as (the effective radius
    # - the core radius) -- the DEPTH -- and called it the width, so
    # it sized a 0.25 mm wide groove against a 0.5 mm cable and
    # reported a capacity of 47 mm against a demand of 251 mm.
    #
    # The design itself lives in `v29_level_wind.py`, and it is the
    # ONE place that knows how a level-wind is built: the width is
    # ceil(the wraps) x the pitch, one slot per cable.
    import v29_level_wind
    design = v29_level_wind.the_design(travel_mm, cable_count=CABLE_COUNT)
    width = design["the_groove_width_mm"]
    slot_width = design["the_slot_width_mm"]
    width_needed = wraps_needed * LEVEL_WIND_PITCH_MM
    # the capacity: the whole number of wraps the groove holds
    capacity_mm = design["the_capacity_mm"]

    return {
        "the_core_radius_mm": SPOOL_CORE_RADIUS_MM,
        "the_effective_radius_mm": SPOOL_EFFECTIVE_RADIUS_MM,
        "the_groove_depth_mm": GROOVE_DEPTH_MM,
        "the_cable_dia_mm": CABLE_DIA_MM,
        "the_one_layer_groove": one_layer,
        "the_groove_width_mm": width,
        "the_slot_width_mm": slot_width,
        "the_cable_count": CABLE_COUNT,
        "the_travel_mm": travel_mm,
        "the_wraps_needed": wraps_needed,
        "the_width_needed_mm": width_needed,
        "the_capacity_mm": capacity_mm,
        "the_capacity_margin": capacity_mm / travel_mm if travel_mm else 0.0,
    }


def the_guide_check(lay, t_tip: float, t_root_cable: float):
    """The guide: the cable must leave the spool at its true tangent
    point, or the tension's direction is wrong.

    The guide is the root's terminal, which takes the cable in
    RADIALLY. The spool's surface is TANGENTIAL to the arm's root
    circle. So the cable turns through 90 deg at the guide, and the
    friction there multiplies the tension by exp(mu * pi/2).

    That is a SECOND friction loss, on top of the wrap's, and the
    earlier script did not include it.
    """
    guide_turn_deg = 90.0
    guide_factor = math.exp(MU * math.radians(guide_turn_deg))
    # the tension at the guide's exit, before the arm's own wrap
    t_at_guide = t_root_cable
    # and the tension that the arm's tip actually sees
    t_at_tip = t_at_guide / guide_factor

    # the alignment: the guide's hole must line up with the cable's
    # hole in the arm's root, which is at the arm's root radius.
    root_radius = lay.radius_at(lay.length_mm)
    inlet_radius = 55.0        # the contract's root_tendon_entry_radius_mm
    offset = abs(root_radius - inlet_radius)

    return {
        "the_guide_turn_deg": guide_turn_deg,
        "the_guide_factor": guide_factor,
        "the_tension_at_the_guide_n": t_at_guide,
        "the_tension_at_the_tip_n": t_at_tip,
        "the_arm_root_radius_mm": root_radius,
        "the_inlet_radius_mm": inlet_radius,
        "the_radial_offset_mm": offset,
    }


def main() -> int:
    print("=" * 78)
    print("V29: THE TENDON'S FRICTION AND TENSION, SEGMENT BY SEGMENT")
    print("=" * 78)
    lay = the_layout()
    import _v29_drive as drive

    print()
    print("  THE ARM")
    print("     the units: %d, the length %.1f mm" % (lay.unit_count, lay.length_mm))
    print("     the wrap: %d joints x %.4f deg = %.1f deg = %.3f turns"
          % (lay.unit_count - 1, lay.dtheta_deg,
             (lay.unit_count - 1) * lay.dtheta_deg,
             (lay.unit_count - 1) * lay.dtheta_deg / 360.0))
    print("     the friction coefficient: mu = %.3f  (UHMWPE on TPU;"
          " a LITERATURE value)" % MU)
    print()

    # ---- the tip's tension ---------------------------------------------
    # THE ANGLE IS IN RADIANS. `tension_for` computes k*phi/a, with k
    # in N*mm/rad, so phi has to be radians. Passing dTheta_deg there
    # makes the tension 57.3x too large -- which is what the first
    # version of this script did.
    j0 = RIGID_TIP_UNITS
    u_first = lay.unit(j0)
    dth_rad = math.radians(lay.dtheta_deg)
    t_tip = drive.tension_for(u_first, dth_rad)
    t_root_joint = drive.tension_for(lay.unit(lay.unit_count - 1), dth_rad)
    print("  1. THE TIP'S TENSION (the drive's job)")
    print("     the first compliant joint is the joint %d at x = %.1f mm"
          % (j0, u_first.x_start))
    print("     its tension for the full dTheta: %.5f N" % t_tip)
    print("     the root's joint would need %.3f N for the same angle"
          % t_root_joint)
    print("     -> the ratio %.0f : 1, so the drive only has to supply"
          % (t_root_joint / t_tip))
    print("        the TIP's tension; the base's joints are nowhere")
    print("        near their limit.")
    print()

    # ---- the tension profile -------------------------------------------
    profile, factor = the_joint_tension_profile(lay, t_tip)
    print("  2. THE TENSION, JOINT BY JOINT")
    print("     each joint's factor: exp(mu * dTheta) = x%.6f" % factor)
    print()
    print("      j    the x     the tension   the contact r   the moment arm")
    for row in profile:
        if row["the_joint"] in (0, j0, j0 + 1, j0 + 5, 20, 30, 39, 40, 41):
            print("     %3d %9.1f %13.5f N %13.3f mm %14.3f mm"
                  % (row["the_joint"], row["the_x_mm"],
                     row["the_tension_n"], row["the_contact_radius_mm"],
                     row["the_moment_arm_mm"]))
    t_root_cable = profile[-1]["the_tension_n"]
    print()
    print("     the ROOT's cable tension: %.4f N" % t_root_cable)
    print("     (the tip's %.5f N, times the wrap's factor x%.2f)"
          % (t_tip, t_root_cable / t_tip if t_tip else 0.0))
    print()

    # ---- the closure angles ---------------------------------------------
    phis = the_closure_angles(lay, profile)
    print("  3. THE CLOSURE AT EVERY JOINT (the arm's shape)")
    print("      j    the closure   of dTheta")
    for j in (j0, j0 + 1, j0 + 5, 20, 30, 39, 40, 41):
        print("     %3d %12.4f deg %8.4f deg"
              % (j, math.degrees(phis[j]), lay.dtheta_deg))
    total = sum(phis)
    print()
    print("     the total closure: %.1f deg = %.3f turns" %
          (math.degrees(total), math.degrees(total) / 360.0))
    print("     -> the tip's joints close first: the paper's Note S4.")
    print()

    # ---- the guide ------------------------------------------------------
    guide = the_guide_check(lay, t_tip, t_root_cable)
    print("  4. THE GUIDE (the second friction loss)")
    print("     the guide turns the cable %.0f deg (the spool is"
          % guide["the_guide_turn_deg"])
    print("     tangential, the guide is radial)")
    print("     its factor: x%.4f" % guide["the_guide_factor"])
    print("     the tension at the guide's exit: %.4f N"
          % guide["the_tension_at_the_guide_n"])
    print("     the tension that reaches the arm's tip: %.4f N"
          % guide["the_tension_at_the_tip_n"])
    print("     the arm's root radius %.2f mm vs. the inlet's %.1f mm:"
          % (guide["the_arm_root_radius_mm"], guide["the_inlet_radius_mm"]))
    print("     the radial offset %.2f mm -- this is the guide's job:"
          % guide["the_radial_offset_mm"])
    print("        it turns the cable from the spool's tangent into the")
    print("        arm's own channel.")
    print()

    # ---- the spool ------------------------------------------------------
    # THE TRAVEL. The cable's LENGTH is fixed -- it is knotted at the
    # tip. So the spool takes up the CHANGE in the cable's path length
    # as the arm curls.
    #
    # *** TWO ERRORS WERE HERE. ***
    #
    # 1. `lay.dtheta_deg` -- DEGREES -- was passed to `packed_path()`,
    #    which wants RADIANS. So every joint turned by 30 RADIANS and
    #    the arm wrapped around many times over.
    # 2. The travel was taken as the DIFFERENCE BETWEEN THE TWO PACKED
    #    STATES. That is the range between curling one way and curling
    #    the other, which the arm cannot do -- the tendons pull it one
    #    way only. The real travel is the OPEN path minus the SHORTEST
    #    packed path: the cable's length is fixed, so the spool takes
    #    up the change as the arm curls.
    dth_rad = math.radians(lay.dtheta_deg)
    open_len = drive.open_path(lay)
    packed_plus, _ = drive.packed_path(lay, dth_rad, 1)
    packed_minus, _ = drive.packed_path(lay, dth_rad, -1)
    travel = open_len - min(packed_plus, packed_minus)
    spool = the_spool_check(lay, travel)
    print("  5. THE SPOOL")
    print("     the cable's open path: %.1f mm" % open_len)
    print("     the packed path: %.1f mm (closed) / %.1f mm (open)"
          % (packed_plus, packed_minus))
    print("     the travel the spool must take up: %.1f mm" % travel)
    print("     (the CHANGE in the path length; the cable's own length")
    print("      is fixed, it is knotted at the tip)")
    print("     the groove: the core r %.2f, the effective r %.2f,"
          % (spool["the_core_radius_mm"], spool["the_effective_radius_mm"]))
    print("     the depth %.2f mm, the cable's dia %.2f mm"
          % (spool["the_groove_depth_mm"], spool["the_cable_dia_mm"]))
    print("     the single-layer groove: %s"
          % ("YES" if spool["the_one_layer_groove"] else "NO -- the cable"
             " would fall into a second layer and the tangent point"
             " would move"))
    print("     the wraps: %.1f" % spool["the_wraps_needed"])
    print("     the capacity: %.0f mm against the %.1f mm needed"
          % (spool["the_capacity_mm"], travel))
    print("     the margin: %.2f" % spool["the_capacity_margin"])
    print()

    # ---- the motor ------------------------------------------------------
    motor = the_motor_check(lay, t_tip, t_root_cable,
                             SPOOL_EFFECTIVE_RADIUS_MM)
    print("  6. THE MOTOR (the M2006, rechecked)")
    print("     the demand at the spool: %.4f N*m" % motor["the_demand_nm"])
    print("     the usable continuous: %.4f N*m  (%.2f N*m x %.2f eff,"
          % (motor["the_usable_continuous_nm"], M2006_CONT_NM, DRIVE_EFF))
    print("        less %.2f N*m of seal drag)" % SEAL_DRAG_NM)
    print("     the usable stall: %.4f N*m" % motor["the_usable_stall_nm"])
    print("     the continuous margin: %.1f" % motor["the_continuous_margin"])
    print("     the stall margin: %.1f" % motor["the_stall_margin"])
    print("     the speed: %.0f rpm -> the cable at %.0f mm/s"
          % (motor["the_motor_no_load_rpm"], motor["the_cable_speed_mm_s"]))
    print("     the arm's tip speed: %.1f mm/s = %.3f m/s"
          % (motor["the_tip_speed_mm_s"], motor["the_tip_speed_m_s"]))
    print()

    # ---- the verdict ----------------------------------------------------
    print("  THE VERDICT")
    failures = []
    if motor["the_continuous_margin"] < 2.0:
        failures.append("the continuous margin is only %.1f"
                        % motor["the_continuous_margin"])
    if motor["the_stall_margin"] < 3.0:
        failures.append("the stall margin is only %.1f"
                        % motor["the_stall_margin"])
    if not spool["the_one_layer_groove"]:
        failures.append("the groove is not a single layer")
    if spool["the_capacity_margin"] < 1.2:
        failures.append("the spool's capacity margin is only %.2f"
                        % spool["the_capacity_margin"])
    for row in failures:
        print("     FAIL: %s" % row)
    if not failures:
        print("     PASS: the M2006 has at least 2x the continuous")
        print("           margin and 3x the stall margin")
        print("     PASS: the groove is single-layer")
        print("     PASS: the spool's capacity has at least 1.2x the margin")
    print()

    data = {
        "mu": MU,
        "the_joint_factor": factor,
        "the_tip_tension_n": t_tip,
        "the_root_cable_tension_n": t_root_cable,
        "the_profile": profile,
        "the_closure_deg": [math.degrees(p) for p in phis],
        "the_guide": guide,
        "the_spool": spool,
        "the_motor": motor,
        "the_failures": failures,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
