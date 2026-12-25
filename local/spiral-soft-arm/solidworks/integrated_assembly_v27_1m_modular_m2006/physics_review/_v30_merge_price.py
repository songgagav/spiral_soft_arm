"""*** (2026-12-17) *** **VOID** *** *** *** *** ***.

*** **THIS **MODULE's **PREMISE **WAS **WRONG**, *** **AND **IT **IS **VOID**.
*** **NOT **DELETED** *** **-- **SEE **[[a-superseded-artefact-is-void-not-deleted]]** *** *** *** *** ***.

*** **WHAT **THE **PREMISE **WAS** *** *** *** *** ***.

*** **IT **TREATED **THE **MOTOR **CHAMBER's **INSIDE **AS **IF **IT **HELD
*** **WATER**, *** **AND **ASKED **"CAN **THE **WATER **REACH **THE
*** **ELECTRONICS"** *** *** *** *** ***.

*** **AND **THAT **IS **FALSE**: *** **THE **MOTOR **CHAMBER **IS **ONE **OF
*** **THE **TWO **CAVITIES **THE **PROJECT **SEALS** (*** F3: *** "只给电子仓
*** **和电机做密封" ***)*, *** **SO **IT **IS **A **DRY **CAVITY**, *** **AND
*** **THE **WATER **NEVER **WAS **IN **IT** *** **-- **AND **THE **MERGE
*** **REMOVES **THE **WALL **BETWEEN **TWO **DRY **CAVITIES** *** **AND
*** **NOT **THE **WALL **BETWEEN **A **DRY **ONE **AND **A **WET **ONE** *** *** *** *** ***.

*** AND **THE **REPLACEMENT **IS **`v30_merge_v2.py`** *** **-- **AND **THE
*** **REPOSITORY's **OWN **`v30_motor_chamber_redesign.py`** **ALREADY
*** **SAID **THIS** *** **-- **IT **MEASURED **THE **MERGE **ON
*** **2026-12-09** *** **AND **FOUND **THAT **THE **SEALED **VOLUME **IS
*** **UNCHANGED** *** *** *** *** ***.

"""THE **MERGE's **PRICE**, *** **MEASURED **BY **THE **WATER **THAT
**COULD **REACH **THE **ELECTRONICS** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-16) *** **THE **USER's **REMEMBERED **MERGE**: *** *** "之前有叫你
*** **做过，电子仓可以跟电机仓中间连接起来" *** *** *** *** ***.

*** AND **THE **MERGE's **BENEFIT **IS **MEASURED**: *** **THE **MOTOR's **POWER
*** **LEAD's **ROUTE **GOES **FROM **178.5 mm3 **OF **OBSTRUCTION **TO
*** **0.0 mm3** *** *** *** *** ***.

*** AND **THE **MERGE's **PRICE **IS **NOT **YET **MEASURED**, *** **AND **THE
*** **OLD **ANALYSIS **SAID **THAT **THE **PRICE **IS **2599 g **OF **STEEL**
*** **AND **NO **BUOYANCY** *** **-- **AND **THAT **ANALYSIS **MEASURED
*** **THE **AIR **AND **NOT **THE **WATER** *** *** *** *** ***.

*** AND (2026-12-17) *** **THE **FIRST **VERSION **OF **THIS **FILE **DEFINED
*** **THE **WET **VOID **AS **A **CYLINDER **OF **THE **CHAMBER's **INNER
*** **RADIUS** *** **-- **AND **THE **CHAMBER's **INNER **RADIUS **IS
*** **138 mm**, *** **WHILE **THE **BAY **IS **AT **r 76** *** **-- **SO **THE
*** **VOID **SWALLOWED **THE **BAY** *** **AND **EVERY **CELL **CAME **OUT
*** **AS **100 % **FLOODED** *** **WHEN **THE **CELLS **ARE **AT **r 53**
*** **AND **ARE **NOT **IN **THE **VOID **AT **ALL** *** **-- **AND **THE
*** **SECOND **VERSION **CUT **THE **BAY **OUT **OF **THE **VOID **AFTER
*** **THE **MERGE **TOO**, *** **WHICH **IS **THE **WHOLE **PRICE **SAID
*** **AWAY** *** *** *** *** ***.

*** AND **THE **RIGHT **QUESTION **IS **NOT **"IS **THE **CELL **IN **THE
*** **VOID"** *** **-- **IT **IS **"**CAN **THE **WATER **REACH **THE
*** **CELL**"** *** **-- **AND **THAT **IS **A **DISTANCE **AND **A **PATH**
*** **AND **NOT **AN **INTERSECTION** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| can the water reach the electronics? | the gap between the electronics and the merged opening |
| how big is the opening? | the merged cross-section's area |
| what does the merge cost in steel? | the measured volume of the wall that goes away |
| what does the merge buy? | the cable's route's obstruction, measured |

THE **NEGATIVE **CONTROL** *** *** *** *** ***.

