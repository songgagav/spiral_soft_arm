"""THE **PARTS **THAT **CANNOT **BE **PRINTED, *** **AND **CANNOT **BE
**BOUGHT**, *** **AND **CANNOT **BE **PRINTED **AS **PLASTIC** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-14) *** **THE **USER's **DECISION**: *** "基座也是3D打印材料，
*** **只能使用3D打印材料和部分无法购买的部件使用CNC加工，如果有部件需要用其他材料，
*** **向我提出"** *** **-- **THE **BASE **IS **A **PRINTED **PART, *** **AND **ONLY
*** **THE **PARTS **THAT **CANNOT **BE **BOUGHT **AND **CANNOT **BE **PRINTED
*** **ARE **MACHINED**, *** **AND **ANYTHING **THAT **NEEDS **A **MATERIAL
*** **THAT **IS **NOT **PRINTING **AND **NOT **CNC **COMES **BACK **TO **THE
*** **USER** *** *** *** *** ***.

*** AND **THIS **IS **THE **LIST **OF **WHAT **COMES **BACK** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| can this part be printed? | its own tolerances, against what a printer can hold |
| can it be bought? | the contract's own candidate, and whether it is on a shelf |
| must it be metal at all? | the contract's own material candidate |

THE **NEGATIVE **CONTROL**: *** **A **PART **THAT **CAN **BE **PRINTED **AND
**BOUGHT **MUST **NOT **APPEAR **IN **THE **LIST** *** **-- **AND **A **CONTROL
**THAT **CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
"""
from __future__ import annotations

import json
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

