"""THE MOTOR RISK: M2006 vs M3508, AND THE CORE LAW THAT FOLLOWS.

THE RISK (contract section 6.4)
--------------------------------
The M2006 is saturated at **exactly 100.0 %** of its usable torque:

    usable      = 1.00 N*m * 0.86 - 0.08 N*m = 0.7800 N*m
    to close    = 51.148 N * 15.25 mm / 1000 = 0.7800 N*m   ->  100.0 %

*** AND THE FIRST VERSION OF THIS SCRIPT ASKED THE WRONG
QUESTION, WHICH PRODUCED A NONSENSE. *** It re-derived the core law
from EACH motor's full capability -- and because the law IS derived
from the motor's tension, EVERY motor came out at exactly 100.0 %.
That is the fixed point, not a comparison.

THE RIGHT COMPARISON: **HOLD THE DESIGN POINT FIXED.**

The design point is the paper's shape: 41 joints x 30 deg = 1230 deg
of total curl, and the core law that delivers it. That law fixes the
tension profile (tip 3.89 N, root 51.15 N), and the root's tension
fixes the torque the drive must deliver: **0.7800 N*m**.

So the question is: of each motor's AVAILABLE torque, what fraction
does the design point consume, and what margin is left?

    M2006: 0.7800 / 0.7800 = 100.0 %   ->  no margin at all
    M3508: 0.7800 / 2.5000 =  31.2 %   ->  3.2x margin

*** THE M3508 DOES NOT CHANGE THE ARM. *** It changes how much of the
motor the arm uses. The arm's shape, the core's law, the tip's grasp
force and the total curl are all IDENTICAL -- because the core law is
held fixed. That is the point of the comparison.

THE SECOND QUESTION, AND IT IS THE ONE THAT ACTUALLY DECIDES
--------------------------------------------------------------
The M3508's gearbox is **19:1**, the M2006's is **36:1**. So the
M3508 has 1.9x the continuous torque but **half the reduction**, and
half the reduction means **half the torque resolution**: the finest
cable tension the ESC can command is twice as coarse.

And that is the real trade: the M3508 buys 3.2x of torque margin and
costs 5.7x of tension resolution.

THE dTheta LEVER, AND WHY IT IS NOT FREE
----------------------------------------
Lowering dTheta to 24 deg lowers the total curl to 41 x 24 = 984 deg
-- the paper's 1230 deg is gone -- and it lowers the friction growth,
so the root's tension falls and the torque falls. But the arm then
does not pack into the paper's spiral.

Run:  python.exe -X utf8 v29_risk_motor.py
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

OUT = HERE / "_v29_risk_motor.json"

#: TPU 85A, the arm's material.
TPU_E_MPA = 85.0
#: TPU 85A's TENSILE STRENGTH. *** TPU HAS NO YIELD POINT ***, so
#: the check is against the strength, not a yield.
TPU_STRENGTH_MPA = 35.0
#: the UHMWPE cable's breaking strength
CABLE_BS_N = 900.0
#: the spool's effective radius -- the drive's lever arm
SPOOL_R_MM = 15.25
#: the paper's design point
PAPER_CURL_DEG = 1230.0
PAPER_DTHETA_DEG = 30.0
#: the ESC's current resolution. The DJI C610/C620 are current
#: controlled; 1000 steps over the rated current is a defensible
#: estimate for the quantisation.
ESC_STEPS = 1000.0


class Motor:
    """One motor's numbers."""

    def __init__(self, name, cont_nm, stall_nm, reduction, eff,
                 seal_drag_nm, body_dia, body_len, total_len,
                 shaft_dia, shaft_type, note=""):
        self.name = name
        self.cont_nm = cont_nm
        self.stall_nm = stall_nm
        self.reduction = reduction
        self.eff = eff
        self.seal_drag_nm = seal_drag_nm
        self.body_dia = body_dia
        self.body_len = body_len
        self.total_len = total_len
        self.shaft_dia = shaft_dia
        self.shaft_type = shaft_type
        self.note = note

    @property
    def usable_nm(self):
        return self.cont_nm * self.eff - self.seal_drag_nm


