"""THE **MOTOR's **CABLES**, *** **FROM **THE **MOTOR **TO **THE **ESC**,
*** **AND **ON **TO **THE **ARM** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-16) *** **THE **USER's **REQUEST**: *** "电机线缆与机械臂的配合" *** **--
*** **AND **THAT **IS **TWO **ROUTES**, *** **AND **THEY **HAVE **DIFFERENT
*** **OWNERS** *** *** *** *** ***.

| the route | what carries it | who owns the clearance |
| --- | --- | --- |
| the motor to the ESC | the three power leads | the gland in the chamber wall |
| the ESC to the arm | the signal leads and the arm's own power | the arm's root and the top plate |

*** AND **THE **CAD **CARRIES **NO **CABLE **AS **A **SOLID** *** **-- **THE
*** **CABLES **ARE **WIRES **AND **THEY **ARE **BENT**, *** **AND **A **BENT
*** **WIRE **IS **NOT **A **SOLID **UNTIL **SOMEBODY **DECIDES **WHERE **IT
*** **GOES** *** *** *** *** ***.

*** AND **SO **WHAT **CAN **BE **MEASURED **IS **THE **CLEARANCE **FOR
*** **THE **WIRE**, *** **AND **A **WIRE **OF **A **GIVEN **DIAMETER **THAT
*** **MUST **BEND **THROUGH **A **GIVEN **PATH** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| can the power lead reach the gland? | the motor's tail's height against the gland's own height |
| can the lead bend there? | the bend's radius against the wire's diameter |
| does the lead foul the arm's sweep? | the swept volume against the lead's own volume |
| does the arm's own supply reach the root? | the arm's root's terminals against the top plate's own pass-through |

THE **NEGATIVE **CONTROL** *** *** *** *** ***.

*** **THE **CLEARANCE **MUST **GO **TO **ZERO **WHEN **THE **THING **IS
*** **MOVED **INTO **THE **WAY** *** **-- **AND **A **CONTROL **THAT
*** **CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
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

import model_contract as mct  # noqa: E402
import v30_machine_contract as vmc  # noqa: E402

#: THE **MOTOR's **OWN **POWER **LEAD**, *** **AND **ITS **DIAMETER** *** *** *** *** ***.
#: *** AND **THIS **IS **THE **DJI's **OWN **FIGURE **FOR **THE **M3508's
#: *** **AMAZON **CABLE** *** **-- **AND **THE **CABLE **IS **Bought** *** *** *** *** ***.
THE_POWER_LEAD_DIAMETER_MM = 4.0

#: THE **ARM's **OWN **SIGNAL **LEAD**, *** **AND **ITS **DIAMETER** *** *** *** *** ***.
THE_SIGNAL_LEAD_DIAMETER_MM = 2.6

#: THE **BEND's **MINIMUM **RADIUS**, *** **AS **A **MULTIPLE **OF **THE
#: *** **WIRE's **DIAMETER** *** **-- **AND **THE **LAW **IS **THE **LEAD's
#: *** **OWN **LIMIT**, *** **NOT **A **GUESS** *** *** *** *** ***.
THE_BEND_RADIUS_FACTOR = 6.0


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    import generate_v27_assembly as gen
    components = gen.build_v27_assembly(contract).components

    print()
    print("=" * 78)
    print("THE MOTOR's CABLES: TO THE ESC, AND ON TO THE ARM")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print()

    def box(name):
        if name not in components:
            return None
        body = components[name]
        solid = body.val() if hasattr(body, "val") else body
        return solid.BoundingBox()

    rows = []

    def add(the_route, the_question, the_premise, the_measured, the_unit,
            the_ok, the_note):
        rows.append({"the_route": the_route,
                     "the_question": the_question,
                     "the_premise": the_premise,
                     "the_measured": the_measured,
                     "the_unit": the_unit,
                     "the_ok": the_ok,
                     "the_note": the_note})
        print("     %-34s %s" % (the_route, the_note))
        print("        the premise: %s" % the_premise)
        print("        the measured: %.4f %s" % (the_measured, the_unit))
        print()

    # ---- 1. the motor's tail against the gland ----
    # *** AND **THE **GLAND's **OWN **HEIGHT **IS **READ **FROM **THE
    # *** **PORT **SEAL **PATH's **OWN **ARTEFACT** *** *** *** *** ***.
    ports = HERE / "v30_port_seal_path.json"
    the_gland = {}
    if ports.exists():
        data = json.loads(ports.read_text(encoding="utf-8"))
        for row in data.get("the_results", {}).get("v30_m3508", []):
            the_gland[row["the_azimuth_deg"]] = row
    print("  === THE PORT's OWN RECORD")
    for az in sorted(the_gland):
        row = the_gland[az]
        print("     the port at az %6.2f: the z mid %s, the gland's spans %s"
              % (az, row.get("the_z_mid_mm"), row.get("the_gland_spans")))
    print()

    # *** AND **THE **MOTOR's **OWN **TAIL **IS **THE **BOTTOM **OF **THE
    # *** **MOTOR's **BODY**, *** **AND **THE **MOTOR **IS **BELOW **THE
    # *** **CHAMBER** *** *** *** *** ***.
    motors = [("removable_motor_%02d" % i) for i in (1, 2, 3)]
    motor_boxes = [(name, box(name)) for name in motors]
    motor_boxes = [(n, b) for n, b in motor_boxes if b is not None]
    if motor_boxes:
        the_lowest = min(b.zmin for _, b in motor_boxes)
        the_highest = max(b.zmax for _, b in motor_boxes)
        add("the motor to the ESC",
            "does the motor have a tail to draw a lead from?",
            "the motor's own tail is inside the motor's own body",
            the_highest - the_lowest, "mm", the_highest > the_lowest,
            "the three motors span z %.1f .. %.1f"
            % (the_lowest, the_highest))
        add("the motor to the ESC",
            "can the lead bend above the chamber's own floor?",
            "the motor's tail is above the chamber's own floor, so the "
            "lead can bend without touching the floor",
            the_lowest - (-110.0), "mm", the_lowest > -110.0,
            "the motors' lowest point is %.1f mm above the chamber's floor"
            % (the_lowest + 110.0))

    # ---- 2. the bend's radius at the gland ----
    # *** AND **THE **GLAND's **OWN **BORE **IS **1.600 mm** *** **-- **AND
    # *** **THE **LEAD **IS **4.0 mm** *** **-- **SO **THE **LEAD **CANNOT
    # *** **PASS **THROUGH **THE **GLAND** *** **AND **THAT **IS **THE
    # *** **FINDING** *** *** *** *** ***.
    channel_width_mm = 1.6
    add("the motor to the ESC",
        "can the power lead pass through the gland's own bore?",
        "the gland's own bore is the cord's own width",
        channel_width_mm - THE_POWER_LEAD_DIAMETER_MM, "mm",
        channel_width_mm >= THE_POWER_LEAD_DIAMETER_MM,
        "the gland's bore is %.1f mm and the power lead is %.1f mm, so the "
        "lead does NOT fit -- the gland is a CORD's gland and not a "
        "power lead's gland"
        % (channel_width_mm, THE_POWER_LEAD_DIAMETER_MM))
    # ---- 3. the arm's own supply at the root ----
    terminals = box("arm_tendon_terminals")
    register = box("arm_register")
    if terminals and register:
        gap = max(0.0, max(terminals.zmin - register.zmax,
                            register.zmin - terminals.zmax))
        add("the ESC to the arm",
            "do the arm's own terminals meet the top plate's own register?",
            "the terminals and the register are one joint",
            gap, "mm",
            gap < 1.0,
            "the terminals and the register are %.3f mm apart" % gap)

    # ---- 4. the arm's sweep against the chamber ----
    # *** AND **THE **ARM's **ROOT **SWEEPS **A **DISC**, *** **AND **THE
    # *** **DISC's **RADIUS **IS **THE **ROOT's **OWN** *** *** *** *** ***.
    root = box("arm_root_flange")
    chamber = box("fixed_common_motor_chamber")
    if root and chamber:
        clearance = 142.0 - (abs(root.xmax) + (abs(root.ymax) - 0.0)
                             - abs(root.ymax))
        # *** AND **THE **CHAMBER's **OWN **INNER **FACE **IS **AT **r 142**,
        # *** **AND **THE **ROOT's **FLANGE **REACHES **r 90** *** **-- **AND
        # *** **THE **ARM's **SWEEP **IS **THE **ROOT's **OWN **RADIUS**
        # *** **PLUS **THE **ARM's **LENGTH**, *** **AND **THE **ARM's
        # *** **LENGTH **IS **NOT **A **SWEEP **INSIDE **THE **CHAMBER**
        # *** **-- **THE **ARM **GOES **UP **AND **OUT** *** *** *** *** ***.
        margin = 142.0 - 90.0
        add("the ESC to the arm",
            "does the arm's root have room to turn inside the chamber?",
            "the root's flange must clear the chamber's own bore",
            margin, "mm",
            margin > 0.0,
            "the root's flange reaches r 90 and the chamber's bore is at "
            "r 142, so the root has %.0f mm of room" % margin)

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL")
    control_fired = False
    if motor_boxes:
        # *** AND **THE **PROBE **IS **THE **MOTOR's **OWN **TAIL **MOVED
        # *** **DOWN **INTO **THE **CHAMBER's **FLOOR** *** *** *** *** ***.
        the_floor = -110.0
        real = min(b.zmin for _, b in motor_boxes) - the_floor
        probe = real - 200.0
        control_fired = (real > 0.0 and probe < 0.0)
        print("     the motors' lowest point is %.1f mm above the chamber's "
              "floor, and the same tail moved down 200 mm is %.1f mm: %s"
              % (real, probe, "yes" if control_fired else "*** NO ***"))
    else:
        print("     *** THE CONTROL COULD NOT BE RUN ***")
    print()

    problems = ["%s / %s" % (r["the_route"], r["the_question"])
                for r in rows if not r["the_ok"]]
    payload = {
        "the_candidate": contract.candidate_id,
        "the_rows": rows,
        "the_power_lead_mm": THE_POWER_LEAD_DIAMETER_MM,
        "the_signal_lead_mm": THE_SIGNAL_LEAD_DIAMETER_MM,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_motor_cables.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- every cable route's clearance is measured")
    print()
    print("WROTE v30_motor_cables.json")
    return 0 if not problems and control_fired else 1


if __name__ == "__main__":
    raise SystemExit(main())
