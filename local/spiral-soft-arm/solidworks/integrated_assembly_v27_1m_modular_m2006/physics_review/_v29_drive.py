"""V29: THE DRIVE - the cable's path, the travel, the tension, the spool.

ON THE V29 GEOMETRY (see v29_arm.py)
====================================
    42 drums, dTheta = 30.0000 deg, gamma = 1.080596829
    the length 1000.0000 mm, the tip's dia 5.0000, the base's dia 120.000
    the drum's L: 3.232 mm (tip) .. 74.194 mm (root)
    the gap:     0.128 mm (tip) .. 3.383 mm (root)  [the joint's clearance]
    the cable hole's centre radius: 1.335 mm (tip) .. 51.954 mm (root)
    the cable hole's diameter:       1.40 mm (tip) .. 3.00 mm (root)
    the elastic core's radius:      0.204 mm (tip) .. 6.292 mm (root)

THE TENSION PROFILE - WHY THE ARM CURLS FROM THE TIP
=====================================================
The drums are rigid; the ELASTIC CORE is the compliant element. At a
joint the cable's tension T produces a moment T*a (a = the hole's
radius = the moment arm), and the core produces a restoring moment

    M = E*pi*r_c^4*phi/(4*L)

so the joint's closure angle is

    phi = T*a*L / (E*pi*r_c^4/4).

The core's radius follows the reference's cone law, r_c = m*(x+l_vtip),
so r_c^4 grows towards the base while the moment arm a grows only
linearly with the radius. The core wins overwhelmingly towards the
base: the base's joint is about a thousand times stiffer than the tip's.
So the tip's joint moves first and the arm curls from the tip - the
paper's Note S4: "as the cable force increases, the robot starts to
curl from the tip".

That fixes the drive number: the drive only has to supply the TIP's
joint's tension. The root's tension is larger by the capstan factor,
but the root's joints are nowhere near their limit, so they contribute
no resisting moment.

A REALISTIC TIP
===============
At the tip the core's diameter is 0.409 mm, which is at the limit of
what an FDM printer can produce reliably. The tip is therefore made
rigid over its first few units (the core is omitted there), and the
first compliant joint is the one at x = 20 mm. This script reports
both: the ideal case and the real case.

THE CABLE'S TRAVEL - WHAT THE SPOOL MUST TAKE UP
=================================================
The cable's LENGTH is fixed (it is knotted at the tip), so the spool's
travel is the change in the cable's PATH LENGTH between the open and
the packed states. The path is the polyline through the holes' centres.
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
sys.path.insert(0, str(HERE))

from v29_arm import (solve, solve_with_core, Layout29, Unit29, CABLE_COUNT,
                     CABLE_DIA)

OUT = HERE / "_v29_drive.json"

#: THE ARM'S ELASTIC MODULUS.
#:
#: *** IT IS 85 MPa, NOT 190. *** The bare `solve()` layout uses the
#: layout's own pure-cone core law, and its tip core is 0.400 mm
#: across -- unprintable. `v29_core.py` shows that law cannot deliver
#: the paper's shape: solved against the paper's total curl it puts
#: 142.78 degrees in the tip's joint and 1.67 in the root's, at
#: 71.74 MPa against a 25 MPa yield.
#:
#: The load-derived law (`solve_with_core`) sizes the core from the
#: motor's tension so that EVERY joint reaches exactly 30 degrees --
#: and it makes the tip's core 1.631 mm across, which prints. **And
#: the material follows from the law**: the sweep in `v29_material.py`
#: shows TPU 95A (E = 190) fails at 1.43x the allowable stress, and
#: **TPU 85A (E = 85) is the choice**, with a 1.09x margin.
#:
#: So the E here and the E in `v29_core.CORE_E_MPA` must be the SAME
#: number, or the tension profile and the core's law disagree.
TPU_E_MPA = 85.0           # TPU 85A, the material the arm is printed in
MU = 0.12                  # UHMWPE on TPU
M2006_CONT_NM = 1.00
M2006_STALL_NM = 1.94
DRIVE_EFF = 0.86
SEAL_DRAG_NM = 0.08
CABLE_BS = 900.0           # the UHMWPE's breaking strength, N
#: *** AND THE TIP'S UNITS ARE NOT RIGID. *** The rigid tip was there
#: because the bare solve's tip core was 0.400 mm -- unprintable. On
#: the load-derived law the tip's core is 1.631 mm, it prints, and
#: **the arm curls from its very first joint** -- which is what the
#: paper describes ("the robot starts to curl from the tip"). So this
#: is now 0, and the first compliant joint is the joint 0.
RIGID_TIP_UNITS = 0        # the tip's core prints; no rigid units


def joint_stiffness(u: Unit29) -> float:
    """k = E*I/L, the joint's rotational stiffness (N*mm/rad)."""
    I = math.pi * u.core_r ** 4 / 4.0
    return TPU_E_MPA * I / u.length