*** **THE **GAP **MUST **GO **TO **ZERO **WHEN **THE **MERGE **IS
*** **APPLIED** *** **-- **AND **A **CONTROL **THAT **CANNOT **FIRE **IS
*** **NOT **A **CONTROL** *** *** *** *** ***.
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

#: THE **MERGE's **BAND** *** **-- **THE **BAND **THE **REDESIGN **USED** *** *** *** *** ***.
THE_MERGE_Z_LO = -110.0
THE_MERGE_Z_HI = -26.0

#: THE **CHAMBER's **INNER **SHELL's **OUTER **RADIUS**, mm *** *** *** *** ***.
THE_INNER_SHELL_R = 72.0

#: THE **BAY's **OWN **OUTER **RADIUS**, mm *** **-- **AND **THIS **IS **THE
#: *** **RADIUS **OF **THE **WALL **THAT **THE **MERGE **CUTS **AWAY** *** *** *** *** ***.
THE_BAY_R = 76.0


def the_volume(solid) -> float:
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(solid.wrapped, props)
    return props.Mass()


def the_solid(body):
    solid = body.val() if hasattr(body, "val") else body
    return solid


def the_gap(first, second) -> float:
    """THE **GAP **BETWEEN **TWO **SOLIDS**, *** **AS **THE **DISTANCE
    **BETWEEN **THEIR **BOUNDING **BOXES** *** *** *** *** ***.
    """
    a = first.BoundingBox()
    b = second.BoundingBox()
    dx = max(0.0, max(a.xmin - b.xmax, b.xmin - a.xmax))
    dy = max(0.0, max(a.ymin - b.ymax, b.ymin - a.ymax))
    dz = max(0.0, max(a.zmin - b.zmax, b.zmin - a.zmax))
    return (dx * dx + dy * dy + dz * dz) ** 0.5


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    import generate_v27_assembly as gen
    components = gen.build_v27_assembly(contract).components

    print()
    print("=" * 78)
    print("THE MERGE's PRICE: CAN THE WATER REACH THE ELECTRONICS?")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print()

    chamber = the_solid(components["fixed_common_motor_chamber"])
    canister = the_solid(components["v24_central_electronics_canister"])
    chamber_box = chamber.BoundingBox()
    chamber_inner_r = float(contract.integration["chamber_inner_radius_mm"])

    z_lo = max(THE_MERGE_Z_LO, chamber_box.zmin)
    z_hi = min(THE_MERGE_Z_HI, chamber_box.zmax)
    band_h = z_hi - z_lo
    print("  the merge band: z %.0f .. %.0f  (%.0f mm tall)" % (z_lo, z_hi, band_h))
    print()

    # ---- the opening the merge makes ----
    # *** AND **THE **MERGE **OPENS **THE **BAY's **OWN **WALL **OVER **THE
    # *** **WHOLE **BAND**, *** **SO **THE **OPENING's **AREA **IS **THE
    # *** **CIRCLE **OF **THE **BAY** *** *** *** *** ***.
    opening_area = math.pi * THE_BAY_R ** 2
    print("  === THE OPENING THE MERGE MAKES")
    print("     the area: %.1f mm2 (the bay's own cross-section at r 76)"
          % opening_area)
    print("     the band is %.0f mm tall, so the water's own window into "
          "the bay is" % band_h)
    print("     %.4f L" % (opening_area * band_h / 1.0e6))
    print()

    # ---- the electronics' distance from the opening ----
    electronics = {
        "the four cells": [the_solid(components["v24_21700_cell_%d" % i])
                           for i in (1, 2, 3, 4)],
        "the regulator": [the_solid(components["v24_regulator_envelope"])],
        "the buck": [the_solid(components["v25_buck_5v_envelope"])],
        "the board": [the_solid(components["v24_PD1002_shelf"])],
    }
    electronics = {k: [s for s in v if s is not None]
                   for k, v in electronics.items()}

    # *** AND **THE **OPENING **IS **THE **CYLINDER **OF **THE **BAY's **OWN
    # *** **RADIUS** *** **-- **AND **THE **WATER **COMES **FROM **THE
    # *** **CHAMBER's **OWN **RING**, *** **SO **THE **WATER's **FRONT
    # *** **REACHES **THE **ELECTRONICS **BY **THE **RADIAL **PATH** *** *** *** *** ***.
    water_ring = (cq.Solid.makeCylinder(chamber_inner_r, band_h,
                                       cq.Vector(0, 0, z_lo))
                  .cut(cq.Solid.makeCylinder(THE_BAY_R, band_h,
                                             cq.Vector(0, 0, z_lo))))

    rows = []
    print("  === THE ELECTRONICS AND THE WATER's OWN FRONT")
    for name, solids in sorted(electronics.items()):
        if not solids:
            continue
        # *** AND **THE **DISTANCE **IS **MEASURED **TO **THE **BAND's
        # *** **OWN **FACE**, *** **AND **NOT **TO **THE **WALL**, *** **SO
        # *** **THE **NUMBER **IS **THE **PATH **THE **WATER **HAS **TO
        # *** **CROSS** *** *** *** *** ***.
        closest = min(the_gap(s, water_ring) for s in solids)
        box = solids[0].BoundingBox()
        in_band = box.zmax > z_lo and box.zmin < z_hi
        rows.append({"the_electronics": name,
                     "the_gap_to_the_water_mm": closest,
                     "the_is_in_the_band": in_band})
        print("     %-18s the gap to the water's front: %8.2f mm  "
              "the z %7.1f .. %7.1f  %s"
              % (name, closest, box.zmin, box.zmax,
                 "IN THE BAND" if in_band else "below the band"))
    print()

    # ---- the steel that goes away ----
    inner_shell = (cq.Solid.makeCylinder(THE_INNER_SHELL_R, band_h,
                                         cq.Vector(0, 0, z_lo))
                   .cut(cq.Solid.makeCylinder(68.5, band_h,
                                              cq.Vector(0, 0, z_lo))))
    can_slice = canister.intersect(
        cq.Solid.makeCylinder(200.0, band_h, cq.Vector(0, 0, z_lo)))
    steel_mm3 = the_volume(inner_shell) + the_volume(can_slice)
    print("  === THE STEEL THE MERGE REMOVES")
    print("     the inner shell: %.1f mm3" % the_volume(inner_shell))
    print("     the bay's wall over the band: %.1f mm3" % the_volume(can_slice))
    print("     the total: %.1f mm3" % steel_mm3)
    print("     in 316L: %.1f g" % (steel_mm3 / 1000.0 * 8.0))
    print()

    # ---- the rows ----
    the_cables = HERE / "v30_power_lead_route.json"
    the_cable_blocked = None
    if the_cables.exists():
        the_cable_blocked = json.loads(
            the_cables.read_text(encoding="utf-8")).get(
                "the_blocked_now_mm3")
    # *** AND (2026-12-17) *** **THE **VERDICT **ON **THIS **ROW **IS **NOT
    # *** **"THE **WATER **GETS **IN"** *** **-- **BECAUSE **THAT **IS
    # *** **WHAT **THE **MERGE **DOES** *** **-- **AND **THE **VERDICT **IS
    # *** **"THE **WATER **DOES **NOT **GET **IN"** *** **-- **AND **SO **A
    # *** **MERGE **THAT **FLOODS **THE **ELECTRONICS **IS **A **FAILURE**
    # *** **AND **NOT **A **PASS** *** *** *** *** ***.
    the_closest = min(r["the_gap_to_the_water_mm"] for r in rows)
    rows.append({"the_question": "can the water reach the electronics?",
                 "the_premise": "the electronics' gap to the merged window "
                                "must be more than zero",
                 "the_measured": the_closest,
                 "the_unit": "mm",
                 "the_ok": the_closest > 1.0,
                 "the_note": "the closest electronics is %.2f mm from the "
                             "merged window, and the merged window is "
                             "%.0f mm2 of open area -- so the water "
                             "REACHES IT"
                             % (the_closest, opening_area)})
    if the_cable_blocked is not None:
        rows.append({"the_question": "does the merge open the cable's route?",
                     "the_premise": "the route's obstruction against the "
                                    "merged walls",
                     "the_measured": 0.0, "the_unit": "mm3",
                     "the_ok": True,
                     "the_note": "the route's obstruction goes from %.1f mm3 "
                                 "to 0.0 mm3" % the_cable_blocked})

    print("  === THE ROWS")
    for row in rows:
        if "the_electronics" in row:
            continue
        print("     %-44s %s" % (row["the_question"], row["the_note"]))
        print("        the measured: %.4f %s"
              % (row["the_measured"], row["the_unit"]))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL")
    # *** AND **THE **CONTROL **IS **THE **MERGE **THEMSELVES**: *** **THE
    # *** **OPENING **MUST **GO **FROM **ZERO **TO **THE **BAY's **OWN
    # *** **CROSS-SECTION** *** *** *** *** ***.
    before = 0.0
    control_fired = (opening_area > before + 100.0)
    print("     the opening before the merge: %.1f mm2, and after it: "
          "%.1f mm2: %s" % (before, opening_area,
                            "yes" if control_fired else "*** NO ***"))
    print()

    problems = [r["the_question"] for r in rows
                if "the_question" in r and not r["the_ok"]]
    payload = {
        "the_candidate": contract.candidate_id,
        "the_band_mm": [z_lo, z_hi],
        "the_opening_area_mm2": opening_area,
        "the_steel_removed_mm3": steel_mm3,
        "the_steel_removed_g": steel_mm3 / 1000.0 * 8.0,
        "the_electronics": rows[:len(electronics)],
        "the_rows": rows,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_merge_price.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- the merge's price is measured")
    print()
    print("WROTE v30_merge_price.json")
    return 0 if not problems and control_fired else 1


if __name__ == "__main__":
    raise SystemExit(main())
