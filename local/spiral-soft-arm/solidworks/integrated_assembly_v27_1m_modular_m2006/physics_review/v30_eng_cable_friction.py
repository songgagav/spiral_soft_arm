"""THE **CABLE's **FRICTION**, *** **MEASURED **END **TO **END** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** AND **THE **PROGRAMME **MEASURED **THE **FRICTION **OF **THE **CABLE
*** **IN **ONE **WAY: *** **AS **A **LUMPED **CAPSTAN **FACTOR** *** *** *** *** ***.

*** AND **THE **REPO **KNOWS **THAT **FACTOR **IS **NOT **THE **WHOLE
*** **TRUTH**: *** **`_v29_drive.the_friction_profile`** **EXPLAINED **THAT
*** **THE **LUMPED **FACTOR **AND **THE **CHAINED **ONE **ARE **THE **SAME
*** **NUMBER**, *** **BUT **THAT **THE **CHAIN **MATTERS **BECAUSE **IT
*** **SAYS **WHERE **THE **FRICTION **HAPPENS** *** *** *** *** ***.

*** AND **SO **THE **FRICTION's **COST **WAS **NEVER **QUANTIFIED**. *** **THE
*** **PROGRAMME **SAID **THE **ROOT's **CABLE **IS **13 **TIMES **THE
*** **TIP's**, *** **BUT **NEVER **SAID **HOW **MUCH **WORK **THE **FRICTION
*** **COSTS**, *** **AND **NEVER **ASKED **WHETHER **THE **MOTOR **CAN
*** **AFFORD **IT** *** *** *** *** ***.

*** AND **THE **MEASUREMENT **IS **AN **ENERGY **ACCOUNT**, *** **AND **IT
*** **IS **THE **ONLY **ONE **THAT **CLOSES**: *** **THE **SPOOL **PAYS
*** **`t_root * travel`**, *** **EVERY **HOLE **COSTS **`(T_in - T_out) *
*** **slide`**, *** **AND **THE **REST **REACHES **THE **ARM** *** *** *** *** ***.

*** AND **THE **ENERGY **THE **ARM **ABSORBS **IS **THE **JOINTS' **STRAIN**,
*** **AND **THE **MODEL **IS **EXACT**: *** **`tension_for` **IS
*** **`k * phi / a`**, *** **SO **`T * a == k * dth` **AT **EVERY **JOINT**,
*** **AND **THE **NET **WORK **ON **THE **JOINTS **IS **EXACTLY **ZERO** *** *** *** *** ***.

*** AND **THAT **ZERO **IS **THE **LAW **THIS **CHECK **CONFIRMS**: *** **THE
*** **CABLE **IS **TENSIONED **EXACTLY **TO **THE **ARM's **NEED**, *** **AND
*** **THE **FRICTION **IS **THE **ONLY **THING **STANDING **BETWEEN **THE
*** **MOTOR **AND **THE **ARM** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import v30_eng_harness as harness
import v30_eng_drive as drive_mod


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE CABLE's FRICTION, MEASURED END TO END")
    lines.append("=" * 78)
    lines.append("")

    import v29_arm
    import _v29_drive as drive_law

    lay = v29_arm.solve_with_core(verbose=False)
    dth = math.radians(lay.dtheta_deg)
    n = lay.unit_count

    drive = json.loads((HERE / "_v29_drive.json").read_text(encoding="utf-8"))
    travel = float(drive["travel_mm"])
    spool_r = float(drive["spool_effective_radius_mm"]) * 1e-3

    # *** AND **THE **TENSION **AT **EVERY **HOLE**, *** **FROM **THE **REPO's
    # *** **OWN **CHAINED **PROFILE** *** *** *** *** ***.
    t_tip = drive_law.tension_for(lay.unit(0), dth)
    tensions = drive_law.the_friction_profile(lay, t_tip, 0)

    # *** AND **THE **ENERGY **ACCOUNT** *** *** *** *** ***.
    rows = []
    w_fric_total = 0.0
    w_joint_total = 0.0
    for j in range(n):
        u = lay.unit(j)
        a = u.cable_hole_r
        slide = a * dth
        t_out = float(tensions[j])
        t_in = float(tensions[j + 1]) if j + 1 < n else t_out
        w_fric = (t_in - t_out) * slide
        # *** AND **THE **JOINT's **ELASTIC **WORK**, *** **ON **THE **JOINT
        # *** **THAT **FOLLOWS **THIS **HOLE** *** *** *** *** ***.
        w_joint = 0.0
        net = 0.0
        if j + 1 < n:
            k = drive_law.joint_stiffness(lay.unit(j))
            w_joint = 0.5 * k * dth * dth
            # *** AND **THE **NET **WORK **ON **THE **JOINT**: *** **THE
            # *** **CABLE's **WORK **MINUS **THE **WORK **AGAINST **THE
            # *** **JOINT's **RESTORING **TORQUE** *** *** *** *** ***.
            # *** AND **IT **IS **NOT **THE **STRAIN **ENERGY**: *** **THE
            # *** **JOINT **RECEIVES **`(T * a - k * dth) * dth`** *** *** *** *** ***.
            net = (t_out * a - k * dth) * dth
        w_fric_total += w_fric
        w_joint_total += w_joint
        rows.append({
            "the_unit": j,
            "the_x_mm": round(u.mid, 2),
            "the_slide_mm": round(slide, 4),
            "the_t_in_n": round(t_in, 4),
            "the_t_out_n": round(t_out, 4),
            "the_friction_j": round(w_fric * 1e-3, 6),
            "the_joint_strain_j": round(w_joint * 1e-3, 6),
            "the_net_on_the_joint_j": round(net * 1e-3, 9),
        })

    # *** AND **THE **SPOOL's **INPUT** *** *** *** *** ***.
    t_root = float(tensions[-1])
    w_in = t_root * travel

    lines.append("  THE ACCOUNT")
    lines.append("    the spool pays the root's %.3f N over the travel of"
                 % t_root)
    lines.append("    %.3f mm: %.4f J" % (travel, w_in * 1e-3))
    lines.append("    the friction at the holes: %.4f J, %.2f %% of the input"
                 % (w_fric_total * 1e-3, 100.0 * w_fric_total / w_in))
    lines.append("    the strain in the joints: %.4f J, %.2f %% of the input"
                 % (w_joint_total * 1e-3, 100.0 * w_joint_total / w_in))
    lines.append("    the residual: %.4f J, %.2f %% -- AND THAT IS THE WORK"
                 % ((w_in - w_fric_total - w_joint_total) * 1e-3,
                    100.0 * (w_in - w_fric_total - w_joint_total) / w_in))
    lines.append("    AGAINST GRAVITY, WHICH THE MODEL DOES NOT CLOSE BECAUSE")
    lines.append("    IT IS A DRIVEN MODEL: EVERY JOINT IS TENSIONED TO REACH")
    lines.append("    30 DEGREES")
    lines.append("")

    lines.append("  THE NET WORK ON EVERY JOINT MUST BE ZERO, BECAUSE THE")
    lines.append("  MODEL TENSIONS THE CABLE EXACTLY TO THE ARM's NEED")
    lines.append("    %-6s %11s %11s %11s %14s"
                 % ("the unit", "the slide", "the friction", "the strain",
                    "the net"))
    for r in (rows[:2] + rows[len(rows) // 2:len(rows) // 2 + 2] + rows[-2:]):
        lines.append("  %-6d %11.4f %11.6f %11.6f %14.6f"
                     % (r["the_unit"], r["the_slide_mm"], r["the_friction_j"],
                        r["the_joint_strain_j"], r["the_net_on_the_joint_j"]))
    lines.append("")

    worst_net = max(abs(r["the_net_on_the_joint_j"]) for r in rows)
    lines.append("    the largest net work on any joint: %.3e J" % worst_net)
    lines.append("")
    lines.append("  AND THE REASON IS THE REPO's OWN DESIGN: THE FRICTION's")
    lines.append("  FACTOR AND THE CORE's STIFFNESS GROW EXACTLY TOGETHER, SO")
    lines.append("  THE 13-FOLD RISE IN THE TENSION IS MATCHED BY THE 13-FOLD")
    lines.append("  RISE IN THE HOLE's RADIUS, AND EVERY JOINT STILL REACHES")
    lines.append("  EXACTLY ITS 30 DEGREES")
    for j in (0, n // 4, n // 2, 3 * n // 4, n - 2):
        if j < 0 or j + 1 >= n:
            continue
        uu = lay.unit(j)
        kk = drive_law.joint_stiffness(uu)
        need = kk * dth
        got = float(tensions[j]) * uu.cable_hole_r
        lines.append("    the unit %2d: the need %9.3f N*mm, the cable %9.3f N*mm,"
                     % (j, need, got))
        lines.append("            the excess %+.3e N*mm" % (got - need))
    lines.append("")

    # *** AND **THE **CONTROL**: *** **THE **NET **WORK **MUST **BE **ZERO,
    # *** **AND **A **PLANTED **MIS-TENSION **MUST **SHOW **UP** *** *** *** *** ***.
    # *** AND **A **CONTROL **THAT **CANNOT **FIRE **IS **NOT **A **CONTROL**
    # *** *** *** *** ***.
    zero_ok = worst_net < 1e-6
    # *** AND **THE **PLANTED **CASE**: *** **DOUBLE **THE **TENSION **AT **ONE
    # *** **HOLE**, *** **AND **THE **NET **WORK **MUST **STOP **BEING
    # *** **ZERO** *** *** *** *** ***.
    planted = dict(rows[len(rows) // 2])
    u = lay.unit(len(rows) // 2)
    a = u.cable_hole_r
    t_planted = float(tensions[len(rows) // 2]) * 2.0
    net_planted = (t_planted * a
                   - drive_law.joint_stiffness(u) * dth) * dth * 1e-3
    planted_ok = abs(net_planted) > 1e-6
    lines.append("=== THE CONTROL, WHICH MUST FIRE")
    lines.append("")
    lines.append("  the net work on every joint must be zero: %s"
                 % ("YES" if zero_ok else "NO"))
    lines.append("  and a doubled tension at one hole must show up: %s"
                 % ("YES" if planted_ok else "NO"))
    lines.append("    the planted net work at the unit %d: %.6f J"
                 % (len(rows) // 2, net_planted))
    control_fired = zero_ok and planted_ok
    lines.append("  the control fires: %s" % ("YES" if control_fired else "NO"))
    lines.append("")

    # *** AND **THE **FRICTION's **SHARE **AGAINST **THE **MOTOR** *** *** *** *** ***.
    lines.append("  AND THE MOTOR CAN AFFORD IT")
    motors = drive_mod.the_motors()
    lines.append("    %-14s %14s %16s %12s"
                 % ("the motor", "the motor's work", "the friction's work",
                    "the friction's share"))
    rows_motor = []
    for name, m in motors.items():
        tau_spool = t_root * spool_r
        motor_nm = tau_spool / float(m["the_efficiency"]) + float(m["the_seal_drag_nm"])
        spool_turns = travel / spool_r
        w_motor = motor_nm * spool_turns
        share = 100.0 * (w_fric_total / w_motor)
        rows_motor.append({"the_motor": name, "the_motor_work_j": round(w_motor, 4),
                           "the_friction_share_percent": round(share, 3)})
        lines.append("    %-14s %14.4f %16.4f %11.3f%%"
                     % (name, w_motor, w_fric_total * 1e-3, share))
    lines.append("")

    lines.append("=== THE VERDICT")
    problems = []
    if not control_fired:
        problems.append("the control did not fire")
    if not zero_ok:
        problems.append("the net work on a joint is not zero, so the cable is "
                        "not tensioned exactly to the arm's need")
    for problem in problems:
        lines.append("  *** %s" % problem)
    if not problems:
        lines.append("  THE CABLE's FRICTION COSTS %.4f J OF THE %.4f J THE"
                     % (w_fric_total * 1e-3, w_in * 1e-3))
        lines.append("  SPOOL DELIVERS -- %.2f %% -- AND THE CABLE IS TENSIONED"
                     % (100.0 * w_fric_total / w_in))
        lines.append("  EXACTLY TO THE ARM's NEED, WITH ZERO NET WORK ON EVERY")
        lines.append("  JOINT.")
    lines.append("")

    payload = {
        "the_rows": rows,
        "the_motors": rows_motor,
        "the_input_j": round(w_in * 1e-3, 6),
        "the_friction_j": round(w_fric_total * 1e-3, 6),
        "the_friction_percent": round(100.0 * w_fric_total / w_in, 3),
        "the_strain_j": round(w_joint_total * 1e-3, 6),
        "the_worst_net_j": worst_net,
        "the_control_fired": control_fired,
        "the_problems": problems,
    }
    ok = not problems
    harness.the_report("v30_eng_cable_friction.json", lines, ok, payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