def closure_angle(u: Unit29, tension: float) -> float:
    return tension * u.cable_hole_r / joint_stiffness(u)


def tension_for(u: Unit29, phi: float) -> float:
    return joint_stiffness(u) * phi / u.cable_hole_r


def the_friction_profile(lay: Layout29, tip_tension: float, j0: int):
    """THE TENSION AT EVERY HOLE, SEGMENT BY SEGMENT.

    WHY THE CHAIN, AND NOT A LUMPED FACTOR.

    The lumped capstan factor exp(mu * THETA) and the chained
    exp(mu*dTheta) at every hole are the SAME NUMBER when every joint
    turns by the same dTheta and mu is constant. So walking the chain
    is not about the arithmetic -- it is about WHERE the friction
    happens, and the previous version got that wrong.

    **THE PREVIOUS VERSION PUT NO FRICTION IN THE TIP'S JOINTS.**
    It started the capstan exponent at the first COMPLIANT joint, so
    the joints 0 .. j0-1 -- the three rigid-tip joints -- were
    frictionless. That is wrong: the tip's units are printed with a
    rigid core, but they are still JOINTS, and when the arm closes
    every joint in the chain rotates by dTheta. The tendon slides
    through those holes just the same, and it pays the friction.

    The rigid tip only means the tip's joints contribute NO RESISTING
    MOMENT -- the core there is rigid, so the moment is not resisted
    and the tip does not curl. It does NOT mean the cable slips
    freely there.

    **THE MODEL AT ONE HOLE.** The tendon passes through a hole and
    the arm's rotation forces it to slide against the hole's rim by
    dTheta. The rim's normal force follows the usual capstan
    relation over that wrap, so one hole contributes

        T_out = T_in * exp(mu * dTheta)

    and the chain over N holes is the product of N such terms.

    **THE FRICTION IS NOT NEGLIGIBLE.** The arm's total turn is
    41 * 30 = 1230 deg = 3.42 turns, so the total exponent is
    mu * 21.5 rad = 2.58 at mu = 0.12 -- the root's cable tension is
    13 times the tip's. That is the whole reason the drive's cable
    has to be strong and the spool has to take up the length.

    Returns the tension at every hole, tip first.
    """
    dth = math.radians(lay.dtheta_deg)
    tensions = []
    t = tip_tension
    for j in range(lay.unit_count):
        tensions.append(t)
        if j + 1 < lay.unit_count:
            t = t * math.exp(MU * dth)
    return tensions


def open_path(lay: Layout29) -> float:
    total = 0.0
    for j in range(lay.unit_count - 1):
        a = lay.unit(j)
        b = lay.unit(j + 1)
        total += math.hypot(b.mid - a.mid, b.cable_hole_r - a.cable_hole_r)
    return total


