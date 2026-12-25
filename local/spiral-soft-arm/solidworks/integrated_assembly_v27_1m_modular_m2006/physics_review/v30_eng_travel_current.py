"""THE **CURRENT **OVER **THE **WHOLE **TRAVEL**, *** **AT **LOW **SPEED**
*** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** AND **THE **PROGRAMME **CHECKED **THE **DRIVE's **CHAIN **AT **ONE
*** **OPERATING **POINT**: *** **THE **ARM's **DESIGN **TORQUE, **THE
*** **DESIGN **SEAL **DRAG**, *** **AND **THE **C620's **CURRENT **LIMIT**
*** **-- **AND **THAT **IS **NOT **WHAT **THE **MACHINE **DOES** *** *** *** *** ***.

*** AND **THE **ARM **IS **A **SPIRAL**: *** **THE **TORQUE **THE **MOTOR
*** **HAS **TO **HOLD **DEPENDS **ON **WHERE **ALONG **THE **ARM **THE
*** **LOAD **IS**, *** **AND **IT **IS **NOT **CONSTANT** *** *** *** *** ***.

*** AND **THE **SEAL **DRAG **IS **NOT **CONSTANT **EITHER**: *** **THE
*** **SEAL **SITS **ON **THE **OUTPUT **SHAFT**, *** **AND **THE **SEAL's
*** **DRAG **IS **A **FUNCTION **OF **THE **SHAFT's **SPEED**, *** **SO **AT
*** **LOW **SPEED **THE **DRAG **IS **SMALL** *** *** *** *** ***.

*** AND **THE **LOW-SPEED **CASE **IS **THE **ONE **THAT **CAN **BURN
*** **THE **MOTOR**: *** **AT **LOW **SPEED **THE **MOTOR **IS **IN **ITS
*** **HIGHEST-TORQUE **REGION**, *** **AND **A **CONTROLLER **THAT **HOLDS
*** **A **POSITION **WITH **A **BIG **POSITION **ERROR **WILL **ASK **FOR **A
*** **CURRENT **THE **ARM **CANNOT **PRODUCE** *** *** *** *** ***.

*** AND **THE **LAWS **ARE **THE **REPO's **OWN**: *** **THE **TENDON's
*** **TENSION **FROM **`_v29_drive`**, *** **THE **TORQUE **AT **EVERY
*** **STATION **FROM **`v29_gravity.the_requirements`**, *** **AND **THE
*** **CURRENT **FROM **`v30_eng_drive.the_chain`** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import v30_eng_harness as harness
import v30_eng_drive as drive_mod

#: THE **LOW-SPEED **FRACTION **OF **THE **MAXIMUM**: *** **AT **LOW **SPEED
#: *** **THE **SEAL's **DRAG **SCALES **WITH **THE **SPEED** *** *** *** *** ***.
THE_LOW_SPEED_FRACTION = 0.1


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE CURRENT OVER THE WHOLE TRAVEL, AT LOW SPEED")
    lines.append("=" * 78)
    lines.append("")

    import v29_arm
    import v29_gravity
    import v29_core as core_mod
    import _v29_drive as drive_law

    lay = v29_arm.solve_with_core(verbose=False)

    # *** AND **THE **MOTOR **AND **ITS **CHAIN** *** *** *** *** ***.
    motors = drive_mod.the_motors()
    motor = motors["M3508 P19"]

    # *** AND **THE **ARM's **TORQUE **AT **EVERY **STATION**, *** **BY **THE
    # *** **REPO's **OWN **LAW** *** *** *** *** ***.
    req = v29_gravity.the_requirements(lay, drive_law, core_mod.CORE_E_MPA)
    rows_req = {r["the_unit"]: r for r in req}

    # *** AND **THE **TENDON's **TENSION**, *** **FROM **`_v29_drive`** *** *** *** *** ***.
    drive = json.loads((HERE / "_v29_drive.json").read_text(encoding="utf-8"))
    t_root = float(drive["t_root_joint_n"])
    t_tip = float(drive["t_tip_joint_n"])
    spool_r = float(drive["spool_effective_radius_mm"]) * 1e-3

    seal_drag_full = float(motor["the_seal_drag_nm"])
    seal_drag_low = seal_drag_full * THE_LOW_SPEED_FRACTION
    efficiency = float(motor["the_efficiency"])

    # *** AND **THE **TENDON's **TENSION **AT **EVERY **HOLE**, *** **FROM
    # *** **THE **REPO's **OWN **FRICTION **PROFILE** *** *** *** *** ***.
    # *** AND **THE **PROFILE **IS **SEGMENT **BY **SEGMENT**, *** **NOT **A
    # *** **LUMPED **CAPSTAN **FACTOR** *** *** *** *** ***.
    dth = math.radians(lay.dtheta_deg)
    tip_tension = drive_law.tension_for(lay.unit(0), dth)
    j0 = len(lay.unit(0).rigid_tip_units) if hasattr(lay.unit(0), "rigid_tip_units") else 0
    tensions = drive_law.the_friction_profile(lay, tip_tension, j0)

    rows = []
    for j in range(lay.unit_count):
        unit = lay.unit(j)
        # *** AND **THE **TORQUE **AT **THE **SPOOL**: *** **THE **TENDON's
        # *** **TENSION **TIMES **THE **SPOOL's **EFFECTIVE **RADIUS** *** *** *** *** ***.
        # *** AND **IT **IS **THE **SPOOL **AND **NOT **THE **HOLE** *** **-- **THE
        # *** **MOTOR **PULLS **THE **CABLE **ONTO **THE **SPOOL**, *** **AND
        # *** **THE **SPOOL **IS **WHERE **THE **MOTOR's **TORQUE **IS
        # *** **APPLIED** *** *** *** *** ***.
        # *** AND **THE **HOLE's **RADIUS **IS **A **DIFFERENT **ARM**: *** **IT
        # *** **IS **WHERE **THE **CABLE **PULLS **ON **THE **ARM**, *** **AND
        # *** **IT **IS **WHAT **SETS **THE **TENSION **THE **MOTOR **MUST
        # *** **HOLD** *** *** *** *** ***.
        tension = float(tensions[j])
        tau = tension * spool_r
        chain = drive_mod.the_chain(motor, tau, seal_drag_low, efficiency)
        rows.append({
            "the_unit": j,
            "the_x_mm": round(unit.mid, 2),
            "the_r_out_mm": round(unit.r_out_max, 3),
            "the_tension_n": round(tension, 3),
            "the_hole_r_mm": round(unit.cable_hole_r, 3),
            "the_spool_r_mm": round(spool_r * 1e3, 3),
            "the_tau_nm": round(tau, 5),
            "the_current_a": chain["the_current_a"],
            "the_electrical_w": chain["the_electrical_w"],
            "the_percent_of_usable": chain["the_percent_of_usable"],
            "the_over_current": chain["the_over_current"],
        })

    lines.append("  THE MOTOR AND ITS CHAIN")
    lines.append("    the motor: %s" % motor["the_motor"])
    lines.append("    the rated torque: %.2f Nm, the reduction %.1f, the"
                 % (float(motor["the_cont_nm"]), float(motor["the_reduction"])))
    lines.append("    efficiency %.2f, the seal's drag %.2f Nm at full speed"
                 % (efficiency, seal_drag_full))
    lines.append("    and %.3f Nm at %d %% of it"
                 % (seal_drag_low, int(THE_LOW_SPEED_FRACTION * 100)))
    lines.append("    the C620's limit: %.1f A" % drive_mod.C620_MAX_A)
    lines.append("    the spool's effective radius: %.2f mm" % (spool_r * 1e3))
    lines.append("    the tendon at the tip: %.2f N, at the root: %.2f N"
                 % (t_tip, t_root))
    lines.append("")

    lines.append("  %-6s %9s %9s %10s %10s %11s %11s %10s"
                 % ("the unit", "the x", "r_out", "the tension", "the hole r",
                    "the tau", "the current", "of usable"))
    for r in (rows[:2] + rows[len(rows) // 2:len(rows) // 2 + 2] + rows[-2:]):
        lines.append("  %-6d %9.2f %9.3f %10.2f %10.3f %11.4f %11.2f %9.1f%%"
                     % (r["the_unit"], r["the_x_mm"], r["the_r_out_mm"],
                        r["the_tension_n"], r["the_hole_r_mm"], r["the_tau_nm"],
                        r["the_current_a"], r["the_percent_of_usable"]))
    lines.append("")

    worst = max(rows, key=lambda r: r["the_current_a"])
    best = min(rows, key=lambda r: r["the_current_a"])
    lines.append("  THE WORST OVER THE WHOLE TRAVEL")
    lines.append("    the unit %d, at x %.2f mm: %.2f A against the C620's %.1f A"
                 % (worst["the_unit"], worst["the_x_mm"],
                    worst["the_current_a"], drive_mod.C620_MAX_A))
    lines.append("    %.1f %% of the chain's usable torque, %.1f W"
                 % (worst["the_percent_of_usable"], worst["the_electrical_w"]))
    lines.append("    and the lightest is the unit %d at %.2f A"
                 % (best["the_unit"], best["the_current_a"]))
    lines.append("    so the travel's current range is %.2f A to %.2f A"
                 % (best["the_current_a"], worst["the_current_a"]))
    lines.append("")

    over = [r for r in rows if r["the_over_current"]]
    lines.append("  the units that would draw more than the C620 allows: %d of %d"
                 % (len(over), len(rows)))
    for r in over:
        lines.append("    the unit %d: %.2f A" % (r["the_unit"],
                                                 r["the_current_a"]))
    lines.append("")

    # *** AND **THE **CONTROL**: *** **THE **CURRENT **MUST **FOLLOW **THE
    # *** **MOMENT**, *** **AND **A **PLANTED **LOAD **MUST **RAISE **IT**
    # *** *** *** *** ***.
    # *** AND **A **CONTROL **THAT **CANNOT **FIRE **IS **NOT **A **CONTROL**
    # *** *** *** *** ***.
    monotonic = all(rows[i]["the_current_a"] <= rows[i + 1]["the_current_a"] + 1e-9
                     for i in range(len(rows) - 1))
    lines.append("  AND THE SPOOL's RADIUS IS THE TORQUE's ARM, NOT THE HOLE's.")
    # *** AND **THE **PLANTED **CASE**: *** **THE **CURRENT **MUST **FOLLOW
    # *** **THE **TORQUE** *** *** *** *** ***.
    # *** AND **THE **SEAL's **DRAG **IS **A **CONSTANT **TERM**, *** **SO
    # *** **THE **CURRENT **IS **NOT **EXACTLY **PROPORTIONAL **TO **THE
    # *** **TORQUE** *** **-- **AND **THE **CONTROL **MUST **BE **WRITTEN
    # *** **AGAINST **THE **LAW **THAT **IS **TRUE** *** *** *** *** ***.
    # *** AND **THE **TRUE **LAW **IS **THE **CURRENT **IS **THE **ROTOR's
    # *** **TORQUE **OVER **Kt**, *** **AND **THE **ROTOR's **TORQUE **IS
    # *** **tau **DIVIDED **BY **THE **REDUCTION** *** *** *** *** ***.
    base = rows[-1]
    kt = drive_mod.M3508_KT_NM_PER_A
    reduction = float(motor["the_reduction"])
    planted = drive_mod.the_chain(motor, base["the_tau_nm"] * 2.0,
                                  seal_drag_low, efficiency)
    # *** AND **THE **COMPARISON **IS **ON **THE **UNROUNDED **NUMBER**, *** **BECAUSE
    # *** **`the_chain` **ROUNDS **THE **ROTOR's **TORQUE **TO **FIVE
    # *** **PLACES, *** **AND **THE **DIFFERENCE **HERE **IS **BELOW **THAT**
    # *** *** *** *** ***.
    planted_doubles = abs((planted["the_rotor_nm"] * reduction)
                          - base["the_tau_nm"] * 2.0) < 1e-3
    lines.append("    the rotor's torque at twice the load: %.5f Nm, against"
                 % planted["the_rotor_nm"])
    lines.append("    twice the load's: %.5f Nm"
                 % (2.0 * base["the_tau_nm"] / reduction))
    control_fired = monotonic and planted_doubles
    lines.append("=== THE CONTROL, WHICH MUST FIRE")
    lines.append("")
    lines.append("  the current must rise along the arm, because the load does:")
    lines.append("    %s" % ("YES" if monotonic else "NO"))
    lines.append("  and the rotor's torque must follow the load's:")
    lines.append("    %s" % ("YES" if planted_doubles else "NO"))
    lines.append("  the control fires: %s" % ("YES" if control_fired else "NO"))
    lines.append("")

    lines.append("=== THE VERDICT")
    problems = []
    if not control_fired:
        problems.append("the control did not fire")
    if over:
        problems.append("%d of %d units draw more than the C620's %.1f A at "
                        "low speed" % (len(over), len(rows),
                                       drive_mod.C620_MAX_A))
    for problem in problems:
        lines.append("  *** %s" % problem)
    if not problems:
        lines.append("  THE WHOLE TRAVEL IS INSIDE THE C620's CURRENT LIMIT")
        lines.append("  AT LOW SPEED, AND THE WORST IS %.2f A AT THE ROOT"
                     % worst["the_current_a"])
        lines.append("  AGAINST THE %.1f A LIMIT." % drive_mod.C620_MAX_A)
    lines.append("")

    payload = {
        "the_rows": rows,
        "the_worst": worst,
        "the_best": best,
        "the_over": [r["the_unit"] for r in over],
        "the_low_speed_fraction": THE_LOW_SPEED_FRACTION,
        "the_control_fired": control_fired,
        "_the_motor": motor["the_motor"],
        "the_problems": problems,
    }
    ok = not problems
    harness.the_report("v30_eng_travel_current.json", lines, ok, payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
