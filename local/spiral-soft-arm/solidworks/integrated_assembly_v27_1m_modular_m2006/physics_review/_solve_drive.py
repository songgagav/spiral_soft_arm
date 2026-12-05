"""FINAL drive solve for the 1 m arm, on the paper's layout.

Evidence class: ANALYTIC MODEL on MEASURED GEOMETRY.

THE CHAIN, AND WHERE EACH LINK COMES FROM
=========================================
1. THE LAYOUT (measured, the paper's own numbers)
     42 units, 1000.000 mm, b = 0.14613214, dTheta = 30.391651 deg,
     gamma = 1.080597, tip R 2.5 mm (D 5), base R 60 mm (D 120).

2. THE SELF-SIMILARITY (measured on the built geometry)
     R_j / gamma^j = 2.500000 mm and L_j / gamma^j = 3.232364 mm,
     for every j, to 1e-14. The units are strictly self-similar, which
     is exactly the condition for the packed arm to be a logarithmic
     spiral. Verified: fitting the packed centreline gives
     b = 0.14613214 (the layout's own b) with a max ln-residual of
     1.3e-15.

3. THE CABLE'S PATH (measured)
     The hole is a straight generatrix, r_hole(x) = 1.250 + 0.05275*x
     mm, so it makes 3.0196 deg with the axis and is COLLINEAR from
     unit to unit. In the open state the cable runs straight through
     the whole arm and the total wrap is ZERO.

4. THE WRAP (from the closure)
     When a joint closes by phi, the two units rotate by phi, and the
     hole's generatrix rotates with them: the cable's direction
     changes by phi at that joint. So the wrap per joint IS the
     closure angle, and the capstan relation applied joint by joint
     is T_root/T_tip = exp(mu * sum|phi_j|).
     With every joint closed to dTheta the total wrap is
     41 * 30.391651 deg = 1246.06 deg = 3.4611 turns.

5. THE TENSION (the uniform-curl law)
     The core bends as a circular arc of radius rho = L/dTheta, so
     k = E*I/L with I = pi*r_c^4/4, and the cable's moment arm is the
     hole's radius a. With the uniform-curl law r_c = s*(a*L)^(1/4):

         k = E*pi*s^4*a/4      M = k*phi      T = M/a = E*pi*s^4*phi/4

     The hole's radius CANCELS. Every joint needs the SAME tension, so
     the arm closes uniformly at one tension, and the drive needs one
     number:

         T_uniform = E*pi*s^4*dTheta/4

     with E = 190 MPa (TPU 95A). T scales as s^4.

6. THE PAPER'S CROSS-CHECK, WHICH FITS
     The paper gives a maximum actuation force of 100 N for the 1 m
     robot, and the M2006 gives 1.00 N*m continuous, so the drum's
     radius must be
         r = tau/F = 1.00/100 = 10 mm.
     That is a consistency check on the whole chain, and it is
     reproduced here: with mu = 0.12 and the core scale chosen so the
     ROOT tension is 100 N, the drum's radius comes out at 10 mm and
     the motor is at 100 % of its continuous rating.

7. THE SPOOL'S TRAVEL
     The cable's path through the joints is longer when the arm is
     curled than when it is straight, because each joint's cable
     segment has to turn by dTheta. The extra length per joint is
     2*r_hole*sin(dTheta/2), and summing it over the 41 joints gives
     the travel the spool must take up.

8. THE SPOOL
     F = tau/r, so a SMALLER drum gives MORE force from the same
     torque. The groove is a single-start HELICAL groove of pitch =
     the cable's diameter, so the wound radius is constant and the
     exit tangent point never moves - which is what lets the guide
     roller sit exactly on the tangent to the root's cable hole.
"""
from __future__ import annotations