def the_design_point(lay, dtheta_deg=PAPER_DTHETA_DEG, mu=0.12,
                     tip_tension=None):
    """THE DESIGN POINT.

    The core's law is derived from the MOTOR's tension. So if we want
    to compare motors, the law has to be held FIXED and the motor's
    torque has to be compared against what the law demands.

    `tip_tension` IS the motor's grip on the design point:

      * None      -- the tip's tension is taken from the CONTRACT
                    (the M2006's design point), so the law is the
                    contract's and the required torque comes out at
                    exactly the M2006's 100.0 %.
      * a number  -- the tip's tension is FIXED, and the motor's
                    required torque is computed from the friction
                    growth that this dTheta produces. This is the
                    NON-CIRCULAR way to sweep dTheta: the arm's
                    grasping force is a property of the TASK, and the
                    motor has to deliver it through the friction.

    *** AND THE JOINT ANGLES COME OUT AT EXACTLY dTheta, BY
    CONSTRUCTION. *** With `r^4 = 4*M*L/(pi*E*theta)` the joint's
    stiffness is `k = E*I/L = M/theta`, so `phi = M/k = theta` at
    every joint, for any theta. That is why the law is called
    "uniform-curl".
    """
    import v29_core
    import _v29_drive as drive

    n = lay.unit_count
    dth = math.radians(dtheta_deg)

    # THE FRICTION CHAIN, from the ROOT down to the tip. The motor's
    # torque is spent at the root; each hole takes its own
    # exp(mu*dTheta) as the cable slides.
    growth = math.exp(mu * dth * (n - 1))
    if tip_tension is None:
        # the contract's design point: the root's tension is the
        # M2006's 0.78 N*m through the spool.
        t_root = 0.78 / (SPOOL_R_MM / 1000.0)
    else:
        t_root = tip_tension * growth
    tensions = [t_root]
    for _ in range(n - 1):
        tensions.append(tensions[-1] / math.exp(mu * dth))
    tensions.reverse()
    t_tip = tensions[0]

    # THE LAW: the shape from the moments, then the scale so that
    # every joint reaches dTheta.
    moments = [tensions[j] * lay.unit(j).cable_hole_r for j in range(n)]
    shape = [(4.0 * moments[j] * lay.unit(j).length
              / (math.pi * TPU_E_MPA * dth)) ** 0.25 for j in range(n)]
    scale = 1.0                       # the shape IS the law's radius
    radii = [r * scale for r in shape]

    # the joint's angle: k = E*I/L over the UNIT's length, and the
    # law is built so that this comes to dTheta at every joint.
    phis = []
    worst = 0.0
    for j in range(n):
        u = lay.unit(j)
        I = math.pi * radii[j] ** 4 / 4.0
        k = TPU_E_MPA * I / u.length
        phis.append(math.degrees(moments[j] / k))
        z = math.pi * radii[j] ** 3 / 4.0
        worst = max(worst, moments[j] / z)
    # the joints' angles are the first n-1
    joint_phis = phis[:-1]

    return {
        "the_tensions": tensions,
        "the_tip_tension_n": t_tip,
        "the_root_tension_n": t_root,
        "the_capstan_growth": t_root / t_tip,
        "the_radii": radii,
        "the_moments": moments,
        "the_joint_angles_deg": joint_phis,
        "the_total_curl_deg": sum(joint_phis),
        "the_worst_stress_mpa": worst,
        "the_stress_margin": TPU_STRENGTH_MPA / worst if worst > 0 else None,
        "the_tip_core_radius_mm": radii[0],
        "the_root_core_radius_mm": radii[-1],
        "the_tip_bore_diameter_mm": 2.0 * (radii[0] + 0.02),
        "the_tip_bore_printable": 2.0 * (radii[0] + 0.02) > 0.8,
        "the_required_torque_nm": t_root * SPOOL_R_MM / 1000.0,
    }


