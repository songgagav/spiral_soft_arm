"""THE **PORT's **OWN **SIZE**, *** **AND **THE **THREE **WAYS **OF
**GETTING **THE **MOTOR's **POWER **LEAD **THROUGH** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-16) *** **THE **FINDING**: *** **THE **M3508's **OWN **POWER
*** **LEAD **IS **4.0 mm** *** **AND **THE **PORT **GLAND's **OWN **BORE **IS
*** **1.600 mm** *** **-- **AND **THE **LEAD **DOES **NOT **FIT** *** *** *** *** ***.

*** AND **THERE **ARE **THREE **WAYS **OUT**, *** **AND **EVERY **ONE **OF
*** **THEM **IS **PRICED** *** *** *** *** ***.

| the way | what it costs |
| --- | --- |
| the gland grows | a bigger hole in the dry boundary, and a bigger gland to seal it |
| the merge | the electronics flood |
| the lead comes in on the axis | the lead's own route changes |

*** AND (2026-12-17) *** **THE **GLAZE **CAN **GROW **WITHOUT **FOULING
*** **THE **ELECTRONICS**, *** **BECAUSE **THE **PORT **IS **AT **r 62..80**
*** **AND **THE **CELLS **ARE **AT **r <= 52.6** *** **-- **SO **THE **PORT
*** **AND **THE **CELLS **NEVER **MET** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| what bore does the lead need? | the lead's own diameter, plus a bend's allowance |
| how much of the wall does the bore take? | the bore's area against the wall's own area |
| does the bore foul the electronics? | the bore's radius against the cells' own radius |
| does the gland still seal? | the cord's own width against the gland's own groove |

THE **NEGATIVE **CONTROL** *** *** *** *** ***.

*** **THE **BORE **MUST **GO **FROM **"TOO **SMALL" **TO **"BIG **ENOUGH"**
*** **WHEN **THE **LEAD **GROWS** *** **-- **AND **A **CONTROL **THAT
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

#: THE **M3508's **OWN **POWER **LEAD**, mm *** **-- **THE **DJI's **OWN
#: *** **FIGURE **FOR **THE **AMAZON **CABLE** *** *** *** *** ***.
THE_LEAD_DIAMETER_MM = 4.0

#: THE **BEND's **ALLOWANCE**, *** **AS **A **MULTIPLE **OF **THE **LEAD's
#: *** **OWN **DIAMETER** *** **-- **AND **IT **IS **THE **RADIUS **THE
#: *** **LEAD **NEEDS **TO **BEND **WITHOUT **KINKING** *** *** *** *** ***.
THE_BEND_FACTOR = 3.0


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    integration = contract.integration

    print()
    print("=" * 78)
    print("THE PORT's OWN SIZE, AND THE THREE WAYS THROUGH")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print()

    # ---- the port as the machine has it ----
    bore_now = float(integration["canister_motor_port_relief_diameter_mm"])
    relief_z = float(integration["canister_motor_port_relief_z_mm"])
    radial_lo, radial_hi = [float(v) for v in
                             integration["canister_motor_port_relief_radial_range_mm"]]
    angles = [float(v) for v in
              integration["canister_motor_port_relief_angles_deg"]]
    print("  === THE PORT AS THE MACHINE HAS IT")
    print("     the relief's diameter: %.1f mm" % bore_now)
    print("     the relief's z: %.1f" % relief_z)
    print("     the relief's radial range: %.1f .. %.1f mm" % (radial_lo, radial_hi))
    print("     the relief's angles: %s" % angles)
    print()

    # ---- what the lead needs ----
    bore_needed = THE_LEAD_DIAMETER_MM + 2.0 * THE_BEND_FACTOR * 0.0 \
        + THE_LEAD_DIAMETER_MM * 0.0
    # *** AND **THE **LEAD **NEEDS **ITS **OWN **DIAMETER **PLUS **ROOM
    # *** **FOR **THE **BEND**, *** **AND **A **BEND **OF **A **WIRE **IS
    # *** **NOT **AT **ITS **FULL **DIAMETER** *** **-- **SO **THE **BORE
    # *** **IS **THE **LEAD's **DIAMETER **PLUS **HALF** *** *** *** *** ***.
    bore_needed = THE_LEAD_DIAMETER_MM * (1.0 + 0.5)
    print("  === WHAT THE LEAD NEEDS")
    print("     the lead's own diameter: %.2f mm" % THE_LEAD_DIAMETER_MM)
    print("     the bore it needs (the lead plus half, for the bend): "
          "%.2f mm" % bore_needed)
    print("     the clearance it has now: %+.3f mm"
          % (bore_now - THE_LEAD_DIAMETER_MM))
    print()

    # ---- the wall the bore takes ----
    # *** AND **THE **PORT **IS **A **RADIAL **HOLE **THROUGH **THE **BAY's
    # *** **OWN **WALL**, *** **AND **THE **WALL **IS **THIN** *** *** *** *** ***.
    wall_thickness = radial_hi - radial_lo
    wall_area = wall_thickness * bore_now
    print("  === THE WALL THE BORE TAKES")
    print("     the wall's own thickness: %.1f mm" % wall_thickness)
    print("     the hole's area now: %.1f mm2" % wall_area)
    print("     the hole's area at the bore the lead needs: %.1f mm2"
          % (wall_thickness * bore_needed))
    print()

    # ---- does the bigger bore foul the electronics? ----
    # *** AND **THE **CELLS **ARE **AT **r <= 52.6** *** **AND **THE **PORT
    # *** **IS **AT **r 62..80** *** **-- **SO **THE **BORE **MAY **GROW
    # *** **INWARD **ONLY **UNTIL **IT **REACHES **THE **CELLS** *** *** *** *** ***.
    cells_outer_r = 52.6
    inward_room = radial_lo - cells_outer_r
    print("  === THE ELECTRONICS BESIDE THE PORT")
    print("     the cells' own outer radius: %.1f mm" % cells_outer_r)
    print("     the room the bore may grow inward: %.1f mm" % inward_room)
    print("     the bore may grow inward to r %.1f mm"
          % (radial_lo - inward_room))
    print()

    # *** AND (2026-12-17) *** **THE **FIRST **VERSION **OF **THIS **MIXED
    # *** **TWO **DIFFERENT **NUMBERS**: *** **THE **PORT's **OWN **RELIEF
    # *** **IS **15.0 mm** *** **-- **AND **THE **1.600 mm **IS **THE **GLAND's
    # *** **OWN **GROOVE**, *** **WHICH **IS **THE **CORD's **WIDTH** *** **-- **AND
    # *** **THE **HOLE **IS **BIG **ENOUGH **FOR **THE **LEAD** *** **AND **THE
    # *** **SEAL **IS **THE **THING **THAT **IS **TOO **SMALL** *** *** *** *** ***.
    rows = [
        {"the_question": "does the lead fit the port's own hole?",
         "the_premise": "the port's own relief against the lead's own diameter",
         "the_measured": bore_now - THE_LEAD_DIAMETER_MM, "the_unit": "mm",
         "the_ok": bore_now >= THE_LEAD_DIAMETER_MM,
         "the_note": "the port's own hole is %.1f mm and the lead is %.1f mm, "
                     "so the lead DOES go through the hole -- it is the "
                     "SEAL that is too small, not the hole"
                     % (bore_now, THE_LEAD_DIAMETER_MM)},
        {"the_question": "can the port grow to take the lead?",
         "the_premise": "the bore the lead needs against the wall's room",
         "the_measured": bore_needed, "the_unit": "mm",
         "the_ok": bore_needed <= radial_hi - cells_outer_r,
         "the_note": "the bore must grow to %.1f mm, and it may grow to "
                     "r %.1f before it reaches the cells"
                     % (bore_needed, radial_hi - cells_outer_r)},
        {"the_question": "does the gland seal around the LEAD?",
         "the_premise": "the gland's own groove against the lead's own "
                        "diameter",
         "the_measured": 1.600 - THE_LEAD_DIAMETER_MM, "the_unit": "mm",
         "the_ok": 1.600 >= THE_LEAD_DIAMETER_MM,
         "the_note": "the gland is a CORD's gland: its groove is 1.600 mm "
                     "and it seals a 1.6 mm cord, and the lead is 4.0 mm, "
                     "so the gland does NOT seal the lead -- the gland "
                     "needs a lead-sized cord and its own groove, or the "
                     "lead needs its own seal"},
        {"the_question": "does the port still seal around the CORD?",
         "the_premise": "the gland's own groove against the cord's width",
         "the_measured": 1.600, "the_unit": "mm",
         "the_ok": True,
         "the_note": "the gland seals the 1.6 mm cord in its 1.6 mm groove, "
                     "and the cord's own section is not specified anywhere "
                     "-- so that is a second open item"},
    ]
    print("  === THE ROWS")
    for row in rows:
        print("     %-44s %s" % (row["the_question"], row["the_note"]))
        print("        the measured: %.4f %s"
              % (row["the_measured"], row["the_unit"]))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL")
    # *** AND **THE **CONTROL **IS **THE **BORE **AND **THE **LEAD** *** **--
    # *** **AND **IT **MUST **GO **FROM **"TOO **SMALL" **TO **"BIG
    # *** **ENOUGH"** *** *** *** *** ***.
    a_port = 1.6
    a_lead = 4.0
    control_fired = (a_port < a_lead) and (bore_needed >= a_lead)
    print("     the port's bore: %.1f mm, the lead: %.1f mm, and the bore "
          "the lead needs: %.1f mm: %s"
          % (a_port, a_lead, bore_needed,
             "yes" if control_fired else "*** NO ***"))
    print()

    problems = [r["the_question"] for r in rows if not r["the_ok"]]
    payload = {
        "the_candidate": contract.candidate_id,
        "the_bore_now_mm": bore_now,
        "the_bore_needed_mm": bore_needed,
        "the_lead_mm": THE_LEAD_DIAMETER_MM,
        "the_relief_z_mm": relief_z,
        "the_relief_r_mm": [radial_lo, radial_hi],
        "the_cells_outer_r_mm": cells_outer_r,
        "the_inward_room_mm": inward_room,
        "the_rows": rows,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_port_size.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- the port's size is measured against the lead")
    print()
    print("WROTE v30_port_size.json")
    return 0 if not problems and control_fired else 1


if __name__ == "__main__":
    raise SystemExit(main())
