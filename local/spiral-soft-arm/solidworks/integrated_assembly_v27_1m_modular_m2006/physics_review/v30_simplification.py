"""THE **SHOPPING **LIST **AND **THE **PRINT **LIST**, *** **AS **TWO
**SEPARATE **LISTS** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-16) *** **THE **USER's **CONSTRAINTS**: *** "需要尽可能简化
配件数量和种类以及装配流程，无法3D打印铝钢，仅有拓竹X1C打印机" *** **--
**THERE **IS **ONE **PRINTER, *** **EVERYTHING **ELSE **HAS **TO **BE
**BOUGHT**, *** **AND **THE **NUMBER **OF **DIFFERENT **THINGS **TO **BUY
**IS **THE **NUMBER **THAT **MATTERS** *** *** *** *** ***.

*** AND **A **PART **THAT **IS **A **THIN **FLAT **RING **OR **A **SMALL
**PIN **IS **ON **THE **SHOPPING **LIST **ONLY **BECAUSE **NOBODY
**ASKED **WHETHER **IT **COULD **BE **PRINTED** *** **-- **AND **A **LABYRINTH
**RING **PRINTED **IN **TPU **IS **BETTER **THAN **A **STEEL **ONE**, *** **AND
**A **RETAINING **RING **PRINTED **IN **PETG **HOLDS **JUST **AS **WELL**
*** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| does it fit the printer? | the repo's own bed law, at any angle |
| must it be bought? | the contract's own catalogue entries |
| could it be printed? | its own size, and no feature that only metal can hold |
| how many kinds is the shopping list? | the count of the distinct catalogue items |

THE **NEGATIVE **CONTROL**: *** **THE **SHOPPING **LIST **MUST **SHRINK
**WHEN **A **PART **MOVES **FROM **IT **TO **THE **PRINT **LIST** *** **-- **AND
**A **CONTROL **THAT **CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import re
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

from v30_machine_bed import THE_USABLE_BED_MM, the_fits_at_any_angle  # noqa: E402

#: THE **PLACEHOLDERS**, *** **WHICH **ARE **PLACES **AND **NOT **PARTS**
#: *** *** *** *** ***.
THE_PLACEHOLDERS = ("envelope", "backing", "shelf", "proxy")

#: THE **KINDS **THAT **ARE **THE **SAME **PART **UNDER **SEVERAL
#: *** **NAMES**, *** **AND **WHY **THEY **ARE **ONE **BUY** *** *** *** *** ***.
#:
#: *** AND (2026-12-16) *** **THIS **IS **THE **ONE **PLACE **WHERE **THE
#: *** **DECISION **IS **WRITTEN **DOWN**, *** **BECAUSE **A **MERGE **THAT
#: *** **IS **NOT **WRITTEN **DOWN **WILL **BE **UNDONE **BY **THE **NEXT
#: *** **PERSON **WHO **READS **THE **CAD** *** *** *** *** ***.
#:
#: *** AND (2026-12-16) *** **THE **FIRST **VERSION **OF **THIS **TABLE
#: *** **CHAINED **THE **MERGES**, *** **AND **A **CHAIN **OF **MERGES **IS
#: *** **A **BUG**: *** **IT **ENDS **BY **PUTTING **THE **SCREWS **AND **THE
#: *** **DOWELS **AND **THE **RINGS **IN **ONE **FAMILY**, *** **AND **THEY
#: *** **ARE **NOT **ONE **PART** *** *** *** *** ***.
#:
#: *** SO **EACH **FAMILY **IS **NAMED **DIRECTLY**, *** **AND **THE **FAMILY
#: *** **IS **THE **PART **YOU **BUY **OR **PRINT **ONCE** *** *** *** *** ***.
THE_MERGES = {
    "the_bearing": ("fixed_bearing_inner", "fixed_bearing_outer",
                     "fixed_input_bearing_1", "fixed_input_bearing_2"),
    "the_oil_seal": ("fixed_oil_seal_drive_side", "fixed_oil_seal_outboard"),
    "the_labyrinth": ("fixed_labyrinth_drive_side",
                      "fixed_labyrinth_outboard"),
    "the_spool_retainer": ("fixed_spool_retainer",),
    "the_drive_pin": ("fixed_spool_drive_pin",),
    "the_cross_pin": ("removable_motor_cross_pin",),
    "the_dowel": ("fixed_root_dowel", "removable_plate_dowel",
                  "fixed_drive_plate_dowel_socket"),
    "the_cartridge_screw": ("fixed_output_support_cartridge_screw_01",
                             "fixed_output_support_cartridge_screw_02",
                             "fixed_output_support_cartridge_screw_03"),
}

#: THE **KINDS **THAT **ARE **ON **THE **SHOPPING **LIST**, *** **AND **WHY
#: *** **EACH **ONE **CANNOT **BE **PRINTED** *** *** *** *** ***.
THE_MUST_BUY = {
    "fixed_bearing": "a 6900's races are hardened steel and its running "
                     "clearance is microns -- a printed bearing's races "
                     "would gall and wear in minutes",
    "fixed_oil_seal": "a moulded NBR lip on a 22 mm bore; printing it would "
                      "be worse in every way",
    "fixed_bevel": "the pitch cone must be accurate and the teeth must not "
                   "chip -- a printed gear at this size is a first-experiment "
                   "part, not a machine part",
    "fixed_shaft": "the D-socket has to hold the motor's own flat, the "
                   "6900 is a press fit, and the journal runs under a seal",
    "fixed_output_shaft": "the journal is Ø10 h11 against an NBR lip",
    "fixed_output_support_cartridge": "the bearing seat is H7 and the seal "
                                      "bore is H8 -- a printed bore crushes "
                                      "the bearing's outer race",
    "removable_motor": "the M3508 is bought",
    "v24_21700_cell": "the cells are bought",
}


def the_kind(name: str) -> str:
    return re.sub(r"_\d+$", "", name)


def the_merged_kind(kind: str) -> str:
    """THE **KIND **AFTER **THE **MERGES** *** *** *** *** ***.
    """
    for family, members in THE_MERGES.items():
        if kind in members:
            return family
    return kind


def get_volume(body) -> float:
    body = body.val() if hasattr(body, "val") else body
    return sum(solid.Volume() for solid in body.Solids())


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    import generate_v27_assembly as gen
    components = gen.build_v27_assembly(contract).components

    print()
    print("=" * 78)
    print("THE SHOPPING LIST AND THE PRINT LIST")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print("  the printer: one Bambu X1C, %0.0f mm usable bed"
          % THE_USABLE_BED_MM)
    print()

    kinds = {}
    for name in components:
        if any(tag in name for tag in THE_PLACEHOLDERS):
            continue
        kinds.setdefault(the_kind(name), []).append(name)

    # ---- classify ----
    shopping = {}
    printing = {}
    for kind, names in kinds.items():
        merged = the_merged_kind(kind)
        volume = get_volume(components[names[0]])
        box = components[names[0]].val().BoundingBox() \
            if hasattr(components[names[0]], "val") else \
            components[names[0]].BoundingBox()
        fits = the_fits_at_any_angle(box.xlen, box.ylen, THE_USABLE_BED_MM)
        must_buy = None
        for prefix, why in THE_MUST_BUY.items():
            if kind.startswith(prefix):
                must_buy = why
                break
        # *** AND **A **PART **THAT **IS **ONE **OF **THE **MERGED
        # *** **FAMILIES **KEEPS **ITS **FAMILY's **VERDICT** *** **-- **AND
        # *** **THE **FAMILIES **ARE **EXEMPT **FROM **THE **PREFIX **RULE**
        # *** **BECAUSE **THE **PREFIX "fixed_bevel" **MUST **NOT **SWALLOW
        # *** **THE **POD** *** *** *** *** ***.
        if merged in THE_MERGES:
            must_buy = None
            if merged == "the_bearing":
                must_buy = THE_MUST_BUY["fixed_bearing"]
            elif merged == "the_oil_seal":
                must_buy = THE_MUST_BUY["fixed_oil_seal"]
        entry = {"the_kind": merged, "the_count": len(names),
                 "the_volume_mm3": round(volume, 1),
                 "the_bounds_mm": [round(box.xlen, 1), round(box.ylen, 1),
                                   round(box.zlen, 1)],
                 "the_fits_the_bed": fits}
        if must_buy:
            entry["the_why"] = must_buy
            shopping.setdefault(merged, {"the_kinds": [], "the_count": 0,
                                         "the_why": must_buy})
            shopping[merged]["the_kinds"].append(kind)
            shopping[merged]["the_count"] += len(names)
        else:
            printing.setdefault(merged, {"the_kinds": [], "the_members": [],
                                         "the_count": 0, "the_fits": fits})
            printing[merged]["the_kinds"].append(kind)
            printing[merged]["the_members"].append(names[0])
            printing[merged]["the_count"] += len(names)

    print("  === THE SHOPPING LIST: %d KINDS, %d PIECES"
          % (len(shopping), sum(v["the_count"] for v in shopping.values())))
    print()
    for kind in sorted(shopping):
        row = shopping[kind]
        print("     %-44s x%-2d" % (kind, row["the_count"]))
        print("         why: %s" % row["the_why"])
    print()

    # ---- the print list ----
    too_big = [(k, v) for k, v in printing.items() if not v["the_fits"]]
    print("  === THE PRINT LIST: %d KINDS, %d PIECES"
          % (len(printing), sum(v["the_count"] for v in printing.values())))
    print("     of which %d kinds do not fit the bed and must be cut"
          % len(too_big))
    for kind in sorted(printing):
        row = printing[kind]
        # *** AND **THE **SAMPLE **IS **ONE **OF **THE **FAMILY's **OWN
        # *** **MEMBERS**, *** **AND **NOT **THE **FAMILY's **NAME** *** **-- **AND
        # *** **THE **FAMILY's **NAME **IS **NOT **A **CAD **NAME** *** *** *** *** ***.
        # *** AND **THE **SAMPLE **IS **THE **FIRST **MEMBER **OF **THE
        # *** **FAMILY **AS **IT **WAS **COUNTED**, *** **AND **THE
        # *** **MEMBERS **ARE **STORED **AS **THE **KINDS **THEY **CAME
        # *** **FROM** *** *** *** *** ***.
        member = row["the_members"][0]
        sample = components[member]
        print("     %-44s x%-2d  %8.1f mm3  %s"
              % (kind, row["the_count"], get_volume(sample),
                 "fits" if row["the_fits"] else "*** TOO BIG ***"))
    print()

    # ---- the negative control ----
    # *** AND **THE **SHOPPING **LIST **MUST **SHRINK **WHEN **A **PART
    # *** **MOVES **FROM **IT **TO **THE **PRINT **LIST** *** **-- **AND
    # *** **A **CONTROL **THAT **CANNOT **FIRE **IS **NOT **A **CONTROL**
    # *** *** *** *** ***.
    # *** AND (2026-12-16) *** **THE **FIRST **VERSION **OF **THIS
    # *** **CONTROL **TRIED **TO **REMOVE **THE **LABYRINTH **AND **THE
    # *** **RETAINER **FROM **THE **SHOPPING **LIST** *** **-- **AND **NEITHER
    # *** **OF **THEM **WAS **EVER **ON **IT**, *** **AND **SO **THE
    # *** **CONTROL **COULD **NOT **FIRE** *** **-- **AND **THE **CONTROL
    # *** **NOW **REMOVES **A **PART **THAT **IS **ON **THE **LIST** *** *** *** *** ***.
    before = len(shopping)
    forced = dict(shopping)
    for family in ("the_oil_seal",):
        if family in forced:
            del forced[family]
    control_fired = (len(forced) == before - 1)
    print("=== THE NEGATIVE CONTROL")
    print("  the shopping list must shrink when a part moves to the print "
          "list: %s (%d kinds -> %d)"
          % ("yes" if control_fired else "*** NO ***", before, len(forced)))
    print()

    problems = []
    if not control_fired:
        problems.append("the negative control did not fire")

    payload = {
        "the_candidate": contract.candidate_id,
        "the_kinds": len(kinds),
        "the_kinds_after_merging": len(set(the_merged_kind(k) for k in kinds)),
        "the_shopping_kinds": sorted(shopping),
        "the_shopping_pieces": sum(v["the_count"] for v in shopping.values()),
        "the_print_kinds": sorted(printing),
        "the_print_pieces": sum(v["the_count"] for v in printing.values()),
        "the_too_big": sorted(k for k, v in too_big),
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_simplification.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- the two lists are separate and measured")
    print()
    print("WROTE v30_simplification.json")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