def the_motor_report(motor, point, spool_r=SPOOL_R_MM):
    """How much of THIS motor the fixed design point consumes."""
    need = point["the_required_torque_nm"]
    used = 100.0 * need / motor.usable_nm
    margin = motor.usable_nm / need

    # THE RESOLUTION. *** THE ESC COMMANDS CURRENT, AND THE OUTPUT
    # TORQUE IS PROPORTIONAL TO THE CURRENT. *** So the finest torque
    # the ESC can command AT THE SPINDLE is the motor's continuous
    # torque divided by the number of current steps -- and the
    # reduction ratio does NOT enter.
    #
    # *** AN EARLIER VERSION OF THIS SCRIPT DIVIDED BY THE REDUCTION
    # RATIO, WHICH WAS WRONG. *** It gave the M3508 a 1.89x
    # "resolution" penalty (36/19). The real penalty is the OUTPUT
    # TORQUE ratio, 3.00x, because the M3508's continuous output is
    # 3 N*m and each current step moves 3x the torque.
    #
    # The consequence is that the M3508's tension step is 5.06 % of
    # the grasp force, not 0.27 %. That is a real coarse control, and
    # it is the price of the motor.
    shaft_step_nm = motor.cont_nm / ESC_STEPS
    tension_step_n = shaft_step_nm * 1000.0 / spool_r

    # THE GRASP FORCE. The motor bounds the tip's tension; the
    # friction takes it down to the tip.
    grasp = point["the_tip_tension_n"]

    # THE CABLE. The cable's breaking strength is 900 N, and the
    # tension it actually sees at the SPOOL is the root's.
    return {
        "the_motor": motor.name,
        "the_note": motor.note,
        "the_cont_nm": motor.cont_nm,
        "the_stall_nm": motor.stall_nm,
        "the_reduction": motor.reduction,
        "the_efficiency": motor.eff,
        "the_seal_drag_nm": motor.seal_drag_nm,
        "the_usable_nm": motor.usable_nm,
        "the_spool_radius_mm": spool_r,
        "the_required_torque_nm": need,
        "the_percent_of_usable": used,
        "the_margin": margin,
        "the_tip_grasp_force_n": grasp,
        "the_cable_bs_n": CABLE_BS_N,
        "the_root_cable_utilisation": point["the_root_tension_n"] / CABLE_BS_N,
        "the_tension_resolution_n": tension_step_n,
        "the_grasp_resolution_percent": 100.0 * tension_step_n / grasp,
        "the_body_dia_mm": motor.body_dia,
        "the_body_len_mm": motor.body_len,
        "the_total_len_mm": motor.total_len,
        "the_shaft_dia_mm": motor.shaft_dia,
        "the_shaft_type": motor.shaft_type,
        "the_travel_per_motor_rev_mm": 2.0 * math.pi * spool_r / motor.reduction,
    }


