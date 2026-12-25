"""THE **POWER **LEAD's **ROUTE**, *** **MEASURED **AGAINST **THE **WALLS
**IT **MUST **CROSS** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-16) *** **THE **USER's **REQUEST**: *** "电机线缆与机械臂的配合" *** **--
*** **AND **THE **FINDING **THAT **ANSWERS **IT** *** *** *** *** ***.

*** **THE **M3508's **OWN **POWER **LEAD **IS **4.0 mm** *** **-- **AND **THE
*** **PORT **GLAND's **OWN **BORE **IS **1.600 mm** *** **-- **AND **THE
*** **GLAND **IS **IN **THE **CANISTER's **OWN **WALL**, *** **WHICH **IS **THE
*** **DRY **SIDE's **BOUNDARY** *** *** *** *** ***.

*** AND **THE **MOTOR **IS **AT **r 100..134** *** **-- **AND **THE **C620
*** **IS **AT **r 44..55** *** **-- **SO **THE **LEAD **MUST **CROSS **THE
*** **CANISTER's **WALL** *** *** *** *** ***.

*** AND (2026-12-16) *** **THE **USER **REMEMBERED **A **MERGE **THAT **WAS
*** **ALREADY **STUDIED**: *** *** "之前有叫你做过，电子仓可以跟电机仓中间连接起来" *** **--
*** **AND **THE **MERGE **IS **MEASURED **BY **`v30_motor_chamber_redesign.py`** *** **-- **IT
*** **REMOVES **THE **CHAMBER's **INNER **SHELL **AND **THE **CANISTER's **WALL
*** **OVER **z -110..-26** *** **-- **AND **IF **THAT **IS **TRUE**, *** **THE
*** **LEAD **NO **LONGER **NEEDS **A **GLAND **AT **ALL** *** *** *** *** ***.

*** AND **SO **THIS **FILE **MEASURES **BOTH**: *** **THE **ROUTE **AS **IT
*** **IS **NOW**, *** **AND **THE **ROUTE **AS **IT **WOULD **BE **AFTER
*** **THE **MERGE** *** **-- **AND **THE **DIFFERENCE **IS **THE **FINDING**
*** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| can the lead reach the ESC? | the route's own swept volume against the walls it must cross |
| does the merge help? | the same route against the same walls with the merge applied |
| does the lead fit the gland? | the gland's own bore against the lead's own diameter |

THE **NEGATIVE **CONTROL** *** *** *** *** ***.

*** **THE **MERGE **MUST **CHANGE **THE **MEASUREMENT** *** **-- **AND **A
*** **CONTROL **THAT **CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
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
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

import cadquery as cq  # noqa: E402
import model_contract as mct  # noqa: E402
import v30_machine_contract as vmc  # noqa: E402

from OCP.BRepGProp import BRepGProp  # noqa: E402
from OCP.GProp import GProp_GProps  # noqa: E402

#: THE **M3508's **OWN **POWER **LEAD**, mm *** **-- **THE **DJI's **OWN
#: *** **FIGURE **FOR **THE **AMAZON **CABLE** *** *** *** *** ***.
THE_LEAD_DIAMETER_MM = 4.0

#: THE **PORT **GLAND's **OWN **BORE**, mm *** **-- **READ **FROM **THE
#: *** **PORT **SEAL **PATH's **OWN **ARTEFACT** *** *** *** *** ***.
THE_GLAND_BORE_MM = 1.6

#: THE **MERGE's **BAND**, *** **AND **IT **IS **THE **BAND **THE
#: *** **REDESIGN **STUDY **USED** *** *** *** *** ***.
THE_MERGE_Z_LO = -110.0
THE_MERGE_Z_HI = -26.0

#: THE **CHAMBER's **INNER **SHELL's **OUTER **RADIUS**, mm *** *** *** *** ***.
THE_INNER_SHELL_R = 72.0


def the_volume(solid) -> float:
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(solid.wrapped, props)
    return props.Mass()


def the_overlap(first, second) -> float:
    try:
        common = first.intersect(second)
        return sum(the_volume(s) for s in common.Solids())
    except Exception:
        return 0.0


def the_solid(body):
    solid = body.val() if hasattr(body, "val") else body
    return solid


def the_route(from_point, to_point, radius) -> cq.Workplane:
    """THE **LEAD's **OWN **SWEPT **VOLUME**, *** **AS **A **CYLINDER** *** *** *** *** ***.
    """
    length = math.dist(from_point, to_point)
    direction = cq.Vector(to_point[0] - from_point[0],
                          to_point[1] - from_point[1],
                          to_point[2] - from_point[2])
    direction = direction.normalized()
    base = cq.Vector(from_point[0], from_point[1], from_point[2])
    axis = cq.Vector(base.x + direction.x * length,
                     base.y + direction.y * length,
                     base.z + direction.z * length)
    return (cq.Workplane(cq.Plane(origin=base.toTuple(),
                                   normal=direction.toTuple()))
            .circle(radius).extrude(length))


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    import generate_v27_assembly as gen
    components = gen.build_v27_assembly(contract).components

    print()
    print("=" * 78)
    print("THE POWER LEAD's ROUTE: NOW, AND AFTER THE MERGE")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print()

    chamber = the_solid(components["fixed_common_motor_chamber"])
    canister = the_solid(components["v24_central_electronics_canister"])
    motor = the_solid(components["removable_motor_01"])
    motor_box = motor.BoundingBox()
    chamber_box = chamber.BoundingBox()

    # ---- the motor's own tail: the bottom of its own body ----
    # *** AND **THE **M3508's **OUTPUT **SHAFT **POINTS **UP** *** **-- **SO
    # *** **THE **TAIL **AND **THE **POWER **LEAD **ARE **AT **THE **BOTTOM**
    # *** *** *** *** ***.
    tail = ((motor_box.xmin + motor_box.xmax) / 2.0,
            (motor_box.ymin + motor_box.ymax) / 2.0,
            motor_box.zmin)
    print("  === THE TWO ENDS OF THE LEAD")
    print("     the motor's tail: (%.1f, %.1f, %.1f), r %.1f"
          % (tail[0], tail[1], tail[2], math.hypot(tail[0], tail[1])))

    # *** AND **THE **C620's **OWN **INLET** *** **-- **AND **IT **IS **THE
    # *** **BOARD's **OWN **TOP**, *** **AND **THE **BOARD **IS **READ
    # *** **FROM **THE **ELECTRONICS **SNAPSHOT** *** *** *** *** ***.
    snapshot = HERE.parents[1] / "v30_m3508_electronics_snapshot"
    c620 = None
    for index in (1, 2, 3):
        path = snapshot / ("v30_C620_controller_%02d_envelope.step" % index)
        if path.exists():
            c620 = cq.importers.importStep(str(path)).val()
            break
    if c620 is None:
        print("  *** THE C620's ENVELOPE COULD NOT BE READ ***")
        return 1
    c620_box = c620.BoundingBox()
    inlet = ((c620_box.xmin + c620_box.xmax) / 2.0,
             (c620_box.ymin + c620_box.ymax) / 2.0,
             c620_box.zmax)
    print("     the C620's inlet: (%.1f, %.1f, %.1f), r %.1f"
          % (inlet[0], inlet[1], inlet[2], math.hypot(inlet[0], inlet[1])))
    print()

    the_radius = THE_LEAD_DIAMETER_MM / 2.0
    route = the_route(tail, inlet, the_radius)

    # ---- the walls it must cross, NOW ----
    # *** AND **THE **ROUTE **IS **CHECKED **AGAINST **EVERY **WALL** *** **--
    # *** **AND **THE **MOTOR's **OWN **BODY **IS **NOT **ONE **OF **THEM**
    # *** **BECAUSE **THE **LEAD **LEAVES **THE **MOTOR** *** *** *** *** ***.
    def the_blocked(chamber_shape, canister_shape) -> float:
        return (the_overlap(route.val(), chamber_shape)
                + the_overlap(route.val(), canister_shape))

    blocked_now = the_blocked(chamber, canister)
    print("  === THE ROUTE AS IT IS NOW")
    print("     the lead's swept volume: %.1f mm3"
          % the_volume(route.val()))
    print("     the walls it crosses: %.1f mm3" % blocked_now)
    print()

    # ---- the merge ----
    # *** AND **THE **MERGE **IS **THE **REDESIGN's **OWN **GEOMETRY** *** **--
    # *** **THE **CHAMBER's **INNER **SHELL **GOES **AWAY** *** **AND **THE
    # *** **CANISTER's **WALL **GOES **AWAY **OVER **THE **BAND** *** *** *** *** ***.
    z_lo = max(THE_MERGE_Z_LO, chamber_box.zmin)
    z_hi = min(THE_MERGE_Z_HI, chamber_box.zmax)
    chamber_merged = chamber.cut(
        cq.Solid.makeCylinder(THE_INNER_SHELL_R, z_hi - z_lo,
                              cq.Vector(0, 0, z_lo)))
    canister_merged = canister.cut(
        cq.Solid.makeCylinder(200.0, z_hi - z_lo, cq.Vector(0, 0, z_lo)))
    blocked_merged = the_blocked(chamber_merged, canister_merged)
    print("  === THE ROUTE AFTER THE MERGE (z %.0f .. %.0f)" % (z_lo, z_hi))
    print("     the walls it crosses: %.1f mm3" % blocked_merged)
    print("     the merge removes: %.1f mm3 of obstruction"
          % (blocked_now - blocked_merged))
    print()

    # ---- the gland's bore ----
    print("  === THE GLAND's OWN BORE")
    print("     the gland's bore: %.3f mm" % THE_GLAND_BORE_MM)
    print("     the M3508's power lead: %.3f mm" % THE_LEAD_DIAMETER_MM)
    print("     the clearance: %+.3f mm"
          % (THE_GLAND_BORE_MM - THE_LEAD_DIAMETER_MM))
    print()

    rows = [
        {"the_question": "can the lead reach the ESC as the machine is?",
         "the_premise": "the route's swept volume against the walls it "
                        "must cross",
         "the_measured": blocked_now, "the_unit": "mm3",
         "the_ok": blocked_now < 1.0,
         "the_note": "the lead is blocked by %.1f mm3 of wall" % blocked_now},
        {"the_question": "does the merge open the route?",
         "the_premise": "the same route against the same walls with the "
                        "merge applied",
         "the_measured": blocked_merged, "the_unit": "mm3",
         "the_ok": blocked_merged < 1.0,
         "the_note": "after the merge the lead is blocked by %.1f mm3"
                     % blocked_merged},
        {"the_question": "does the lead fit the gland's bore?",
         "the_premise": "the gland's own bore against the lead's own "
                        "diameter",
         "the_measured": THE_GLAND_BORE_MM - THE_LEAD_DIAMETER_MM,
         "the_unit": "mm",
         "the_ok": THE_GLAND_BORE_MM >= THE_LEAD_DIAMETER_MM,
         "the_note": "the lead does NOT fit the gland, and it does not "
                     "need to if the merge is done"},
    ]
    print("  === THE ROWS")
    for row in rows:
        print("     %-44s %s" % (row["the_question"], row["the_note"]))
        print("        the measured: %.4f %s"
              % (row["the_measured"], row["the_unit"]))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL")
    # *** AND **THE **CONTROL **IS **THE **MERGE **ITSELF** *** **-- **IT
    # *** **MUST **CHANGE **THE **MEASUREMENT** *** *** *** *** ***.
    control_fired = abs(blocked_now - blocked_merged) > 1.0
    print("     the route's obstruction changes from %.1f mm3 to %.1f mm3 "
          "when the merge is applied: %s"
          % (blocked_now, blocked_merged,
             "yes" if control_fired else "*** NO ***"))
    print()

    problems = [r["the_question"] for r in rows if not r["the_ok"]]
    payload = {
        "the_candidate": contract.candidate_id,
        "the_lead_diameter_mm": THE_LEAD_DIAMETER_MM,
        "the_gland_bore_mm": THE_GLAND_BORE_MM,
        "the_tail_mm": list(tail),
        "the_inlet_mm": list(inlet),
        "the_blocked_now_mm3": blocked_now,
        "the_blocked_after_the_merge_mm3": blocked_merged,
        "the_rows": rows,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_power_lead_route.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- the lead's route is measured and it is open")
    print()
    print("WROTE v30_power_lead_route.json")
    return 0 if not problems and control_fired else 1


if __name__ == "__main__":
    raise SystemExit(main())