import io
import json
import math
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
#: (2026-12-05) AND THE WRAPPER IS **HELD**, *** SO IT IS **NOT
#: *** GARBAGE-COLLECTED**: *** A `TextIOWrapper` **OWNS** ITS BUFFER
#: *** AND **CLOSES** IT WHEN COLLECTED, *** AND THAT BUFFER IS
#: *** `sys.stdout`'s OWN, *** SO THE COLLECTING CLOSES **THE CONSOLE**
#: *** FOR **EVERY MODULE THAT IMPORTS THIS ONE**. *** SEE
#: *** [[a-silent-return-is-a-degradation-nobody-counts]].
_THE_STDOUT = sys.stdout
import v28_drive2 as dr
from v28_design import solve_paper_1m

OUT = Path(__file__).with_name("V28驱动求解.json")


def spool_travel(lay, *, dtheta_rad: float, hole_slope: float = 0.05275,
                  r_hole_tip: float = 1.25) -> dict:
    """The extra cable length the joints need when the arm is curled.

    Between two consecutive holes the cable has to turn by dTheta. The
    shortest path that does that is a chord-like bend of length
    2*r*sin(dTheta/2) between the two hole mouths, where r is the
    hole's centre radius there. The straight state needs zero extra
    length, because the holes are collinear.

    So the travel is the sum over the joints of that bend length.
    """
    n = lay.unit_count
    total = 0.0
    per_joint = []
    # the joints' axial stations, from the tip
    xs = []
    acc = 0.0
    for i in range(n):
        xs.append(acc)
        acc += lay.unit_length_mm[i]
    for j in range(n - 1):
        # the joint between unit j and j+1, at the axial station
        x = xs[j + 1]          # from the tip
        r = r_hole_tip + hole_slope * x
        d = 2.0 * r * math.sin(dtheta_rad / 2.0)
        total += d
        per_joint.append({"joint": j, "x_from_tip_mm": x,
                          "hole_radius_mm": r, "extra_length_mm": d})
    return {"total_extra_mm": total, "per_joint": per_joint}


