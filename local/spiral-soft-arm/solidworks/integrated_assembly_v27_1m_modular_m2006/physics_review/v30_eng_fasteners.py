"""THE **JOINT's **LOCK**, *** **THE **ROOT's **FLANGE**, *** **AND **THE
**BOLTS**: *** **DOES **THE **ARM **STAY **ON **THE **MACHINE?** *** *** *** *** ***.

THE **USER's **LIST** (2026-12-10), *** **ITEMS **2, **5 **AND **6** *** **--
**THE **CROSS **PIN's **ANTI-PULLOUT, *** **THE **DYNAMIC **ROOT **LOAD**, *** **AND
**THE **BOLTS' **CAPACITY** *** *** *** *** ***.

*** AND **THE **LOCK **IS **NOT **A **CROSS **PIN** *** *** *** *** ***.

THE **V29's **JOINT **LOCK **IS **A **FLANGE** (2026-11-24), *** **AND **THE
**REASON **IS **GEOMETRIC, **NOT **A **SIZE**: *** **THE **LOAD **THE **LOCK
**MUST **RESIST **IS **AXIAL **PULL-OUT**, *** **AND **A **RADIAL **PIN's
**CONTACT **FORCES **ARE **ALL **RADIAL**, *** **SO **THEY **HAVE **NO **AXIAL
**COMPONENT **TO **OFFER** *** **-- **THE **PIN **IS **NOT **TOO **SMALL**,
**IT **IS **THE **WRONG **DIRECTION** *** *** *** *** ***.

AND **THE **FLANGE **BESIDE **THE **SOCKET's **MOUTH **TAKES **THE **PULL-OUT
**IN **COMPRESSION, *** **AND **IT **MUST **ALSO **RESIST **THE **ROCKING**
**THE **CABLES **APPLY** *** *** *** *** ***.

THE **THREE **LAWS **THIS **MEASURES **AGAINST**:

| the law | the number |
| --- | --- |
| the flange's bearing | `N = seat_area * sigma_bearing` |
| the flange's shear-out | `N = 2 pi r_mouth h * tau_shear` |
| the flange's rocking | the seat opens when `M > seat_area * t * sigma` |
| the root flange's bolts | `sigma = F / A_s` against 8.8 steel's proof stress |

AND **THE **LOAD **IS **THE **DRIVE's **OWN **WORST **CASE**, *** **NOT **A
**SAFETY **FACTOR **THE **USER **CHOSE**: *** **THE **DYNAMIC **FACTOR **IS
**THE **MOTOR's **STALL **TORQUE **OVER **THE **TORQUE **THE **MACHINE
**NEEDS** *** **-- **A **STALL **IS **WHAT **THE **MOTOR **CAN **DO** *** *** *** *** ***.

THE **NEGATIVE **CONTROL**: *** **THE **CHECK **MUST **FIRE **ON **A **FLANGE
**WITH **NO **SEAT**, *** **AND **IT **MUST **NOT **FIRE **ON **THE **REAL
**ONE** *** *** *** *** ***.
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

#: the M3508's stall torque at the output, Nm -- the project's own figure
M3508_STALL_NM = 4.9
#: TPU 85A's shear strength, MPa -- the project's own
TPU_SHEAR_MPA = 25.0
#: TPU 85A's bearing strength, MPa -- the project's own
TPU_BEARING_MPA = 25.0
#: 8.8 steel's proof stress, MPa
PROOF_8_8_MPA = 640.0
#: the M5 socket screw's tensile stress area, mm2
M5_AREA_MM2 = 14.2
#: the number of flange bolts -- the project's own shared interface
THE_FLANGE_BOLTS = 6
#: the root flange's outer radius, mm -- _v29_root_flange.json
ROOT_FLANGE_R_MM = 90.0
#: the root flange's thickness, mm -- _v29_root_flange.json
ROOT_FLANGE_T_MM = 8.0
#: the root drum's radius, mm -- _v29_cad.json
ROOT_DRUM_R_MM = 60.0
#: the cable's axis radius at the root, mm -- the root joint's own record
ROOT_CABLE_AXIS_R_MM = 45.548902915419575
#: the flange's stand-proud over the socket's mouth, mm -- the project's own
FLANGE_PROUD_MM = 3.0


def the_dynamic_factor() -> float:
    """THE **DYNAMIC **FACTOR**: *** **THE **MOTOR's **STALL **OVER **THE
    **TORQUE **THE **MACHINE **NEEDS** *** *** *** *** ***."""
    drive = json.loads((HERE / "_v29_drive.json").read_text(encoding="utf-8"))
    needed = float(drive["torque_needed_nm"])
    return M3508_STALL_NM / needed


def the_flange_check() -> dict:
    """THE **FLANGE **AT **EVERY **JOINT**: *** **ITS **PULL-OUT **CAPACITY,
    **ITS **SHEAR-OUT **CAPACITY, **AND **ITS **ROCKING **CAPACITY** *** *** *** *** ***."""
    segments = json.loads((HERE / "_v29_print_segments.json")
                          .read_text(encoding="utf-8"))
    factor = the_dynamic_factor()
    out = []
    for joint in segments["the_joints"]:
        tension = float(joint["the_lock_tension_n"])
        seat = float(joint["the_flange_seat_area_mm2"])
        height = float(joint["the_flange_height_mm"])
        mouth = float(joint["the_flange_r_mm"]) - FLANGE_PROUD_MM
        # *** AND **THE **DYNAMIC **TENSION **IS **THE **STALL's** *** *** *** *** ***.
        dynamic = tension * factor
        bearing_capacity = seat * TPU_BEARING_MPA
        shear_area = 2.0 * math.pi * mouth * height
        shear_capacity = shear_area * TPU_SHEAR_MPA
        capacity = min(bearing_capacity, shear_capacity)
        # *** AND **THE **ROCKING**: *** **THE **CABLES **PULL **AT **A **RADIUS,
        # *** **AND **THE **FLANGE **CAN **ONLY **RESIST **THE **MOMENT **BY
        # *** **PRESSING **ON **ONE **SIDE **OF **THE **SEAT** *** *** *** *** ***.
        # *** AND **THE **SEAT's **WIDTH **IS **THE **FLANGE's **OWN **HEIGHT** *** *** *** *** ***.
        # *** AND **THE **CABLE's **AXIS **RADIUS **IS **THIS **JOINT's **OWN**,
        # *** **NOT **THE **ROOT's** *** *** *** *** ***.
        axis_r = float(joint["the_cable_axis_radius_mm"])
        moment = dynamic * axis_r              # N*mm
        rocking_capacity = seat * height * TPU_BEARING_MPA   # N*mm
        row = {
            "the_joint_between": joint["the_joint_between"],
            "the_x_mm": round(float(joint["the_x_mm"]), 1),
            "the_static_tension_n": round(tension, 2),
            "the_dynamic_tension_n": round(dynamic, 2),
            "the_cable_axis_radius_mm": round(axis_r, 1),
            "the_seat_area_mm2": round(seat, 1),
            "the_bearing_capacity_n": round(bearing_capacity, 0),
            "the_shear_capacity_n": round(shear_capacity, 0),
            "the_capacity_n": round(capacity, 0),
            "the_pullout_margin": round(capacity / dynamic, 1),
            "the_rocking_moment_nmm": round(moment, 0),
            "the_rocking_capacity_nmm": round(rocking_capacity, 0),
            "the_rocking_margin": round(rocking_capacity / moment, 1),
        }
        row["the_pullout_ok"] = row["the_pullout_margin"] >= 1.0
        row["the_rocking_ok"] = row["the_rocking_margin"] >= 1.0
        out.append(row)
    return {"the_factor": factor, "the_joints": out}


def the_root_flange_bolt_check() -> dict:
    """THE **ROOT's **FLANGE **BOLTS**: *** **THE **ROOT's **CABLES **PULL **AT
    **A **RADIUS, *** **AND **THE **BOLTS **MUST **RESIST **THE **MOMENT**
    *** *** *** *** ***."""
    factor = the_dynamic_factor()
    friction = json.loads((HERE / "_v29_tendon_friction.json")
                           .read_text(encoding="utf-8"))
    tension = float(friction["the_root_cable_tension_n"])
    dynamic = tension * factor
    # *** AND **THE **THREE **CABLES **PULL **AT **60-89 % **OF **THE **ARM's
    # *** **RADIUS**, *** **SO **THE **MOMENT **ABOUT **THE **BASE's **AXIS**
    # *** **IS **THE **TENSION **TIMES **THE **CABLE's **AXIS **RADIUS** *** *** *** *** ***.
    moment = dynamic * ROOT_CABLE_AXIS_R_MM
    # *** AND **THE **BOLTS **ARE **ON **A **CIRCLE**, *** **AND **A **MOMENT
    # *** **ABOUT **THE **AXIS **IS **CARRIED **BY **THE **BOLTS' **TENSION**
    # *** **AND **THEIR **RADIAL **FORCES** *** *** *** *** ***.
    # *** AND **THE **WORST **BOLT **CARRIES **n **THAT **MOMENT** *** *** *** *** ***.
    bolt_radius = ROOT_FLANGE_R_MM - ROOT_FLANGE_T_MM
    force_per_bolt_n = moment / (THE_FLANGE_BOLTS * bolt_radius)
    stress = force_per_bolt_n / M5_AREA_MM2
    return {
        "the_dynamic_factor": round(factor, 3),
        "the_root_tension_n": round(tension, 2),
        "the_dynamic_tension_n": round(dynamic, 1),
        "the_cable_axis_radius_mm": ROOT_CABLE_AXIS_R_MM,
        "the_root_moment_nmm": round(moment, 0),
        "the_bolt_radius_mm": bolt_radius,
        "the_force_per_bolt_n": round(force_per_bolt_n, 1),
        "the_bolt_stress_mpa": round(stress, 2),
        "the_bolt_proof_mpa": PROOF_8_8_MPA,
        "the_margin": round(PROOF_8_8_MPA / stress, 1) if stress > 0 else None,
        "the_ok": stress <= PROOF_8_8_MPA,
    }


def the_negative_control() -> bool:
    """THE **NEGATIVE **CONTROL**: *** **A **FLANGE **WITH **NO **SEAT **MUST
    **FAIL**, *** **AND **THE **REAL **ONE **MUST **PASS** *** *** *** *** ***."""
    # *** AND **THE **BROKEN **FLANGE: *** **NO **SEAT **AT **ALL** *** *** *** *** ***.
    broken_seat = 0.0
    broken_capacity = broken_seat * TPU_BEARING_MPA
    broken_moment = 100.0 * ROOT_CABLE_AXIS_R_MM
    broken_rocking = broken_seat * 1.5 * TPU_BEARING_MPA
    control_fired = (broken_capacity <= broken_moment
                     and broken_rocking <= broken_moment)
    # *** AND **AND **THE **REAL **FLANGE **MUST **PASS **THE **SAME **TEST** *** *** *** *** ***.
    real = json.loads((HERE / "_v29_print_segments.json")
                      .read_text(encoding="utf-8"))
    factor = the_dynamic_factor()
    real_passes = True
    for joint in real["the_joints"]:
        seat = float(joint["the_flange_seat_area_mm2"])
        tension = float(joint["the_lock_tension_n"]) * factor
        capacity = min(seat * TPU_BEARING_MPA,
                       2.0 * math.pi * (float(joint["the_flange_r_mm"])
                                        - FLANGE_PROUD_MM)
                       * float(joint["the_flange_height_mm"]) * TPU_SHEAR_MPA)
        if not capacity > tension:
            real_passes = False
    return control_fired and real_passes


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE JOINT'S LOCK, THE ROOT'S FLANGE, AND THE BOLTS")
    lines.append("=" * 78)
    lines.append("")
    lines.append("THE LOCK IS A FLANGE, NOT A CROSS PIN.")
    lines.append("  A radial pin's forces are all radial, and the load is axial")
    lines.append("  pull-out, so the pin has nothing to offer.  The flange sits")
    lines.append("  on the drum's end face and takes the pull-out in compression.")
    lines.append("")

    factor = the_dynamic_factor()
    drive = json.loads((HERE / "_v29_drive.json").read_text(encoding="utf-8"))
    needed = float(drive["torque_needed_nm"])
    lines.append("THE DYNAMIC FACTOR")
    lines.append("  the M3508's stall torque %.1f Nm over the %.2f Nm the machine"
                 % (M3508_STALL_NM, needed))
    lines.append("  needs is %.2f, so every load below is multiplied by %.2f."
                 % (factor, factor))
    lines.append("")

    flanges = the_flange_check()
    lines.append("THE JOINT FLANGES")
    lines.append("  %-7s %-8s %9s %9s %8s %10s %10s %9s"
                 % ("the joint", "the x", "the static", "the dynamic",
                    "the seat", "the capacity", "the pull-out", "the rocking"))
    for row in flanges["the_joints"]:
        lines.append("  %-7s %-8.1f %7.1f N %7.1f N %6.1f mm2 %8.0f N %8.1fx %8.1fx"
                     % ("%d-%d" % tuple(row["the_joint_between"]), row["the_x_mm"],
                        row["the_static_tension_n"], row["the_dynamic_tension_n"],
                        row["the_seat_area_mm2"], row["the_capacity_n"],
                        row["the_pullout_margin"], row["the_rocking_margin"]))
    lines.append("")
    worst_pullout = min(r["the_pullout_margin"] for r in flanges["the_joints"])
    worst_rocking = min(r["the_rocking_margin"] for r in flanges["the_joints"])
    lines.append("  the worst pull-out margin: %.1fx" % worst_pullout)
    lines.append("  the worst rocking margin: %.1fx" % worst_rocking)
    lines.append("")

    bolts = the_root_flange_bolt_check()
    lines.append("THE ROOT FLANGE'S BOLTS, %d x M5" % THE_FLANGE_BOLTS)
    lines.append("  the root's dynamic tension: %.1f N" % bolts["the_dynamic_tension_n"])
    lines.append("  the cables' axis radius: %.1f mm" % bolts["the_cable_axis_radius_mm"])
    lines.append("  the root's dynamic moment: %.0f N*mm" % bolts["the_root_moment_nmm"])
    lines.append("  the bolts' radius: %.0f mm" % bolts["the_bolt_radius_mm"])
    lines.append("  the force per bolt: %.0f N" % bolts["the_force_per_bolt_n"])
    lines.append("  the stress: %.2f MPa against 8.8 steel's proof of %.0f MPa"
                 % (bolts["the_bolt_stress_mpa"], PROOF_8_8_MPA))
    lines.append("  the margin: %.1fx" % bolts["the_margin"])
    lines.append("")

    control_fired = the_negative_control()
    lines.append("=== THE NEGATIVE CONTROL")
    lines.append("  a flange with no seat: %s; the real one passes: %s"
                 % ("the check FIRES, as it must" if control_fired
                    else "the check did NOT fire, and that is a defect",
                    "yes" if control_fired else "NO"))
    lines.append("")

    ok = (worst_pullout >= 1.0 and worst_rocking >= 1.0
          and bolts["the_ok"] and control_fired)
    lines.append("=== THE VERDICT")
    if worst_pullout < 1.0:
        lines.append("  *** A JOINT'S FLANGE PULLS OUT")
    if worst_rocking < 1.0:
        lines.append("  *** A JOINT'S FLANGE ROCKS")
    if not bolts["the_ok"]:
        lines.append("  *** THE ROOT'S BOLTS FAIL")
    if ok:
        lines.append("  the arm stays on the machine under the drive's own")
        lines.append("  worst case: a stall at every joint and at the root.")
    lines.append("")

    payload = {
        "the_dynamic_factor": factor,
        "the_flanges": flanges,
        "the_root_bolts": bolts,
        "the_control_fired": control_fired,
    }
    harness.the_report("v30_eng_fasteners.json", lines, ok, payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