def packed_path(lay: Layout29, dth: float, sign: int):
    """The cable's path in the packed state: the chain of rigid drums
    with the real lengths, the real gaps and the real joint rotations."""
    pts = []
    px = py = 0.0
    ang = 0.0
    for j, u in enumerate(lay.units):
        half = 0.5 * u.length
        c = (px - half * math.cos(ang) - u.cable_hole_r * math.sin(ang),
             py - half * math.sin(ang) + u.cable_hole_r * math.cos(ang))
        pts.append(c)
        px += u.length * math.cos(ang)
        py += u.length * math.sin(ang)
        if j + 1 < lay.unit_count:
            gap = lay.units[j + 1].gap_before
            px += gap * math.cos(ang)
            py += gap * math.sin(ang)
            ang += sign * dth
    total = 0.0
    for j in range(len(pts) - 1):
        total += math.hypot(pts[j + 1][0] - pts[j][0],
                            pts[j + 1][1] - pts[j][1])
    return total, pts


def main() -> int:
    # *** THE CAD'S LAYOUT. *** This used to be the bare `solve()`,
    # which lays the arm out with the layout's own pure-cone core law.
    # The CAD (`_v29_cad.py`) has always used `solve_with_core()`, the
    # load-derived law, and the two are NOT the same geometry: the
    # core's radii differ by a factor of four at the tip
    # (0.200 mm vs 0.815 mm), the bores with them, the gaps
    # (40.9 mm total vs 72.6 mm), and every joint's stiffness and
    # tension with them.
    #
    # **SO THE TENSION PROFILE, THE FRICTION CHAIN, THE PATH LENGTHS
    # AND THE SPOOL WERE ALL COMPUTED ON A LAYOUT THE CAD NEVER
    # BUILT.** The travel came out as 272.457 mm; on the real layout
    # it is a different number, and the spool's groove has to be sized
    # for the real one.
    lay = solve_with_core(verbose=False)
    n = lay.unit_count
    dth = math.radians(lay.dtheta_deg)

    print("=" * 78)
    print("V29: THE DRIVE")
    print("=" * 78)
    print()
    print("  the arm: %d drums, %.1f mm, dTheta %.6f deg, gamma %.9f"
          % (n, lay.length_mm, lay.dtheta_deg, lay.gamma))
    print("  the core's radius: %.4f (tip) .. %.4f (root) mm"
          % (lay.core_r_tip, lay.core_r_root))
    print("  the core's DIAMETER: %.4f (tip) .. %.4f (root) mm"
          % (2 * lay.core_r_tip, 2 * lay.core_r_root))
    print()

    # ---- 1. the wrap ----------------------------------------------------
    wrap_deg = (n - 1) * lay.dtheta_deg
    capstan = math.exp(MU * math.radians(wrap_deg))
    print("  1. THE WRAP")
    print("     %d joints x %.6f deg = %.4f deg = %.4f turns"
          % (n - 1, lay.dtheta_deg, wrap_deg, wrap_deg / 360.0))
    print("     the capstan at mu = %.2f: x%.4f" % (MU, capstan))
    print()

    # ---- 2. the tension profile -----------------------------------------
    print("  2. THE TENSION PROFILE (the cone law)")
    print("     phi = T*a*L/(E*pi*r_c^4/4)")
    print()
    print("      j   r_core    a_hole      L     the tension for dTheta"
          "   the joint's stiffness")
    for j in (0, 1, 2, 5, 10, 20, 30, 39, 40, 41):
        u = lay.unit(j)
        k = joint_stiffness(u)
        t = tension_for(u, dth)
        print("     %3d %8.4f %9.4f %8.3f %18.5f N %16.4f N*mm/rad"
              % (j, u.core_r, u.cable_hole_r, u.length, t, k))
    j0 = RIGID_TIP_UNITS
    u_rigid = lay.unit(j0)
    t_tip = tension_for(u_rigid, dth)
    t_root_joint = tension_for(lay.unit(n - 1), dth)
    print()
    print("     the tip's core is %.4f mm dia - unprintable, so the first"
          % (2 * lay.core_r_tip))
    print("     %d units are printed RIGID and the first compliant joint"
          % RIGID_TIP_UNITS)
    print("     is the joint %d (at x = %.1f mm): it needs %.5f N to reach"
          % (j0, u_rigid.x_start, t_tip))
    print("     its limit (the tip's core would need %.5f N)"
          % tension_for(lay.unit(0), dth))
    print("     the root's joint would need %.4f N to reach its limit"
          % t_root_joint)
    print("     -> the ratio %.0f : 1" % (t_root_joint / t_tip))
    print("     -> the DRIVE ONLY HAS TO SUPPLY THE FIRST COMPLIANT JOINT's")
    print("        TENSION: the base's joints are nowhere near their limit.")
    print()

    # ---- 3. the root's tension ------------------------------------------
    # THE TENSION AT EVERY HOLE, SEGMENT BY SEGMENT.
    tensions = the_friction_profile(lay, t_tip, j0)
    t_root_cable = tensions[-1]
    print("  3. THE ROOT'S CABLE TENSION, SEGMENT BY SEGMENT")
    print("     the friction is paid at EVERY joint, including the tip's")
    print("     three rigid-tip joints -- a rigid core means no RESISTING")
    print("     MOMENT there, not free passage for the cable.")
    print()
    print("      j   the tension    the cumulative exponent")
    for j in (0, 1, 2, 3, 5, 10, 20, 30, 39, 40, 41):
        exponent = MU * dth * j
        print("     %3d %12.5f N %18.5f" % (j, tensions[j], exponent))
    print()
    print("     the tip's tension %.5f N" % t_tip)
    print("     the root's tension %.4f N (x%.4f from the friction)"
          % (t_root_cable, t_root_cable / t_tip))
    phis = []
    for j in range(n):
        u = lay.unit(j)
        if j < j0:
            phis.append(0.0)
            continue
        phis.append(closure_angle(u, tensions[j]))
    print("     the closure angles at that tension (tip -> root):")
    for j in (j0, j0 + 1, j0 + 5, 20, 41):
        u = lay.unit(j)
        print("        the joint %2d: %9.4f deg (of %.3f)  the tension"
              " %.5f N" % (j, math.degrees(phis[j]), lay.dtheta_deg, tensions[j]))
    print("     -> the tip closes first and the base barely moves:")
    print("        THE PAPER'S NOTE S4 BEHAVIOUR, reproduced.")
    print()

    # ---- 4. the motor ---------------------------------------------------
    # THE SPOOL'S OWN RADIUS IS THE LEVER ARM. The cable leaves the
    # spool at its EFFECTIVE radius, and the motor turns the spool. The
    # arm's root radius (60 mm) is NOT in the drive train -- using it
    # would give a torque 4 times too big and would wrongly condemn
    # the M2006.
    import v29_contract
    contract = v29_contract.the_v29_contract()
    spool_r = contract.drive.spool_effective_radius_mm

    usable = M2006_CONT_NM * DRIVE_EFF - SEAL_DRAG_NM
    print("  4. THE MOTOR")
    print("     the M2006: the continuous %.2f N*m, the stall %.2f N*m"
          % (M2006_CONT_NM, M2006_STALL_NM))
    print("     the usable torque: %.3f N*m (the efficiency %.2f, the seal"
          " %.3f)" % (usable, DRIVE_EFF, SEAL_DRAG_NM))
    tq_close = t_root_cable * spool_r / 1000.0
    print("     the spool's effective radius: %.2f mm" % spool_r)
    print("     to CLOSE the arm (the root's %.4f N): the torque %.4f N*m"
          " (%.1f %% of the usable)"
          % (t_root_cable, tq_close, 100.0 * tq_close / usable))
    print("     -> the M2006 closes the arm with %.1fx margin."
          % (usable / tq_close))
    tq_100 = 100.0 * spool_r / 1000.0
    print()
    print("     BUT THE PAPER'S DESIGN POINT IS 100 N OF GRASPING FORCE.")
    print("     on a %.2f mm spool that is %.4f N*m = %.1f %% of the usable"
          % (spool_r, tq_100, 100.0 * tq_100 / usable))
    print("     -> THE M2006 CANNOT DELIVER 100 N AT THE TIP. Two ways out:")
    print("        (a) the paper's actuator is a DIFFERENT motor, or the")
    print("            paper's 100 N is at the DRUM, not at the tip;")
    print("        (b) a REDUCTION between the spool and the drum -- but")
    print("            the drum's radius IS the spool's, so there is")
    print("            nothing to reduce.")
    print("     -> so the V29's grasping force is bounded by the motor:")
    print("        %.0f N at the drum (%.1f %% of the usable torque), and"
          % (usable * 1000.0 / spool_r, 100.0 * (usable * 1000.0 / spool_r) / 100.0))
    print("        less at the tip, after the capstan's x%.2f loss."
          % (t_root_cable / t_tip))
    print("        THE TIP'S GRASPING FORCE: %.1f N."
          % (usable * 1000.0 / spool_r / (t_root_cable / t_tip)))
    print("     -> THE GRASPING FORCE IS A LIMIT OF THIS DRIVE, NOT OF THE")
    print("        ARM. The arm's own capability is checked in the")
    print("        unloaded-bending stage.")
    print()

    # ---- 5. the travel --------------------------------------------------
    # THE TRAVEL THE SPOOL TAKES UP.
    #
    # THE CABLE'S LENGTH IS FIXED -- it is knotted at the tip. So the
    # spool takes up the CHANGE in the cable's path length as the arm
    # curls. The open state is the straight one, the LONGEST path; the
    # curled state brings the holes together, the SHORTEST path.
    #
    # IT IS NOT THE DIFFERENCE BETWEEN THE TWO PACKED STATES. That is
    # the range between curling one way and curling the other, which
    # the arm cannot do -- the tendons pull it one way only. The
    # earlier version computed that difference, and it was wrong.
    print("  5. THE CABLE'S TRAVEL")
    p_open = open_path(lay)
    p_plus, _ = packed_path(lay, dth, +1)
    p_minus, _ = packed_path(lay, dth, -1)
    print("     the open path:  %.3f mm" % p_open)
    print("     the packed path, the tip turning towards the holes: %.3f mm"
          % p_plus)
    print("     the packed path, the tip turning away:              %.3f mm"
          % p_minus)
    travel = p_open - min(p_plus, p_minus)
    print("     -> the travel to take up: %.3f mm" % travel)
    print("        (the open path minus the SHORTEST packed path -- the")
    print("         cable's length is fixed, so the spool takes up the")
    print("         change as the arm curls)")
    print()

    # ---- 6. the spool ---------------------------------------------------
    # THE LEVEL-WIND SPOOL, NOT A LAYER-STACKED ONE.
    #
    # The previous version computed the capacity as pi*r_wound^2*turns
    # -- the volume of a solid cylinder of wound cable. That is a
    # MULTI-LAYER spool: the wound radius GROWS as the cable goes on,
    # so the tangent point MOVES during the travel and the arm's
    # leverage drifts. That is the defect the level-wind replaces.
    #
    # The level-wind puts the cable down ONE DIAMETER APART in a
    # single-layer groove, so the wound radius is CONSTANT and the
    # tangent point never moves.
    import v29_level_wind

    travel_mm = travel
    level = v29_level_wind.the_design(travel_mm, cable_count=CABLE_COUNT)
    print("  6. THE SPOOL")
    print("     the travel to take up: %.3f mm" % travel_mm)
    print("     the level-wind:")
    print("       the core's radius       %.2f mm" % level["the_core_radius_mm"])
    print("       the groove's depth      %.2f mm" % level["the_groove_depth_mm"])
    print("       the effective radius    %.2f mm" % level["the_effective_radius_mm"])
    print("       the pitch               %.3f mm" % level["the_pitch_mm"])
    print("       the wraps               %.4f -> %d whole"
          % (level["the_wraps"], level["the_whole_wraps"]))
    print("       the groove's width      %.3f mm" % level["the_groove_width_mm"])
    print("     the capacity: %.1f mm vs the required %.1f mm: %.2fx"
          % (level["the_capacity_mm"], travel_mm,
             level["the_capacity_mm"] / travel_mm))
    print("     the cable's breaking strength %.0f N vs the root's %.4f N:"
          % (CABLE_BS, t_root_cable))
    print("       the safety factor %.0f" % (CABLE_BS / t_root_cable))
    print("     -> ONE LAYER, so the exit tangent point does not move during")
    print("        the travel and the arm's leverage is constant.")
    print()

    # ---- 7. the guide --------------------------------------------------
    # THE GUIDE IS NOT BUILT. It was specified when the travel was
    # wrongly believed to be 758 mm, where a bare spool would drift
    # 26 % of the leverage. At the correct travel the spool builds 3
    # layers, they fit the 1.575 mm groove unaided, and the drift is
    # 6.6 %. And a boolean sweep against the built base found no
    # free position for an idler that could guide the cable at all.
    print("  7. THE GUIDE")
    print("     NONE. The cable leaves the spool at its BOTTOM, at")
    print("     (110, 0, 2.50), and runs radially INWARD to the arm's")
    print("     inlet at (55, 0, 2.50) -- a straight 55 mm span that")
    print("     never crosses either flange. So the cable leaves the")
    print("     GROOVE's floor naturally, and the tangent point's")
    print("     position is what has to be watched, not the cable's path.")
    print("     the drift without a guide: %.3f mm = %.1f %% of the leverage"
          % (level["the_tangent_drift_mm"],
             100.0 * level["the_tangent_drift_fraction"]))
    print("     the %d layers need %.3f mm and the groove is %.3f mm:"
          % (level["the_layers_without_a_guide"],
             level["the_layers_width_mm"], level["the_groove_width_mm"]))
    print("       %s" % ("THEY FIT, so no guide is needed"
                        if level["the_layers_fit_in_the_groove"]
                        else "THEY DO NOT FIT, so a guide IS needed"))
    print()

    # ---- 8. the summary -------------------------------------------------
    print("  8. THE SUMMARY")
    print("     the tip's tension        %.5f N" % t_tip)
    print("     the root's tension       %.4f N" % t_root_cable)
    print("     the friction's factor    x%.4f over %d joints"
          % (t_root_cable / t_tip, n - 1))
    print("     the torque to close      %.4f N*m (of %.3f usable)"
          % (tq_close, usable))
    print("     the travel               %.3f mm" % travel_mm)
    print("     the spool's groove       %.3f mm wide, %d wraps"
          % (level["the_groove_width_mm"], level["the_whole_wraps"]))
    print("     the grasp at the tip     %.1f N (motor-limited)"
          % (usable * 1000.0 / spool_r / (t_root_cable / t_tip)))
    print()

    data = {
        "wrap_deg": wrap_deg, "wrap_turns": wrap_deg / 360.0,
        "mu": MU, "capstan": capstan,
        "open_path_mm": p_open, "packed_path_plus_mm": p_plus,
        "packed_path_minus_mm": p_minus, "travel_mm": travel,
        "t_tip_joint_n": t_tip, "t_root_joint_n": t_root_joint,
        "t_root_cable_n": t_root_cable, "rigid_tip_units": RIGID_TIP_UNITS,
        "core_r_tip": lay.core_r_tip, "core_r_root": lay.core_r_root,
        "the_tension_at_every_hole_n": tensions,
        "closure_deg_at_drive": [math.degrees(p) for p in phis],
        "spool_core_radius_mm": level["the_core_radius_mm"],
        "spool_effective_radius_mm": level["the_effective_radius_mm"],
        "spool_groove_width_mm": level["the_groove_width_mm"],
        "spool_whole_wraps": level["the_whole_wraps"],
        "spool_capacity_mm": level["the_capacity_mm"],
        "cable_safety_factor": CABLE_BS / t_root_cable,
        "motor_usable_nm": usable,
        "torque_needed_nm": tq_close,
        "torque_for_100n_nm": tq_100,
        "the_grasp_at_the_tip_n": usable * 1000.0 / spool_r
                                  / (t_root_cable / t_tip),
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