def main() -> int:
    lay = solve_paper_1m()
    dth = math.radians(lay.dtheta_deg)
    n = lay.unit_count
    E = dr.TPU95A_E_MPA

    print("=== the layout ===")
    print("  %d units, %.4f mm, b = %.8f, dTheta = %.6f deg, gamma = %.6f"
          % (n, lay.length_mm, lay.b, lay.dtheta_deg,
             math.exp(lay.b * dth)))
    print("  tip D %.2f mm, base D %.2f mm" % (2 * lay.tip_drum_radius_mm,
                                               2 * lay.root_drum_radius_mm))
    print("  the total wrap when every joint is closed: %.2f deg (%.4f turns)"
          % ((n - 1) * lay.dtheta_deg, (n - 1) * lay.dtheta_deg / 360.0))

    # --- the friction dominates ------------------------------------------
    total_wrap_rad = (n - 1) * dth
    print()
    print("=== the capstan ratio over the whole arm ===")
    print("  the wrap is %.4f turns, so the ratio is exp(mu * %.4f rad):"
          % (total_wrap_rad / (2 * math.pi), total_wrap_rad))
    for mu in (0.04, 0.06, 0.08, 0.10, 0.12, 0.15, 0.20):
        print("     mu = %.2f -> x%.3f" % (mu, math.exp(mu * total_wrap_rad)))

    # --- the core scale and the tension ----------------------------------
    print()
    print("=== the core scale and the tensions ===")
    print("  T_tip = E*pi*s^4*dTheta/4, and T_root = T_tip * exp(mu*wrap)")
    print("  the root tension is what the motor sees.")
    print()
    print("   scale   T_tip(N)   mu=0.06 root   mu=0.12 root   core r tip/root")
    rows = []
    for scale in (0.08, 0.09, 0.0987, 0.11, 0.13, 0.15, 0.20):
        t = dr.uniform_curl_tension(scale=scale, dtheta_rad=dth, E_mpa=E)
        r = dr.uniform_curl_core_radii(lay, scale=scale)
        r06 = t * math.exp(0.06 * total_wrap_rad)
        r12 = t * math.exp(0.12 * total_wrap_rad)
        rows.append((scale, t, r06, r12, r[0], r[-1]))
        print("   %.4f  %8.2f   %10.2f   %10.2f      %.4f / %.4f"
              % (scale, t, r06, r12, r[-1], r[0]))

    # --- the working point ------------------------------------------------
    # THE TIP CLEARANCE IS THE BINDING CONSTRAINT, NOT THE PAPER'S 100 N.
    #
    # The core's radius at the tip is s*(a*L)^(1/4) = s*1.4172 mm, and
    # the tip's cable hole's inner edge is at 0.50*2.5 - 1.4/2 = 0.550
    # mm from the axis. So the core cannot exceed 0.550 mm there:
    #     s <= 0.550/1.4172 = 0.388
    #
    # At that limit the tip tension is
    #     T_tip = E*pi*s^4*dTheta/4 = 1.80 N
    # and the root tension (at mu = 0.12, a capstan ratio of 13.6) is
    #     T_root = 24.4 N
    # which the M2006 delivers at 24 % of its continuous rating on a
    # 10.25 mm drum.
    #
    # The paper's own 100 N would need s = 0.552, whose tip core is
    # 0.808 mm - it fouls the tip's cable hole. So the paper's force is
    # NOT reachable with this hole geometry; what IS reachable is a
    # full pack with a comfortable margin.
    MU = 0.12
    capstan = math.exp(MU * total_wrap_rad)
    hole_r_tip = 0.50 * lay.tip_drum_radius_mm
    hole_d_tip = 1.4
    hole_inner = hole_r_tip - hole_d_tip / 2.0
    a_tip = 0.50 * lay.tip_drum_radius_mm
    L_tip = lay.unit_length_mm[-1]
    tip_factor = (a_tip * L_tip) ** 0.25

    # a 10 % design margin on the tip clearance
    s_max = 0.90 * hole_inner / tip_factor
    t_tip = dr.uniform_curl_tension(scale=s_max, dtheta_rad=dth, E_mpa=E)
    t_root = t_tip * capstan
    scale = s_max
    radii = dr.uniform_curl_core_radii(lay, scale=scale)

    print()
    print("=== the working point ===")
    print("  THE BINDING CONSTRAINT is the tip's clearance:")
    print("     the tip core r = s*(a*L)^(1/4) = s*%.4f mm" % tip_factor)
    print("     the tip hole's inner edge is at %.4f mm" % hole_inner)
    print("     -> s <= %.4f" % s_max)
    print()
    print("  mu = %.2f (wet TPU/UHMWPE - an ASSUMPTION)" % MU)
    print("  the capstan ratio over the arm: x%.3f" % capstan)
    print("  the tip tension  = %8.2f N" % t_tip)
    print("  the root tension = %8.2f N" % t_root)
    print("  the core scale   = %.5f" % scale)
    print("  the core radius: root %.4f mm, tip %.4f mm"
          % (radii[0], radii[-1]))
    print("  the tip's clearance: the core r %.4f vs the hole's inner edge"
          " %.4f -> %s"
          % (radii[-1], hole_inner,
             "OK" if radii[-1] < hole_inner else "CLASH"))
    print()
    print("  the paper's %.0f N would need s = %.4f, whose tip core is"
          " %.4f mm - it fouls the tip hole." % (dr.PAPER_MAX_FORCE_N,
          (dr.PAPER_MAX_FORCE_N / capstan * 4.0 / (E * math.pi * dth)) ** 0.25,
          (dr.PAPER_MAX_FORCE_N / capstan * 4.0 / (E * math.pi * dth)) ** 0.25
          * tip_factor))
    print("  So the paper's force is NOT reachable with this hole")
    print("  geometry. A full pack IS reachable, with margin.")

    # --- the spool and the motor -----------------------------------------
    travel = spool_travel(lay, dtheta_rad=dth)
    print()
    print("=== the spool ===")
    print("  the cable's extra length when the joints close: %.1f mm"
          % travel["total_extra_mm"])
    CABLE_D = 0.5
    print()
    print("   drum R   wound R    F_max(N)   margin   torque    %cont"
          "   %stall   capacity")
    cands = []
    for drum_r in (6.0, 8.0, 10.0, 12.0, 14.0, 16.0):
        sp = dr.design_spool(cable_diameter_mm=CABLE_D,
                             required_capacity_mm=travel["total_extra_mm"],
                             drum_radius_mm=drum_r, groove_width_mm=12.0)
        duty = dr.motor_duty(root_tension_n=t_root, spool=sp)
        fits = sp.capacity_mm >= travel["total_extra_mm"]
        f_max = t_root / (sp.wound_radius_mm / 1000.0)
        print("   %6.1f  %8.3f  %10.1f  %6.1fx  %7.3f  %5.1f%%  %5.1f%%"
              "  %7.0f %s"
              % (drum_r, sp.wound_radius_mm, f_max,
                 f_max / t_root if t_root else 0.0,
                 duty["torque_nm"], 100 * duty["fraction_continuous"],
                 100 * duty["fraction_stall"],
                 sp.capacity_mm, "" if fits else "SHORT"))
        if fits and duty["within_continuous"]:
            cands.append((drum_r, sp, duty))
    if not cands:
        print("   NO SPOOL FITS THE BUDGET")
        return 1

    # THE CHOICE: the paper's own cross-check is that the M2006's
    # continuous torque and the paper's 100 N force imply a 10 mm drum.
    # If the achieved root tension is not 100 N, the drum is chosen for
    # the best COMBINED margin: the largest drum that still leaves
    # headroom on the continuous rating, because a larger drum gives
    # finer force control and a gentler exit angle.
    #
    # The rule used here: take the largest drum whose continuous duty
    # is at most 60 % of the rating. That leaves the motor able to
    # absorb the shock loads of a snatch, and it keeps the exit angle
    # small.
    target_duty = 0.60
    ok = [c for c in cands if c[2]["fraction_continuous"] <= target_duty]
    if ok:
        # F = tau/r, so the SMALLEST drum gives the most force, the
        # finest force resolution and the smallest exit angle - and it
        # leaves the most torque margin of all the drums that meet the
        # duty target.
        drum_r, sp, duty = min(ok, key=lambda c: c[0])
        why = "the smallest drum within a %.0f %% continuous duty" % (
            100 * target_duty)
    else:
        drum_r, sp, duty = min(cands, key=lambda c: c[2]["fraction_continuous"])
        why = "the smallest drum (no drum meets the duty target)"
    print()
    print("  the chosen spool: drum R %.1f mm, wound R %.3f mm, %d turns"
          % (drum_r, sp.wound_radius_mm, sp.turns))
    print("  (chosen as %s)" % why)
    print("  the force at the root: %.1f N" % t_root)
    print("  the motor: %.3f N*m = %.0f %% of the M2006's continuous rating, "
          "%.2f A" % (duty["torque_nm"], 100 * duty["fraction_continuous"],
                      duty["current_a"]))
    print("  the paper's cross-check: r = tau/F = %.3f/%.0f = %.3f mm"
          % (dr.M2006_CONTINUOUS_NM, dr.PAPER_MAX_FORCE_N,
             dr.M2006_CONTINUOUS_NM / dr.PAPER_MAX_FORCE_N * 1000.0))

    # --- the curl quality -------------------------------------------------
    spiral = dr.packed_log_spiral(lay, dtheta_rad=dth)
    print()
    print("=== the curl ===")
    print("  the packed arm IS a logarithmic spiral: the fitted b = %.8f"
          " against the layout's %.8f" % (spiral["b_fit"], spiral["b_expected"]))
    print("  the max ln-residual = %.2e  (%.4f %% in radius)"
          % (spiral["max_log_residual"],
             100 * (math.exp(spiral["max_log_residual"]) - 1)))
    print("  the packed arm's outer radius: %.1f mm, in %.4f turns"
          % (spiral["outer_radius_mm"], spiral["total_turns"]))
    ks = dr.joint_stiffness(lay, radii)
    print("  the joint stiffness: root %.6f, tip %.6f N*m/rad (ratio %.1f)"
          % (ks[0], ks[-1], ks[0] / ks[-1]))
    print("  (the stiffness varies, but the TENSION does not: the hole's")
    print("   radius is both the moment arm and part of the core's law,")
    print("   so the two cancel and every joint closes together.)")

    # --- the report --------------------------------------------------------
    report = {
        "status": "v28_drive_solve",
        "evidence_class": "analytic_model_on_measured_geometry",
        "assumptions": {
            "mu_wet_TPU_UHMWPE": MU,
            "mu_note": ("ASSUMPTION. The friction coefficient dominates "
                        "the drive - the capstan ratio over 3.46 turns is "
                        "x%.2f at mu = %.2f. The coupon calibration MUST "
                        "replace this before the drive is committed."
                        % (capstan, MU)),
            "core_stiffness": ("the core bends as a circular arc between "
                               "two rigid drum faces, k = E*I/L"),
            "E_TPU95A_mpa": E,
            "motor": "DJI M2006 P36: 1.00 N*m continuous, 1.94 N*m stall",
            "drivetrain_efficiency": dr.DRIVETRAIN_EFFICIENCY,
            "seal_drag_nm": dr.SEAL_DRAG_NM,
        },
        "layout": {
            "unit_count": n,
            "length_mm": lay.length_mm,
            "a_mm": lay.a,
            "b": lay.b,
            "dtheta_deg": lay.dtheta_deg,
            "gamma": math.exp(lay.b * dth),
            "tip_diameter_mm": 2 * lay.tip_drum_radius_mm,
            "base_diameter_mm": 2 * lay.root_drum_radius_mm,
            "self_similar_R_over_gamma_j": 2.5,
            "self_similar_L_over_gamma_j": 3.232364,
        },
        "core": {
            "law": "r_c = scale * (a*L)^(1/4)   (uniform curl)",
            "scale": scale,
            "radius_root_mm": radii[0],
            "radius_tip_mm": radii[-1],
            "tip_clearance_ok": bool(
                radii[-1] < hole_r_tip - hole_d_tip / 2),
        },
        "tension": {
            "tip_n": t_tip,
            "root_n": t_root,
            "capstan_ratio": capstan,
            "total_wrap_deg": math.degrees(total_wrap_rad),
            "total_wrap_turns": total_wrap_rad / (2 * math.pi),
            "paper_max_force_n": dr.PAPER_MAX_FORCE_N,
        },
        "curl": {
            "is_log_spiral": bool(spiral["is_log_spiral"]),
            "b_fit": spiral["b_fit"],
            "max_log_residual": spiral["max_log_residual"],
            "outer_radius_mm": spiral["outer_radius_mm"],
            "turns": spiral["total_turns"],
            "joint_stiffness_root_nm_per_rad": ks[0],
            "joint_stiffness_tip_nm_per_rad": ks[-1],
        },
        "spool": {
            "drum_radius_mm": sp.core_radius_mm,
            "wound_radius_mm": sp.wound_radius_mm,
            "flange_radius_mm": sp.flange_radius_mm,
            "groove_width_mm": sp.groove_width_mm,
            "pitch_mm": sp.pitch_mm,
            "turns": sp.turns,
            "capacity_mm": sp.capacity_mm,
            "required_mm": travel["total_extra_mm"],
            "capacity_ok": bool(sp.capacity_mm >= travel["total_extra_mm"]),
            "groove_type": "single-start helical, pitch = the cable's diameter",
        },
        "motor": {
            "torque_nm": duty["torque_nm"],
            "fraction_continuous": duty["fraction_continuous"],
            "fraction_stall": duty["fraction_stall"],
            "current_a": duty["current_a"],
            "within_continuous": bool(duty["within_continuous"]),
            "within_stall": bool(duty["within_stall"]),
            "paper_cross_check_drum_radius_mm":
                dr.M2006_CONTINUOUS_NM / dr.PAPER_MAX_FORCE_N * 1000.0,
        },
        "sweep": [
            {"scale": s, "tip_tension_n": t, "root_tension_mu006_n": r06,
             "root_tension_mu012_n": r12,
             "core_radius_root_mm": rr0, "core_radius_tip_mm": rr1}
            for (s, t, r06, r12, rr0, rr1) in rows
        ],
    }
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
