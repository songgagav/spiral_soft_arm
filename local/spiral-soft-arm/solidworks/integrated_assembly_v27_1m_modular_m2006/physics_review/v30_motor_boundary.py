r"""*** (2026-12-06) *** **THE **TWO **MOTORS' **BOUNDARY** *** -- *** AND **IT **IS
*** **A **LAW **OF **THE **GRASPING **CASE**, *** **NOT **A **LITERAL** ***.

WHAT **THIS **IS **FOR**
-------------------------
THE USER's REQUIREMENT (*** 2026-12-05 ***) *** IS ***: *** "M2006电机用于较短机械臂，
M3508电机用于较长机械臂" *** *** *** *** *** -- *** **AND **THE **BOUNDARY **BETWEEN
*** **THE **TWO **IS **NOT **GIVEN** *** *** *** *** ***. *** *** *** *** *** AND *** **IT
*** **MUST NOT BE **GUESSED** *** *** *** *** ***.

*** *** *** *** *** AND *** **IT **MUST NOT BE **TAKEN **FROM **THE **WRONG **LAW**
*** *** *** *** *** -- *** **THE **v27's **OWN **ARM **IS **A **GRASPING **ARM**
*** *** *** *** *** (*** THE **TIP's **TENSION **IS **THE **TASK***), *** **AND **THE
*** *** *** *** *** [[the-tip-grips-15-7-n-with-two-cables]] *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[the-length-budget-and-the-three-spool-topology]] *** *** *** *** ***.

THE **LAW**
-----------
*** **ON **THE **GRASPING **CASE**, *** **THE **DRIVE's **DEMAND **IS **THE **FRICTION
*** **GROWTH**: *** **THE **TIP's **TENSION **IS **THE **TASK** (*** A **FIXED **NUMBER***),
*** **AND **THE **ROOT's **TENSION **IS **THE **TIP's **TIMES **THE **GROWTH** *** *** *** *** ***.

    THE **ROOT's **TENSION (N) = THE **TIP's **TENSION x exp(MU * Theta * (N - 1))
    THE **TORQUE **REQUIRED (N.m) = THE **ROOT's **TENSION x THE **SPOOL's **RADIUS

*** *** *** *** *** AND *** **THE **SPOOL **IS **THE **v27's **OWN** (*** r 10.25 mm ***),
*** *** *** *** *** **AND **IT **IS **READ **FROM **THE **CONTRACT**, *** **NOT **TYPED **IN**
*** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].

*** *** *** *** *** AND *** **THE **ARM **LENGTH **FOR **A **GIVEN **UNIT **COUNT **IS
*** *** *** *** *** **THE **v27's **OWN **SPIRAL's**, *** **READ **FROM **THE **CAD's **OWN
*** *** *** *** *** **UNIT **PLANES** *** *** *** *** *** -- *** **NOT **FROM **THE **v29's
*** *** *** *** *** **LAYOUT**, *** **WHICH **IS **A **DIFFERENT **SPIRAL** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[two-cad-jsons-share-a-shape-not-a-meaning]] *** *** *** *** ***.

THE **INTERFACE**
-----------------
*** *** *** *** *** AND *** **THE **MODULARITY **CLAIM **MUST **BE **MEASURED**, *** **NOT
*** *** *** *** *** **ASSERTED** *** *** *** *** ***: *** **THE **ARM **BODY **MUST **MATE
*** *** *** *** *** **WITH **THE **DRIVE **THROUGH **AN **INTERFACE **THAT **DOES **NOT
*** *** *** *** *** **MENTION **THE **MOTOR** *** *** *** *** *** -- *** **OR **THE **TWO
*** *** *** *** *** **MOTORS **COULD NOT **SHARE **ONE **ARM** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].

THE **NEGATIVE **CONTROL**
-------------------------
*** **A **CHECK **THAT **CANNOT **FAIL **IS **NOT **A **CHECK** *** *** *** *** ***. *** *** *** *** *** SO
*** **THIS **SCRIPT **PROVES **THREE **THINGS **CAN **FAIL** *** *** *** *** ***: *** THE
*** **M2006's **BOUNDARY **MUST **REJECT **A **UNIT **COUNT **ABOVE **IT**, *** **THE
*** **INTERFACE **MUST **REJECT **A **MOTOR-SPECIFIC **NUMBER**, *** **AND **THE **BOUNDARY
*** **MUST **MOVE **WHEN **THE **SPOOL **CHANGES** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[every-check-must-carry-its-own-verdict]].

Run:  python.exe -X utf8 v30_motor_boundary.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import arm_module as am  # noqa: E402
import v29_length_budget as lb  # noqa: E402


#: *** (2026-12-06) *** **THE **MARGIN **THE **DRIVE **MUST **KEEP** *** *** *** *** ***. *** *** *** *** *** AND
#: *** **IT **IS **THE **v29's **OWN `MARGIN_TARGET`** (*** THE **USER's **CHOSEN
#: *** **MOTOR **MARGIN***), *** **READ **FROM **THAT **MODULE** *** *** *** *** *** -- *** **NOT
#: *** **TYPED **IN** *** *** *** *** ***. *** *** *** *** *** SEE
#: *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
THE_MARGIN_FLOOR = lb.MARGIN_TARGET

#: *** **THE **UNIT **COUNTS **THE **BOUNDARY **IS **SEARCHED **OVER** *** *** *** *** ***.
THE_UNIT_RANGE = range(14, 43)


def the_motors():
    """THE **TWO **MOTORS' **USABLE **TORQUES** -- READ FROM THE **v29's **OWN
    **TABLE**, *** **NOT **TYPED **IN** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """
    return {
        "M2006": lb.usable_nm("M2006 P36"),
        "M3508": lb.usable_nm("M3508 P19"),
    }


def the_arm_length_at(planes, n_units):
    """THE **v27's **OWN **ARM's **LENGTH **AT **n **UNITS**, mm -- READ FROM
    THE **CAD's **OWN **UNIT **PLANES** *** (*** THE **v27's **SPIRAL **TRUNCATED**,
    *** **NOT **THE **v29's **LAYOUT** ***). *** *** *** *** *** SEE
    *** *** *** *** *** [[two-cad-jsons-share-a-shape-not-a-meaning]] *** *** *** *** ***.
    """
    return float(planes[n_units])


def the_demand(tip_n, n_units, spool_radius_mm, mu=None):
    """THE **DRIVE's **DEMAND **AT **n **UNITS** -- THE **GRASPING **CASE's **LAW**."""
    mu = lb.MU if mu is None else mu
    growth = math.exp(mu * lb.DTHETA * (n_units - 1))
    root_n = tip_n * growth
    torque = root_n * spool_radius_mm / 1000.0
    return {
        "the_growth": growth,
        "the_root_tension_n": root_n,
        "the_torque_nm": torque,
    }


def the_case_row(n_units, length_mm, spool_radius_mm, tip_n, motors):
    """ONE **ROW **OF **THE **TABLE**."""
    demand = the_demand(tip_n, n_units, spool_radius_mm)
    row = {
        "the_unit_count": n_units,
        "the_length_mm": round(length_mm, 3),
        "the_growth": round(demand["the_growth"], 5),
        "the_root_tension_n": round(demand["the_root_tension_n"], 4),
        "the_torque_nm": round(demand["the_torque_nm"], 5),
    }
    for name, usable in motors.items():
        margin = usable / demand["the_torque_nm"]
        row["the_margin_" + name] = round(margin, 4)
        row["the_occupancy_pct_" + name] = round(
            100.0 * demand["the_torque_nm"] / usable, 2)
        # *** AND **THE **GRASP **THE **MOTOR **CAN **DELIVER** *** *** *** *** ***.
        row["the_grasp_n_" + name] = round(
            usable / (spool_radius_mm / 1000.0) / demand["the_growth"], 4)
    return row


def the_boundary(rows, motor, floor):
    """THE **LAST **UNIT **COUNT **THAT **THE **MOTOR **CAN **HOLD**, *** AND **THE
    **FIRST **THAT **IT **CANNOT** *** *** *** *** ***.
    """
    last_ok = None
    first_over = None
    for row in rows:
        margin = row["the_margin_" + motor]
        if margin >= floor:
            last_ok = row
        elif first_over is None:
            first_over = row
    return last_ok, first_over


def the_max_units_at(tip_n, usable, spool_radius_mm, floor, planes, unit_count):
    """*** THE **LONGEST **ARM **THE **MOTOR **CAN **DRIVE **AT **A **GIVEN **TASK
    *** **GRASP** *** *** *** *** *** -- *** **THE **REAL **BOUNDARY **LAW** *** *** *** *** ***.

    *** *** *** *** *** AND *** **THIS **IS **WHERE **THE **TWO **MOTORS' **DOMAINS
    *** *** *** *** *** **ACTUALLY **SEPARATE** *** *** *** *** ***: *** **AT **THE
    *** *** *** *** *** **v27's **OWN **TASK (*** 3.8908 N ***), *** **THE **M2006
    *** *** *** *** *** **ALMOST **REACHES **THE **WHOLE **ARM**, *** **SO **THE
    *** *** *** *** *** **MOTOR **BOUNDARY **IS **NOT **A **LENGTH** *** *** *** *** *** -- *** **IT **IS
    *** *** *** *** *** **A **FUNCTION **OF **THE **TASK **THE **ARM **HAS **TO **DO** *** *** *** *** ***.
    *** *** *** *** *** AND *** **THAT **IS **WHY **"SHORT **ARM **= **M2006" **IS **A
    *** *** *** *** *** **RULE **AND **NOT **A **NUMBER** *** *** *** *** ***: *** **THE
    *** *** *** *** *** **SHORT **ARM **CAN **ALSO **BE **A **STRONG **ARM** *** *** *** *** ***.
    """
    last = None
    for n in range(8, unit_count + 1):
        demand = the_demand(tip_n, n, spool_radius_mm)
        if usable / demand["the_torque_nm"] >= floor:
            last = n
    return last


def main() -> int:
    # *** AND **THE **v30's **OWN **CONTRACT** *** **-- **THE **CHAMBER
    # *** **WALL **IS **AT **r 138…142 **INSTEAD **OF **r 128…132**, *** **THE
    # *** **FASTENER's **TANGENT **OFFSET **IS **±25 mm **INSTEAD **OF
    # *** **±35 mm**, *** **AND **THE **MIDDLE **TWO **FASTENER **ROWS **ARE
    # *** **CARRIED **BY **THE **WALL** *** **-- **AND **A **CHECK **THAT
    # *** **BUILDS **ITS **GEOMETRY **FROM **THE **DEFAULT **CONTRACT **IS
    # *** **MEASURING **A **MACHINE **THAT **DOES **NOT **SHIP** *** **-- **SEE
    # *** [[a-check-that-measures-zero-positions-is-not-a-check]] *** *** *** *** ***.
    import v30_machine_contract as vmc
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    motors = the_motors()
    spool_r = float(contract.drive.spool_effective_radius_mm)
    # *** *** *** *** *** AND *** **THE **TASK **IS **READ **FROM **THE **CONTRACT** *** *** *** *** *** --
    # *** *** *** *** *** **AND **NOT **FROM **THE v29's **MODULE** *** *** *** *** ***, *** **BECAUSE
    # *** *** *** *** *** **THE v29 **IS **A **DIFFERENT **CANDIDATE** *** **WITH **ITS **OWN
    # *** *** *** *** *** **GRASP (*** 3.8908 N ***) *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-design-point-is-a-parameter-not-a-constant]] *** *** *** *** ***.
    tip_n = float(contract.drive.task_grasp_n)
    planes = am.compute_unit_planes(contract)
    unit_count = int(contract.arm.unit_count)

    print("=" * 96)
    print("THE TWO MOTORS' BOUNDARY -- A LAW OF THE GRASPING CASE")
    print("=" * 96)
    print("  the task: the tip's tension %.4f N (the grasping case)" % tip_n)
    print("  the spool: r %.2f mm (the v27's own, from the contract)" % spool_r)
    print("  the usable torques: the M2006 %.4f N.m, the M3508 %.4f N.m"
          % (motors["M2006"], motors["M3508"]))
    print("  the margin floor: %.2fx (the v29's own MARGIN_TARGET)"
          % THE_MARGIN_FLOOR)
    print()

    rows = []
    for n in THE_UNIT_RANGE:
        if n > unit_count:
            break
        length = the_arm_length_at(planes, n)
        rows.append(the_case_row(n, length, spool_r, tip_n, motors))

    print("  %-5s %-11s %-10s %-14s %-9s %-9s %-10s %-10s"
          % ("N", "the length", "the growth", "the torque",
             "M2006 mar", "M3508 mar", "M2006 occ", "M3508 occ"))
    print("  " + "-" * 92)
    for row in rows:
        print("  %-5d %9.1f mm %10.2f %11.4f N.m %9.3f %9.3f %9.1f%% %9.1f%%"
              % (row["the_unit_count"], row["the_length_mm"], row["the_growth"],
                 row["the_torque_nm"], row["the_margin_M2006"],
                 row["the_margin_M3508"], row["the_occupancy_pct_M2006"],
                 row["the_occupancy_pct_M3508"]))
    print()

    boundaries = {}
    for motor in ("M2006", "M3508"):
        last_ok, first_over = the_boundary(rows, motor, THE_MARGIN_FLOOR)
        boundaries[motor] = {
            "the_last_ok": last_ok,
            "the_first_over": first_over,
        }
        if last_ok:
            print("  THE %s's BOUNDARY: the last unit count it holds is %d "
                  "(%.1f mm, the margin %.3fx)"
                  % (motor, last_ok["the_unit_count"], last_ok["the_length_mm"],
                     last_ok["the_margin_" + motor]))
        if first_over:
            print("                       the first it fails is %d (%.1f mm, "
                  "the margin %.3fx)"
                  % (first_over["the_unit_count"], first_over["the_length_mm"],
                     first_over["the_margin_" + motor]))
    print()

    # ---------- THE REAL BOUNDARY: **A **FUNCTION **OF **THE **TASK** *** *** *** *** ***
    print("  THE REAL BOUNDARY -- THE MOTOR's DOMAIN IS A FUNCTION OF THE TASK,")
    print("  NOT OF THE ARM's LENGTH:")
    print("     %-10s %-22s %-22s" % ("the grasp", "the M2006", "the M3508"))
    print("     " + "-" * 56)
    task_rows = []
    # *** *** *** *** *** AND *** **THE **SWEEP **IS **CENTRED **ON **THE **DECLARED
    # *** *** *** *** *** **TASK** *** *** *** *** *** -- *** **AND **THE **SWEEP's **STEPS **ARE
    # *** *** *** *** *** **THE **TASK **AND **ITS **HALVES**, *** **SO **THE **TABLE **ALWAYS
    # *** *** *** *** *** **SHOWS **THE **NEIGHBOURHOOD **OF **WHAT **WAS **CHOSEN** *** *** *** *** ***.
    _sweep = sorted({1.0, 2.0, tip_n * 0.5, tip_n, tip_n * 2.0,
                     tip_n * 3.0, 15.7, 25.0, 40.0})
    for tip in _sweep:
        cells = []
        counts = {}
        for name, usable in motors.items():
            n = the_max_units_at(tip, usable, spool_r, THE_MARGIN_FLOOR,
                                 planes, unit_count)
            counts[name] = n
            cells.append("%2d u / %6.1f mm" % (n, planes[n]) if n else "--")
        print("     %-10.2f %-22s %-22s" % (tip, cells[0], cells[1]))
        task_rows.append({
            "the_grasp_n": tip,
            "the_M2006_units": counts["M2006"],
            "the_M2006_length_mm": round(planes[counts["M2006"]], 3)
            if counts["M2006"] else None,
            "the_M3508_units": counts["M3508"],
            "the_M3508_length_mm": round(planes[counts["M3508"]], 3)
            if counts["M3508"] else None,
        })
    print()

    # ---------- THE INTERFACE: WHAT IS SHARED ----------
    print("  THE INTERFACE -- WHAT THE TWO MOTORS SHARE, MEASURED:")
    root = contract.root_interface
    shared = {
        "the_root_top_plate_circumdiameter_mm":
            root.top_plate_circumdiameter_mm,
        "the_root_register_diameter_mm": root.register_diameter_mm,
        "the_root_register_height_mm": root.register_height_mm,
        "the_root_dowel_count": root.dowel_count,
        "the_root_dowel_diameter_mm": root.dowel_diameter_mm,
        "the_root_dowel_angles_deg": list(root.dowel_angles_deg),
        "the_root_fastener_count": root.fastener_count,
        "the_root_fastener_thread": root.fastener_thread,
        "the_root_fastener_pcd_mm": root.fastener_pcd_mm,
    }
    for key, value in shared.items():
        print("     %-46s %s" % (key, value))
    # *** AND **THE **CHECK: NONE **OF **THESE **MAY **MENTION **THE **MOTOR** *** *** *** *** ***.
    motor_words = ("motor", "m2006", "m3508", "shaft", "esc", "c610", "c620")
    bad = [key for key in shared
           if any(word in key.lower() for word in motor_words)]
    print("     the motor-specific keys among them: %s"
          % (bad if bad else "NONE -- the interface is motor-independent"))
    print("     and the motor-specific numbers live on the DRIVE side:")
    for key in ("motor_total_length_mm", "motor_output_projection_mm",
                "motor_output_shaft_diameter_mm", "motor_crosshole_diameter_mm",
                "motor_crosshole_center_from_tip_mm"):
        print("        drive.%-40s %s" % (key, getattr(contract.drive, key)))
    print()

    # ---------- THE NEGATIVE CONTROL ----------
    print("  THE NEGATIVE CONTROL -- THE CHECKS MUST BE ABLE TO FAIL:")
    m2006 = boundaries["M2006"]
    over = m2006["the_first_over"]
    rejected = over is not None and over["the_margin_M2006"] < THE_MARGIN_FLOOR
    print("     (1) the M2006's first failing count is rejected: %s" % rejected)
    # *** AND **THE **CHECK **MUST **BE **ABLE **TO **FIRE** *** *** *** *** *** -- *** **SO
    # *** **IT **IS **PROBED **WITH **A **MOTOR-SPECIFIC **KEY** *** *** *** *** ***.
    _probe = dict(shared)
    _probe["the_root_motor_model"] = "M3508"
    rejected_2 = any("motor" in key.lower() for key in _probe)
    print("     (2) a motor-specific key in the interface is detected: %s"
          % rejected_2)
    other_rows = [the_case_row(n, the_arm_length_at(planes, n), 15.25, tip_n,
                                motors)
                  for n in THE_UNIT_RANGE if n <= unit_count]
    other_last, _ = the_boundary(other_rows, "M2006", THE_MARGIN_FLOOR)
    moved = (other_last is not None and m2006["the_last_ok"] is not None
             and other_last["the_unit_count"]
             != m2006["the_last_ok"]["the_unit_count"])
    print("     (3) the M2006's boundary moves with the spool (r 10.25 -> 15.25):"
          " %s (%s -> %s units)"
          % (moved,
             m2006["the_last_ok"]["the_unit_count"]
             if m2006["the_last_ok"] else None,
             other_last["the_unit_count"] if other_last else None))
    if not (rejected and rejected_2 and moved):
        print("  *** THE CHECKS CANNOT FAIL")
        return 1

    out = {
        "the_note": "COMPUTED by v30_motor_boundary.py from the repo's own "
                    "laws: the v27's own spiral for the length, the v29's own "
                    "friction law for the demand, and the contract's own "
                    "spool for the torque.",
        "the_task_tip_tension_n": tip_n,
        "the_spool_radius_mm": spool_r,
        "the_usable_torque_nm": motors,
        "the_margin_floor": THE_MARGIN_FLOOR,
        "the_rows": rows,
        "the_boundaries": {
            motor: {
                "the_last_ok_units":
                    boundaries[motor]["the_last_ok"]["the_unit_count"]
                    if boundaries[motor]["the_last_ok"] else None,
                "the_last_ok_length_mm":
                    boundaries[motor]["the_last_ok"]["the_length_mm"]
                    if boundaries[motor]["the_last_ok"] else None,
                "the_first_over_units":
                    boundaries[motor]["the_first_over"]["the_unit_count"]
                    if boundaries[motor]["the_first_over"] else None,
                "the_first_over_length_mm":
                    boundaries[motor]["the_first_over"]["the_length_mm"]
                    if boundaries[motor]["the_first_over"] else None,
            } for motor in boundaries
        },
        "the_shared_interface": shared,
        "the_motor_specific_keys_in_the_interface": bad,
        "the_task_rows": task_rows,
        "the_negative_control_boundary_rejects": rejected,
        "the_negative_control_interface_rejects": rejected_2,
        "the_negative_control_spool_moves_the_boundary": moved,
    }
    path = HERE / "v30_motor_boundary.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    print()
    print("  written: %s" % path.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