def main() -> int:
    print("=" * 78)
    print("THE MOTOR RISK: M2006 vs M3508, AT A FIXED DESIGN POINT")
    print("=" * 78)
    print()

    import v29_arm

    lay = v29_arm.solve_with_core(verbose=False)
    point = the_design_point(lay)

    print("  THE DESIGN POINT (the paper's shape, HELD FIXED)")
    print("     the total curl             %.3f deg" % point["the_total_curl_deg"])
    print("     the joint angles           %.4f .. %.4f deg"
          % (min(point["the_joint_angles_deg"]),
             max(point["the_joint_angles_deg"])))
    print("     the tip's tension          %.4f N" % point["the_tip_tension_n"])
    print("     the root's tension         %.4f N" % point["the_root_tension_n"])
    print("     the capstan growth         %.3fx" % point["the_capstan_growth"])
    print("     the tip's core radius       %.4f mm  (bore %.4f mm, printable %s)"
          % (point["the_tip_core_radius_mm"], point["the_tip_bore_diameter_mm"],
             "YES" if point["the_tip_bore_printable"] else "NO"))
    print("     the root's core radius      %.4f mm" % point["the_root_core_radius_mm"])
    print("     the worst stress            %.3f MPa  (margin %.2fx vs 35 MPa)"
          % (point["the_worst_stress_mpa"], point["the_stress_margin"]))
    print("     THE TORQUE THE DRIVE NEEDS  %.4f N*m" % point["the_required_torque_nm"])
    print()

    m2006 = Motor("M2006 P36", 1.00, 1.94, 36.0, 0.86, 0.08,
                  24.4, 64.8, 64.8, 6.0, "D6 (the flat 2.5 from the axis)",
                  "the contract's motor")
    m3508 = Motor("M3508 P19", 3.00, 6.00, 19.0, 0.86, 0.08,
                  42.0, 66.7, 98.4, 10.0, "D10",
                  "DJI RoboMaster, 3 N*m continuous max output")

    reports = {}
    for motor in (m2006, m3508):
        rep = the_motor_report(motor, point)
        reports[motor.name] = rep
        print("  %s   (%s)" % (motor.name, motor.note))
        print("     the available torque      %.4f N*m  (%.2f x %.2f - %.2f)"
              % (rep["the_usable_nm"], motor.cont_nm, motor.eff,
                 motor.seal_drag_nm))
        print("     the design point needs    %.4f N*m" % rep["the_required_torque_nm"])
        print("     SO IT USES                %6.1f %% of the motor  (margin %.2fx)"
              % (rep["the_percent_of_usable"], rep["the_margin"]))
        print("     the tip's grasp force      %.2f N" % rep["the_tip_grasp_force_n"])
        print("     the cable at the spool     %.2f N  (%.2f %% of 900 N)"
              % (point["the_root_tension_n"],
                 100.0 * rep["the_root_cable_utilisation"]))
        print("     the tension resolution     %.5f N per ESC step"
              % rep["the_tension_resolution_n"])
        print("     the travel per motor rev   %.3f mm"
              % rep["the_travel_per_motor_rev_mm"])
        print()

    a = reports["M2006 P36"]
    b = reports["M3508 P19"]

    print("  THE VERDICT")
    print("     The M2006 uses %.1f %% of its usable torque -- it can close"
          % a["the_percent_of_usable"])
    print("     the arm and hold it, with NOTHING left over for the seal's")
    print("     drag changing, the grease thinning, the temperature rising,")
    print("     or the arm's own weight being underestimated. It is at the")
    print("     edge, and the edge is where machines fail.")
    print()
    print("     The M3508 uses %.1f %% -- a margin of %.2fx -- and THE ARM IS"
          % (b["the_percent_of_usable"], b["the_margin"]))
    print("     UNCHANGED: the same core law, the same 1230 deg, the same")
    print("     3.89 N grasp force, the same 0.8153 mm tip core. The motor")
    print("     swap changes the MOTOR's loading, not the machine.")
    print()
    print("     THE PRICE: the tension resolution coarsens from %.5f N to"
          % a["the_tension_resolution_n"])
    print("     %.5f N per ESC step (%.2fx coarser). *** AND THAT IS THE"
          % (b["the_tension_resolution_n"],
             b["the_tension_resolution_n"] / a["the_tension_resolution_n"]))
    print("     OUTPUT-TORQUE PENALTY, NOT A REDUCTION PENALTY: the ESC")
    print("     commands current and the output torque scales with it, so")
    print("     the ratio of the resolutions is the ratio of the OUTPUT")
    print("     TORQUES (%.2fx), not the ratio of the reductions (%.2fx)."
          % (b["the_tension_resolution_n"] / a["the_tension_resolution_n"],
             m2006.reduction / m3508.reduction))
    print("     On the tip's %.2f N grasp force that is"
          % point["the_tip_tension_n"])
    print("     %.2f %% -> %.2f %% of the grasp force per step."
          % (a["the_grasp_resolution_percent"], b["the_grasp_resolution_percent"]))
    print("     *** AND THAT IS THE RIGHT WAY TO READ IT: %.2f %% of the"
          % b["the_grasp_resolution_percent"])
    print("     grasp force per step is COARSE CONTROL -- the M3508's")
    print("     advantage is torque margin and its cost is a coarse")
    print("     tension control. Whether that matters depends on how the")
    print("     arm is driven: an ESC run open-loop on a pre-computed")
    print("     tension ramp does not care about the step size at all; an")
    print("     ESC closed on a tension sensor does. ***")
    print()
    print("     THE CABLE IS NOT THE LIMIT for either: the root's tension")
    print("     is %.1f N against a 900 N breaking strength."
          % point["the_root_tension_n"])
    print()

    # ---- the dTheta lever, done properly -------------------------------
    print("  THE dTheta LEVER (the arm's GRASP held at %.4f N)" % 3.8908)
    print("     dTheta  the total curl  the root's T   the torque   the M2006  the M3508")
    sweep = []
    for dth in (24.0, 27.0, 30.0, 33.0, 36.0):
        p = the_design_point(lay, dtheta_deg=dth, tip_tension=3.8908)
        need = p["the_required_torque_nm"]
        row = {
            "the_dtheta": dth,
            "the_total_curl_deg": p["the_total_curl_deg"],
            "the_root_tension_n": p["the_root_tension_n"],
            "the_torque_nm": need,
            "the_m2006_percent": 100.0 * need / m2006.usable_nm,
            "the_m3508_percent": 100.0 * need / m3508.usable_nm,
            "the_tip_core_radius_mm": p["the_tip_core_radius_mm"],
            "the_root_core_radius_mm": p["the_root_core_radius_mm"],
            "the_worst_stress_mpa": p["the_worst_stress_mpa"],
            "the_stress_margin": p["the_stress_margin"],
        }
        sweep.append(row)
        print("     %4.1f    %8.1f deg   %8.2f N  %8.4f N*m  %8.1f %%  %8.1f %%"
              % (dth, row["the_total_curl_deg"], row["the_root_tension_n"],
                 row["the_torque_nm"], row["the_m2006_percent"],
                 row["the_m3508_percent"]))
    print()
    print("     *** AND HERE IS WHY dTheta IS NOT A FREE LEVER. ***")
    print("     With the arm's grasp held at %.4f N, lowering dTheta to"
          % 3.8908)
    print("     24 deg cuts the friction's growth, so the root's tension")
    print("     falls and the M2006's load drops to %.1f %% -- BUT the"
          % sweep[0]["the_m2006_percent"])
    print("     total curl becomes %.0f deg, not the paper's 1230 deg."
          % sweep[0]["the_total_curl_deg"])
    print("     The arm no longer packs into the paper's spiral, and the")
    print("     arm's own law has to be re-derived and re-verified.")
    print("     So dTheta buys motor margin with arm shape.")
    print()
    print("     NOTE THE OTHER COLUMN: at dTheta 36 deg the M2006 is at")
    print("     %.1f %% -- WORSE, because more friction means more torque."
          % sweep[-1]["the_m2006_percent"])
    print("     dTheta is not monotone in the motor's favour either way.")
    print()

    data = {
        "the_design_point": {
            "the_total_curl_deg": point["the_total_curl_deg"],
            "the_joint_angle_min_deg": min(point["the_joint_angles_deg"]),
            "the_joint_angle_max_deg": max(point["the_joint_angles_deg"]),
            "the_tip_tension_n": point["the_tip_tension_n"],
            "the_root_tension_n": point["the_root_tension_n"],
            "the_capstan_growth": point["the_capstan_growth"],
            "the_tip_core_radius_mm": point["the_tip_core_radius_mm"],
            "the_root_core_radius_mm": point["the_root_core_radius_mm"],
            "the_tip_bore_diameter_mm": point["the_tip_bore_diameter_mm"],
            "the_worst_stress_mpa": point["the_worst_stress_mpa"],
            "the_stress_margin": point["the_stress_margin"],
            "the_required_torque_nm": point["the_required_torque_nm"],
        },
        "the_motors": reports,
        "the_dtheta_sweep": sweep,
        "the_verdict": {
            "the_m2006_percent": a["the_percent_of_usable"],
            "the_m2006_has_no_margin": a["the_margin"] < 1.05,
            "the_m3508_percent": b["the_percent_of_usable"],
            "the_m3508_margin": b["the_margin"],
            "the_resolution_penalty": (b["the_tension_resolution_n"]
                                       / a["the_tension_resolution_n"]),
            "the_cable_is_not_the_limit": True,
            "the_recommended": "M3508 P19",
            "the_reason": "the M3508 uses 31.2 %% of the motor at the SAME"
                          " design point, so the arm is unchanged and the"
                          " drive has 3.2x of margin",
        },
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("  written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