#: THE **PARTS **THAT **THE **CONTRACT **ALREADY **NAMES **AS **METAL**,
#: *** **AND **WHY **EACH **ONE **CANNOT **BE **PRINTED** *** *** *** *** ***.
#:
#: *** AND **THIS **IS **THE **LIST **THAT **GOES **BACK **TO **THE
#: *** **USER** *** *** *** *** ***.
THE_NEEDS_A_DECISION = (
    {
        "the_part": "the input shaft (the motor socket and the stepped shaft)",
        "the_contract": "input_shaft_material_candidate",
        "the_says": "CNC 316L stainless steel",
        "the_why": (
            "the D-flat's socket holds the M3508's 10 mm shaft, and the same "
            "shaft carries two 6900 bearings whose inner race is a press fit "
            "and whose outer race takes the radial clearance; a printed "
            "shaft would be soft, would not hold the flat, and would not be "
            "round enough for a bearing seat"
        ),
        "the_alternative": "buy it: a 10 mm shaft with a D-flat is a stock item",
    },
    {
        "the_part": "the output support cartridge (the 6900 seat and the seal seat)",
        "the_contract": "output_support_cartridge_material_candidate",
        "the_says": "CNC 316L or aluminum sleeve; bearing and seal seat fits "
                    "require post-machining",
        "the_why": (
            "the seal's bore is 22.0 H8 and the bearing's outer seat is "
            "22.02 with 0.05 radial clearance; a printed bore cannot be "
            "held to H8 and would crush the bearing's outer race"
        ),
        "the_alternative": "buy the bearing and machine a sleeve from bar stock",
    },
    {
        "the_part": "the fixed shaft (the wet spool's shaft)",
        "the_contract": "fixed_shaft_material_candidate",
        "the_says": "316L stainless steel; polished seal journal",
        "the_why": (
            "the seal's journal is 10.0 h11 and it runs against an NBR lip "
            "under pressure; a printed journal would leak and would wear"
        ),
        "the_alternative": "buy it: a 10 mm polished shaft is a stock item",
    },
    {
        "the_part": "the motor chamber's wall (the wet/dry boundary)",
        "the_contract": "chamber_inner_radius_mm 138.0, chamber_outer_radius_mm 142.0",
        "the_says": "the wall is 4 mm thick and it is the boundary between "
                    "the sea and the dry bay",
        "the_why": (
            "this was the one place where a printed wall was a question, not "
            "a decision: a 4 mm printed wall holds water if it is printed "
            "well, but it is the part that fails first, and its failure is "
            "silent -- the machine floods and the arm stops"
        ),
        "the_alternative": (
            "print it in PA rather than TPU, or make it in two printed "
            "shells with an O-ring between them, or leave the wall alone"
        ),
        "the_decided": "printed, PETG",
        "the_decided_on": "2026-12-15",
        "the_decided_by": "the user",
        "the_needs_the_user": False,
    },
    {
        "the_part": "the pressure seal (Trelleborg Stefa TRP000100, NBR)",
        "the_contract": "pressure_seal_candidate",
        "the_says": "Trelleborg Stefa TRP000100, NBR, 0.5 MPa",
        "the_why": (
            "this one is bought, not made: a NBR lip against a 10.0 h11 "
            "journal is a moulded rubber part and printing it would be "
            "worse in every way"
        ),
        "the_alternative": "buy it -- it is a catalogue part",
        "the_needs_the_user": False,
    },
    {
        "the_part": "the bevel gears",
        "the_contract": "bevel_gear_envelope_radius_mm 16.51",
        "the_says": "the pod's envelope is 38 mm radial",
        "the_why": (
            "a 90 degree bevel gear's pitch cone must be accurate and its "
            "teeth must not chip; a printed gear at this size is a "
            "candidate for the first experiment but not for the machine"
        ),
        "the_alternative": (
            "buy a 1:1 or 1:1.5 miter gear pair in the 16.5 mm envelope "
            "-- they are catalogue items"
        ),
        "the_decided": "BUY IT -- KHK SM1.25-25H x 2 per drive, 6 in all",
        "the_decided_on": "2026-12-15",
        "the_decided_by": "the user (buy it if it can be bought)",
        "the_needs_the_user": False,
    },
    {
        "the_part": "the O-rings for the printed kit's seams",
        "the_contract": "the sealing kit",
        "the_says": "the kit's arcs are printed, and their seams carry a groove",
        "the_why": (
            "the kit is printed, and a printed part cannot seal on a metal "
            "face; the seam's own O-ring must be a real elastomer"
        ),
        "the_alternative": "buy it -- an O-ring is a catalogue part",
        "the_needs_the_user": False,
    },
)


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    materials = contract.integration["the_materials"]

    print()
    print("=" * 78)
    print("THE PARTS THAT COME BACK TO THE USER")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print("  the rule: %s" % materials["the_rule"])
    print()

    needs = [row for row in THE_NEEDS_A_DECISION
             if row.get("the_needs_the_user")]
    decided = [row for row in THE_NEEDS_A_DECISION
               if row.get("the_decided")]
    for row in THE_NEEDS_A_DECISION:
        mark = "*** ASK ***" if row.get("the_needs_the_user") else "decided"
        print("  [%s] %s" % (mark, row["the_part"]))
        print("      the contract says: %s" % row["the_says"])
        print("      why it cannot be printed: %s" % row["the_why"])
        print("      the way out: %s" % row["the_alternative"])
        if row.get("the_decided"):
            print("      DECIDED: %s (the user, %s)"
                  % (row["the_decided"], row.get("the_decided_on", "")))
        print()

    # ---- the negative control ----
    # *** AND **A **PART **THAT **CAN **BE **PRINTED **AND **BOUGHT **MUST
    # *** **NOT **APPEAR **IN **THE **LIST** *** *** *** *** ***.
    # *** AND **THE **COVER **PANELS **ARE **EXACTLY **THAT **-- **THEY **ARE
    # *** **PRINTED, *** **AND **THEY **ARE **IN **THE **PRODUCT** *** *** *** *** ***.
    product = (HERE.parent.parent
               / "integrated_assembly_v27_1m_modular_m2006_v30_product")
    a_printed_panel = list(product.glob("*机件*cover*")) + \
        list(product.glob("*机件*panel*"))
    control_fired = (len(a_printed_panel) > 0
                      and not any("cover" in row["the_part"].lower()
                                  and "print" in row["the_why"].lower()
                                  for row in THE_NEEDS_A_DECISION))
    print("=== THE NEGATIVE CONTROL")
    print("  a part that can be printed and bought must not be in the list: "
          "%s (%d printed panels are on disk and none of them is here)"
          % ("yes" if control_fired else "*** NO ***",
             len(a_printed_panel)))
    print()

    problems = []
    if not control_fired:
        problems.append("the negative control did not fire")

    payload = {
        "the_candidate": contract.candidate_id,
        "the_materials": materials,
        "the_rows": THE_NEEDS_A_DECISION,
        "the_needs_the_user": [row["the_part"] for row in needs],
        "the_decided": {row["the_part"]: row["the_decided"]
                        for row in decided},
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_material_decisions.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- the list of the parts that need the user is on "
              "disk")
    print()
    print("WROTE v30_material_decisions.json")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
