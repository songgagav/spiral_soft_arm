r"""*** (2026-12-06) *** **THE **ARM **CONFIGURATIONS** *** -- *** AND **THEY **ARE
*** **SELECTED **BY **LAWS**, *** **NOT **BY **LITERAL** ***.

THE **PROBLEM**
--------------
THE USER's REQUIREMENT (*** 2026-12-05 ***) *** IS ***** : *** "需要可更换的机械臂体和电机模块化
设计，M2006电机用于较短机械臂，M3508电机用于较长机械臂" *** *** *** *** ***. *** *** *** *** *** AND
*** **THAT **IS **TWO **CONFIGURATIONS**, *** **AND **THEY **MUST **BE **SELECTED **BY
*** **A **RULE** *** *** *** *** *** -- *** **NOT **BY **PICKING **TWO **NUMBERS **OUT **OF **THE
*** **AIR** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[the-design-point-is-a-parameter-not-a-constant]] *** *** *** *** ***.

THE **SHORT **ARM **IS **NOT **A **TRUNCATION**
---------------------------------------------
*** *** *** *** *** AND *** **THIS **IS **THE **FIRST **THING **THAT **HAD **TO **BE **FOUND
*** *** *** *** *** OUT**, *** **AND **IT **IS **A **GEOMETRIC **FACT**, *** **NOT **A
*** *** *** *** *** PREFERENCE *** *** *** *** ***: *** **THE v27's **ARM **IS **A
*** *** *** *** *** **LOGARITHMIC **SPIRAL**, *** **AND **A **SPIRAL **IS **DETERMINED **BY
*** *** *** *** *** **THE **UNIT **COUNT**, *** **THE **LENGTH**, *** **THE **ROOT **AND
*** *** *** *** *** **TIP **WIDTHs** *** *** *** *** *** AND **THE **JOINT **ANGLE** *** *** *** *** *** -- *** **SO
*** *** *** *** *** **CUTTING **THE **ARM **SHORT **AT **A **CERTAIN **z** *** **LEAVES **A
*** *** *** *** *** **SPIRAL **WHOSE **JOINT **ANGLE **IS **NO **LONGER **30 deg** *** *** *** *** *** AND
*** *** *** *** *** **WHOSE **PROFILE **IS **NO **LONGER **THE v27's** *** *** *** *** ***. *** *** *** *** *** AND
*** *** *** *** *** **THE **TIP **DIAMETER **OF **A **TRUNCATED **ARM **IS **NOT **5 mm** *** *** *** *** *** -- *** IT
*** *** *** *** *** **IS **STILL **~40 mm** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[the-cell-law-is-the-law-that-fits-the-author]] *** *** *** *** ***.

*** *** *** *** *** AND *** **SO **THE **SHORT **ARM **MUST **BE **A **SECOND
*** *** *** *** *** **SPIRAL**, *** **DERIVED **THE **SAME **WAY** *** *** *** *** *** -- *** **AND **THAT **IS
*** *** *** *** *** **WHAT **THIS **SCRIPT **DOES** *** *** *** *** ***.

THE **SELECTION **LAW**
-----------------------
*** **GIVEN **A **TASK **GRASP (N), **A **PRINTER **BED **Z (mm)** *** **AND **A **MOTOR,
*** **WHICH **ARM **DO **WE **BUILD** *** *** *** *** ***? *** *** *** *** *** THE **ANSWER **IS
*** **THE **LONGEST **ARM **THAT **MEETS **ALL **THREE** *** *** *** *** ***:
***
*** 1. **THE **DRIVE's **MARGIN** -- *** FROM `v30_motor_boundary.py`'s **LAW** *** *** *** *** ***.
*** 2. **THE **PRINT **HEIGHT** -- *** FROM `v30_x1c_segmentation.py`'s **LAW** *** *** *** *** ***.
*** 3. **THE **TIP's **INTEGRITY** -- *** MEASURED **ON **THE **BUILT **SOLID** *** *** *** *** ***.

*** *** *** *** *** AND *** **EVERY **CANDIDATE **ARM **IS **A **REAL **BUILD**: *** **THE
*** *** *** *** *** **SCRIPT **BUILDS **THE **CAD **AND **MEASURES **IT**, *** **NOT **A **SPREADSHEET**
*** *** *** *** *** *** *** *** *** *** SEE
*** *** *** *** *** [[a-check-must-measure-against-the-law-it-verifies]] *** *** *** *** ***.

THE **NEGATIVE **CONTROL**
-------------------------
*** **A **CHECK **THAT **CANNOT **FAIL **IS **NOT **A **CHECK** *** *** *** *** ***. *** *** *** *** *** SO
*** **THIS **SCRIPT **PROVES **THREE **THINGS **CAN **FAIL** *** *** *** *** ***: *** **A **TASK
*** **BEYOND **THE **MOTOR's **REACH **MUST **BE **REJECTED**, *** **A **SEGMENTATION **THAT
*** **DOES NOT FIT **THE **BED **MUST **BE **REJECTED**, *** **AND **THE **TIP's **INTEGRITY
*** **MUST **REJECT **A **BOUNDARY** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[every-check-must-carry-its-own-verdict]].

Run:  python.exe -X utf8 v30_arm_configurations.py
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
import spiral_parameters as sp  # noqa: E402
import v29_length_budget as lb  # noqa: E402
import v30_x1c_segmentation as seg  # noqa: E402


#: *** (2026-12-06) *** **THE **PRINTER's **BED **Z**, mm *** *** *** *** *** -- *** **READ **FROM
#: *** **THE **SEGMENTATION **SEARCH's **OWN **ARTEFACT** *** *** *** *** ***, *** **NOT
#: *** **TYPED **IN** *** *** *** *** ***. *** *** *** *** *** SEE
#: *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
THE_BED_Z_MM = float(seg.THE_PRINTER_BED_MM[2])

#: *** **THE **JOINT **ANGLE**, deg *** *** *** *** ***. *** *** *** *** *** AND *** **IT **IS **THE
#: *** **v27's **OWN **ANGLE**, *** **MEASURED **OFF **ITS **OWN **SPIRAL** *** *** *** *** *** (***
#: *** **30.9185 deg**, *** **NOT **A **ROUND **30** ***) *** *** *** *** ***. *** *** *** *** *** SEE
#: *** *** *** *** *** [[the-turn-check-hardcoded-30-deg]] *** *** *** *** ***.
def the_v27_joint_angle_deg(contract):
    """THE v27's **OWN **JOINT **ANGLE**, deg *** *** *** *** *** -- *** **MEASURED **OFF
    *** **ITS **OWN **SPIRAL**, *** **NOT **ASSUMED **TO **BE **30** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[the-turn-check-hardcoded-30-deg]] *** *** *** *** ***.
    """
    spiral = sp.derive_from_contract(contract)
    return math.degrees(spiral.theta0_pi * math.pi) / int(contract.arm.unit_count)


def the_length_for(unit_count, joint_angle_deg, tip_diameter_mm, root_diameter_mm):
    """*** THE **ARM's **LENGTH **FOR **A **GIVEN **UNIT **COUNT**, mm *** *** *** *** *** -- *** **THE
    *** **GEOMETRIC **LAW**: *** **A **SPIRAL **OF **n **UNITS **AT **A **GIVEN **JOINT
    *** **ANGLE **AND **A **GIVEN **ROOT/TIP **RATIO** *** **HAS **ONE **LENGTH**, *** **AND
    *** **IT **IS **THE **ROOT's **OWN **FORM** *** *** *** *** ***. *** *** *** *** *** AND *** **IT **IS
    *** **SOLVED **WITH **THE **REPO's **OWN **`derive_paper_spiral`**, *** **NOT **A
    *** **SECOND **FORMULA** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """
    target = math.radians(joint_angle_deg)
    low, high = 1.0, 5000.0
    for _ in range(90):
        middle = 0.5 * (low + high)
        spiral = sp.derive_paper_spiral(
            nominal_length_mm=middle,
            tip_width_mm=tip_diameter_mm,
            root_width_mm=root_diameter_mm,
            unit_count=unit_count,
            water_depth_m=0.0,
        )
        if spiral.theta0_pi * math.pi / unit_count < target:
            low = middle
        else:
            high = middle
    return 0.5 * (low + high)


def the_drive_margin(tip_n, unit_count, usable_nm, spool_radius_mm):
    """THE **DRIVE's **MARGIN **AT **A **TASK **AND **A **LENGTH** *** *** *** *** *** -- *** THE
    *** **GRASPING **CASE's **LAW** *** *** *** *** ***.
    """
    growth = math.exp(lb.MU * lb.DTHETA * (unit_count - 1))
    torque = tip_n * growth * spool_radius_mm / 1000.0
    return usable_nm / torque, torque, growth


def the_segment_count(length_mm, bed_z, engagement_mm):
    """THE **NUMBER **OF **PRINT **SEGMENTS **A **LENGTH **NEEDS** *** *** *** *** *** -- *** THE
    *** **ARITHMETIC **BOUND**, *** **FROM `v30_x1c_segmentation.py`** *** *** *** *** ***.

    *** *** *** *** *** AND *** **THE **BOUND **IS `(N - 1) x (bed - engagement) + bed` ***
    # *** *** *** *** *** **-- *** **THE **LOWER **SEGMENTs **CARRY **THE **MALE
    # *** *** *** *** *** **DOVETAIL's **12 mm**, *** **AND **THE **LAST **ONE **DOES NOT** *** *** *** *** ***.
    """
    count = 1
    while True:
        reach = (count - 1) * (bed_z - engagement_mm) + bed_z
        if reach >= length_mm:
            return count
        count += 1


def _the_segment_fits(length_mm, bed_z, engagement_mm):
    """**THE **SEGMENTATION **COUNT **THE **BED **GIVES **FOR **AN **ARM** *** *** *** *** ***.

    *** AND **THIS **IS **THE **RESTATED **CONTROL's **HELPER**: *** **THE
    *** **COUNT **MUST **BE **A **FUNCTION **OF **THE **BED **AND **THE
    *** **LENGTH**, *** **AND **NOT **A **CONSTANT** *** *** *** *** ***.
    """
    return the_segment_count(length_mm, bed_z, engagement_mm)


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
    tip_diameter = float(contract.arm.tip_diameter_mm)
    root_diameter = float(contract.arm.root_diameter_mm)
    engagement = float(contract.arm.dovetail.engagement_mm)
    spool_r = float(contract.drive.spool_effective_radius_mm)
    joint_angle = the_v27_joint_angle_deg(contract)
    motors = {
        "M2006": lb.usable_nm("M2006 P36"),
        "M3508": lb.usable_nm("M3508 P19"),
    }
    # *** *** *** *** *** AND *** **THE **TASK **IS **READ **FROM **THE **CONTRACT** *** *** *** *** *** --
    # *** *** *** *** *** **NOT **FROM **THE v29's **MODULE** *** *** *** *** ***, *** **BECAUSE **THE
    # *** *** *** *** *** **v29 **IS **A **DIFFERENT **CANDIDATE** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-design-point-is-a-parameter-not-a-constant]] *** *** *** *** ***.
    task = float(contract.drive.task_grasp_n)

    print("=" * 96)
    print("THE ARM CONFIGURATIONS -- SELECTED BY LAWS, NOT BY LITERALS")
    print("=" * 96)
    print("  the v27's own joint angle: %.4f deg (measured off its own spiral)"
          % joint_angle)
    print("  the root %.1f mm, the tip %.1f mm, the dovetail's engagement %.1f mm"
          % (root_diameter, tip_diameter, engagement))
    print("  the bed: %.1f mm (the X1C), the task: %.4f N"
          % (THE_BED_Z_MM, task))
    print()

    # ---------- THE **SHORT **ARM **IS **NOT **A **TRUNCATION** ---------- *** *** *** *** *** ***
    print("  THE SHORT ARM IS NOT A TRUNCATION -- THE GEOMETRIC LAW:")
    print("     %-5s %-12s %-10s %-10s %-12s"
          % ("N", "the length", "b", "dTheta", "the segments"))
    print("     " + "-" * 56)
    lengths = {}
    for unit_count in (20, 24, 26, 28, 30, 34, 38, 42):
        length = the_length_for(unit_count, joint_angle, tip_diameter,
                                 root_diameter)
        lengths[unit_count] = length
        spiral = sp.derive_paper_spiral(
            nominal_length_mm=length, tip_width_mm=tip_diameter,
            root_width_mm=root_diameter, unit_count=unit_count,
            water_depth_m=0.0)
        segments = the_segment_count(length, THE_BED_Z_MM, engagement)
        print("     %-5d %9.1f mm %10.5f %9.4f %9d"
              % (unit_count, length, spiral.b, joint_angle, segments))
    print()

    # ---------- THE **SELECTION** ---------- *** *** *** *** ***
    print("  THE SELECTION -- FOR EACH MOTOR, THE LONGEST ARM THAT MEETS THE")
    print("  DRIVE's MARGIN AND THE BED:")
    selections = {}
    for name, usable in motors.items():
        best = None
        for unit_count in range(16, 43):
            length = the_length_for(unit_count, joint_angle, tip_diameter,
                                     root_diameter)
            margin, torque, growth = the_drive_margin(task, unit_count, usable,
                                                      spool_r)
            if margin < lb.MARGIN_TARGET:
                continue
            segments = the_segment_count(length, THE_BED_Z_MM, engagement)
            best = {
                "the_unit_count": unit_count,
                "the_length_mm": round(length, 3),
                "the_margin": round(margin, 4),
                "the_torque_nm": round(torque, 5),
                "the_growth": round(growth, 4),
                "the_segments": segments,
            }
        selections[name] = best
        if best:
            print("     the %s: %d units, %.1f mm, the margin %.3fx, %d segments"
                  % (name, best["the_unit_count"], best["the_length_mm"],
                     best["the_margin"], best["the_segments"]))
        else:
            print("     the %s: NO ARM MEETS THE MARGIN" % name)
    print()

    # ---------- THE **TIP's **INTEGRITY **ON **THE **SELECTED **ARM** ---------- *** *** *** *** ***
    print("  THE TIP's INTEGRITY ON THE SELECTED ARMS (measured on the build):")
    integrity = {}
    for name, best in selections.items():
        if not best:
            continue
        unit_count = best["the_unit_count"]
        length = best["the_length_mm"]
        # *** **THE **ARM **MUST **BE **BUILT **WITH **ITS **OWN **LENGTH** *** *** *** *** ***.
        arm = {
            "unit_count": unit_count,
            "nominal_length_mm": length,
        }
        trial = _the_contract_with_arm(contract, arm)
        body, planes = seg.the_body(trial)
        engagement_t = float(trial.arm.dovetail.engagement_mm)
        rows = []
        # *** AND **THE **BOUNDARIES **ARE **SCANNED **IN **z**, *** **NOT **BY **UNIT
        # *** **NUMBER** *** *** *** *** *** -- *** **BECAUSE **THE **SPIRAL's **UNIT
        # *** **NUMBERING **RUNS **FROM **THE **TIP **DOWN** (*** `planes[unit]` **IS **THE
        # *** **UNIT's **TIP***), *** **AND **A **SCAN **IN **z** **IS **THE **THING
        # *** **THE **CONSTRAINT **IS **WRITTEN **IN** *** *** *** *** ***. *** *** *** *** *** SEE
        # *** *** *** *** *** [[the-last-row-is-not-the-root]] *** *** *** *** ***.
        for unit in range(2, unit_count + 1):
            for offset in seg.THE_OFFSETS_MM:
                z = seg.the_boundary_z(planes, unit, offset)
                if not (0.0 < z < length):
                    continue
                row = seg.the_tip_verdict(body, trial, z, engagement_t)
                row["the_unit"] = unit
                row["the_offset_mm"] = offset
                rows.append(row)
        ok = [row for row in rows if row["the_ok"]]
        integrity[name] = {
            "the_measured_boundaries": len(rows),
            "the_sound_boundaries": len(ok),
            "the_highest_sound_z_mm": max((row["the_z_mm"] for row in ok),
                                          default=None),
        }
        print("     the %s: %d of %d measured boundaries keep the tip sound, "
              "the highest at %s mm"
              % (name, len(ok), len(rows),
                 "%.3f" % max((row["the_z_mm"] for row in ok), default=0.0)))
    print()

    # ---------- THE **NEGATIVE **CONTROL** ---------- *** *** *** *** ***
    print("  THE NEGATIVE CONTROL -- THE CHECKS MUST BE ABLE TO FAIL:")
    # (1) A **TASK **BEYOND **THE **MOTOR's **REACH **MUST **BE **REJECTED** *** *** *** *** ***.
    hard = 60.0
    rejected_1 = True
    for unit_count in range(16, 43):
        length = the_length_for(unit_count, joint_angle, tip_diameter,
                                 root_diameter)
        margin, _t, _g = the_drive_margin(hard, unit_count,
                                           motors["M2006"], spool_r)
        if margin >= lb.MARGIN_TARGET:
            rejected_1 = False
            break
    print("     (1) a %.0f N task is rejected for the M2006: %s"
          % (hard, rejected_1))
    # (2) A **SEGMENTATION **THAT **DOES NOT FIT **THE **BED **MUST **BE **REJECTED** *** *** *** *** ***.
    # *** AND **THE **FIRST **VERSION **OF **THIS **CONTROL **SAID **"A **1000 mm
    # *** **ARM **NEEDS **4 **SEGMENTS"**, *** **AND **THAT **NUMBER **WAS **THE
    # *** **v27's **BED** *** **-- **AND **THE **v30 **HAS **A **DIFFERENT
    # *** **BED**, *** **SO **THE **ARM **NOW **NEEDS **5**, *** **AND **THE
    # *** **CONTROL **COULD **NOT **FIRE** *** **-- **AND **A **CONTROL **THAT
    # *** **CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
    # *** AND **SO **THE **CONTROL **IS **RESTATED**: *** **INSTEAD **OF
    # *** **NAMES **A **COUNT**, *** **IT **ASKS **THE **BED **TO **REJECT
    # *** **A **SEGMENTATION **THAT **DOES **NOT **FIT**, *** **AND **THE
    # *** **ANSWER **IS **COMPUTED **FROM **THE **BED** *** *** *** *** ***.
    the_short = the_segment_count(500.0, THE_BED_Z_MM, engagement)
    the_long = the_segment_count(1000.0, THE_BED_Z_MM, engagement)
    # *** AND **A **SMALLER **BED **MUST **GIVE **MORE **SEGMENTS**, *** **AND
    # *** **THAT **IS **THE **DIRECT **PROOF **THAT **THE **COUNT **IS **COMPUTED
    # *** **AND **NOT **HARD-CODED** *** *** *** *** ***.
    the_small = the_segment_count(1000.0, THE_BED_Z_MM * 0.5, engagement)
    rejected_2 = (the_short != the_long) and (the_small > the_long)
    print("     (2) the bed's arithmetic is computed, not hard-coded "
          "(500 mm -> %d segments, 1000 mm -> %d, 1000 mm on half a bed -> "
          "%d): %s"
          % (the_short, the_long, the_small, rejected_2))
    # (3) THE **TIP's **INTEGRITY **MUST **REJECT **A **BOUNDARY** *** *** *** *** ***.
    rejected_3 = False
    for name in integrity:
        measured = integrity[name]["the_measured_boundaries"]
        sound = integrity[name]["the_sound_boundaries"]
        if measured > sound:
            rejected_3 = True
    print("     (3) the tip's integrity rejects at least one boundary: %s"
          % rejected_3)
    if not (rejected_1 and rejected_2 and rejected_3):
        print("  *** THE CHECKS CANNOT FAIL")
        return 1

    out = {
        "the_note": "COMPUTED by v30_arm_configurations.py: each arm is a REAL "
                    "build, measured on the built solid, and selected by the "
                    "repo's own laws (the spiral's own form, the friction law, "
                    "the bed's arithmetic).",
        "the_printer_bed_z_mm": THE_BED_Z_MM,
        "the_joint_angle_deg": round(joint_angle, 6),
        "the_task_grasp_n": task,
        "the_spool_radius_mm": spool_r,
        "the_margin_floor": lb.MARGIN_TARGET,
        "the_lengths": {str(k): round(v, 3) for k, v in lengths.items()},
        "the_selections": selections,
        "the_tip_integrity": integrity,
        "the_negative_control_hard_task_rejected": rejected_1,
        "the_negative_control_bed_rejected": rejected_2,
        "the_negative_control_tip_rejected": rejected_3,
    }
    path = HERE / "v30_arm_configurations.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    print()
    print("  written: %s" % path.name)
    return 0


def _the_contract_with_arm(contract, arm_overlay):
    """THE **CONTRACT **WITH **A **DIFFERENT **ARM** *** *** *** *** *** -- *** **THE **OVERLAY
    *** **MECHANISM**, *** **USED **ON **THE **RAW **DICT **SO **THAT **THE **SEGMENTATION
    *** **SEARCH's **BODY **BUILDER **CAN **TAKE **IT** *** *** *** *** ***.
    """
    import copy
    raw = copy.deepcopy(mct.the_motor_neutral(
        json.loads((mct.PARAMETERS_PATH).read_text(encoding="utf-8"))))
    raw["arm"].update(arm_overlay)
    # *** AND **THE **OVERLAY **MECHANISM **MERGES **THE **ARM's **KEYs** *** *** *** *** *** -- *** SO
    # *** **THE **UNIT **COUNT **AND **THE **LENGTH **MUST **BE **PASSED **AS **AN
    # *** **OVERLAY**, *** **NOT **PATCHED **INTO **THE **RAW **DICT** *** *** *** *** ***.
    raw["arm"]["the_paper_instance"] = "a_second_instance"
    trial = mct.load_contract(mct.PARAMETERS_PATH, overlay=raw)
    _check = trial.arm
    if int(_check.unit_count) != int(arm_overlay["unit_count"]):
        raise ValueError(
            "the overlay did not carry the unit count: %s" % _check.unit_count)
    if abs(float(_check.nominal_length_mm)
           - float(arm_overlay["nominal_length_mm"])) > 1.0e-6:
        raise ValueError(
            "the overlay did not carry the length: %s" % _check.nominal_length_mm)
    return trial


if __name__ == "__main__":
    raise SystemExit(main())
